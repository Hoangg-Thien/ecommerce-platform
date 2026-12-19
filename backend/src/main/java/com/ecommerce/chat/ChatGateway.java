package com.ecommerce.chat;

import com.ecommerce.common.ratelimit.ClientIpResolver;
import com.ecommerce.common.ratelimit.RateLimitBucketRegistry;
import com.ecommerce.common.ratelimit.RateLimitProperties.GroupLimit;
import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.context.request.async.DeferredResult;

import jakarta.servlet.http.HttpServletRequest;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.math.BigDecimal;
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.List;
import java.util.Map;
import java.util.concurrent.*;

@RestController
public class ChatGateway {
    private static final int MAX_BODY = 16 * 1024;
    private static final GroupLimit RATE = new GroupLimit(6, 6, 60);
    private static final Duration DEADLINE = Duration.ofSeconds(45);
    private final Semaphore slots = new Semaphore(2);
    private final URI endpoint;
    private final String token;
    private final ObjectMapper json;
    private final RateLimitBucketRegistry buckets;
    private final ClientIpResolver ips;
    private final HttpClient http;

    @Autowired
    ChatGateway(@Value("${AI_GATEWAY_ENABLED:false}") String enabled,
                @Value("${AI_SERVICE_BASE_URL:}") String base,
                @Value("${AI_SERVICE_TOKEN:}") String token,
                ObjectMapper json, RateLimitBucketRegistry buckets, ClientIpResolver ips) {
        this(enabled, base, token, json, buckets, ips, HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(5)).followRedirects(HttpClient.Redirect.NEVER).build());
    }

    ChatGateway(String enabled, String base, String token, ObjectMapper json,
                RateLimitBucketRegistry buckets, ClientIpResolver ips, HttpClient http) {
        this.endpoint = "true".equalsIgnoreCase(enabled) && token.matches("[!-~]{32,}") ? endpoint(base) : null;
        this.token = token;
        this.json = json.copy().enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
                .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY);
        this.buckets = buckets;
        this.ips = ips;
        this.http = http;
    }

    // Bad chat settings must not prevent the storefront from starting.
    private static URI endpoint(String base) {
        try {
            URI uri = URI.create(base);
            if (uri.getHost() == null || uri.getRawUserInfo() != null || uri.getRawQuery() != null
                    || uri.getRawFragment() != null || !uri.getRawPath().matches("/?")
                    || uri.getPort() == 0 || uri.getPort() > 65535) return null;
            boolean local = "http".equals(uri.getScheme()) && List.of("localhost", "127.0.0.1").contains(uri.getHost());
            return local || "https".equals(uri.getScheme()) ? uri.resolve("/ai/chat") : null;
        } catch (IllegalArgumentException invalid) {
            return null;
        }
    }

    @PostMapping("/api/v1/ai/chat")
    public DeferredResult<ResponseEntity<?>> chat(HttpServletRequest request) {
        var result = new DeferredResult<ResponseEntity<?>>(DEADLINE.toMillis(), error(504));
        if (endpoint == null) return reject(result, 503);
        if (!buckets.resolveBucket("chat:" + ips.resolve(request), RATE).tryConsume(1)) return reject(result, 429);
        if (request.getContentLengthLong() > MAX_BODY) return reject(result, 413);
        // Include slow/chunked uploads in the same bound. Never queue work on servlet threads.
        if (!slots.tryAcquire()) return reject(result, 429);
        CompletableFuture<HttpResponse<byte[]>> pending = null;
        try {
            if (request.getContentType() == null ||
                    !MediaType.APPLICATION_JSON.includes(MediaType.parseMediaType(request.getContentType())))
                return reject(result, 415);
            byte[] body = request.getInputStream().readNBytes(MAX_BODY + 1);
            if (body.length > MAX_BODY) return reject(result, 413);
            JsonNode input = json.readTree(body);
            if (input == null || !input.isObject() || !input.path("message").isTextual()
                    || input.size() != (input.has("session_id") ? 2 : 1)
                    || (input.has("session_id") && !validSession(input.get("session_id").textValue())))
                return reject(result, 422);
            String message = input.get("message").textValue();
            if (message.isBlank() || message.codePointCount(0, message.length()) > 1000) return reject(result, 422);
            var upstream = HttpRequest.newBuilder(endpoint).timeout(DEADLINE)
                    .header("Content-Type", "application/json").header("X-Service-Token", token)
                    .POST(HttpRequest.BodyPublishers.ofByteArray(body)).build();
            pending = http.sendAsync(upstream, ignored -> boundedBody());
        } catch (IllegalArgumentException invalid) {
            return reject(result, 415);
        } catch (IOException invalid) {
            return reject(result, 422);
        } catch (RuntimeException unavailable) {
            return reject(result, 502);
        } finally {
            if (pending == null) slots.release();
        }

        // Python can call our catalog while the servlet thread is free.
        var call = pending;
        result.onCompletion(() -> call.cancel(true));
        call.whenComplete((response, failure) -> {
            slots.release();
            if (failure instanceof CompletionException) failure = failure.getCause();
            if (failure instanceof CancellationException || failure instanceof HttpTimeoutException)
                result.setResult(error(504));
            else result.setResult(failure == null ? sanitize(response) : error(502));
        });
        return result;
    }

    private static HttpResponse.BodySubscriber<byte[]> boundedBody() {
        var buffer = new ByteArrayOutputStream();
        return HttpResponse.BodySubscribers.mapping(HttpResponse.BodySubscribers.ofByteArrayConsumer(
                chunk -> chunk.ifPresent(bytes -> {
                    if (buffer.size() + bytes.length > 64 * 1024) throw new IllegalArgumentException();
                    buffer.writeBytes(bytes);
                })), ignored -> buffer.toByteArray());
    }

    private static boolean validSession(String value) {
        return value != null && value.matches("[A-Za-z0-9_-]{43}");
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record Reply(String session_id, String reply, List<Product> products, List<Link> links) {}
    record Product(long id, String name, BigDecimal price) {}
    record Link(String label, String path) {}

    private ResponseEntity<?> sanitize(HttpResponse<byte[]> response) {
        if (response.statusCode() != 200) return switch (response.statusCode()) {
            case 409, 410, 413, 415, 422, 429, 503, 504 -> error(response.statusCode());
            default -> error(502);
        };
        try {
            Reply reply = json.readValue(response.body(), Reply.class);
            if (reply != null && validSession(reply.session_id()) && reply.reply() != null && !reply.reply().isBlank())
                return ResponseEntity.ok().header("Cache-Control", "no-store").body(reply);
        } catch (IOException invalid) {
            // Never return upstream exception text or payloads.
        }
        return error(502);
    }

    private static DeferredResult<ResponseEntity<?>> reject(DeferredResult<ResponseEntity<?>> result, int status) {
        result.setResult(error(status));
        return result;
    }

    private static ResponseEntity<?> error(int status) {
        return ResponseEntity.status(status).header("Cache-Control", "no-store").body(Map.of("status", status));
    }
}
