package com.ecommerce.chat;

import com.ecommerce.common.ratelimit.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.http.ResponseEntity;
import org.springframework.web.context.request.async.DeferredResult;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.CompletableFuture;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

class ChatGatewayTest {
    private static final String BASE = "https://ai.invalid";
    private static final String TOKEN = "x".repeat(32);
    private static final String BODY = "{\"message\":\"hello\"}";
    private final HttpClient client = mock(HttpClient.class);

    private ChatGateway gateway(String enabled, String base, String token) {
        return new ChatGateway(enabled, base, token, new ObjectMapper(), new RateLimitBucketRegistry(),
                new ClientIpResolver(new RateLimitProperties()), client);
    }

    private MockHttpServletRequest request(String body) {
        var request = new MockHttpServletRequest("POST", "/api/v1/ai/chat");
        request.setContentType("application/json");
        request.setContent(body.getBytes(StandardCharsets.UTF_8));
        return request;
    }

    private int statusOf(DeferredResult<ResponseEntity<?>> result) {
        return ((ResponseEntity<?>) result.getResult()).getStatusCode().value();
    }

    @Test void disabledOrMisconfiguredFailsClosed() {
        for (var g : new ChatGateway[]{gateway("false", BASE, TOKEN), gateway("true", BASE, ""),
                gateway("true", "http://ai.invalid", TOKEN), gateway("true", BASE + "/other", TOKEN)}) {
            assertEquals(503, statusOf(g.chat(request(BODY))));
        }
        verifyNoInteractions(client);
    }

    @Test void rejectsUntrustedFieldsAndOversizedBodies() {
        var g = gateway("true", BASE, TOKEN);
        assertEquals(413, statusOf(g.chat(request(" ".repeat(16385)))));
        assertEquals(422, statusOf(g.chat(request("{\"message\":\"a\",\"url\":\"https://bad.invalid\"}"))));
        assertEquals(422, statusOf(g.chat(request(BODY + BODY))));
        var bad = request(BODY);
        bad.setContentType("text/plain");
        assertEquals(415, statusOf(g.chat(bad)));
        verifyNoInteractions(client);
    }

    @Test void limitsStreamEvenWithoutContentLength() {
        var g = gateway("true", BASE, TOKEN);
        var chunked = new MockHttpServletRequest() {
            @Override public long getContentLengthLong() { return -1; }
        };
        chunked.setContentType("application/json");
        chunked.setContent(new byte[16385]);
        assertEquals(413, statusOf(g.chat(chunked)));
        verifyNoInteractions(client);
    }

    @Test void invalidSuccessAndSynchronousFailureDoNotLeakOrExhaustSlots() {
        var g = gateway("true", BASE, TOKEN);
        var invalid = CompletableFuture.completedFuture(response(200, "not json"));
        doThrow(new IllegalStateException("hidden")).doThrow(new IllegalStateException("hidden"))
                .doReturn(invalid)
                .when(client).sendAsync(any(), any());
        for (int i = 0; i < 3; i++) assertEquals(502, statusOf(g.chat(request(BODY))));
    }

    @Test void forwardsOnlyChatToFixedDestinationAndReturnsSafeResponse() throws Exception {
        var pending = new CompletableFuture<HttpResponse<byte[]>>();
        when(client.sendAsync(any(), org.mockito.ArgumentMatchers.<HttpResponse.BodyHandler<byte[]>>any())).thenReturn(pending);
        var mvc = MockMvcBuilders.standaloneSetup(gateway("true", BASE, TOKEN)).build();
        var result = mvc.perform(post("/api/v1/ai/chat?url=ignored").contentType("application/json").content(BODY)
                .header("Authorization","dummy").header("Cookie","dummy").header("X-Service-Token","dummy"))
                .andExpect(org.springframework.test.web.servlet.result.MockMvcResultMatchers.request().asyncStarted()).andReturn();
        var captor = org.mockito.ArgumentCaptor.forClass(HttpRequest.class);
        verify(client).sendAsync(captor.capture(), any());
        var out = captor.getValue();
        assertEquals(BASE + "/ai/chat", out.uri().toString());
        assertEquals("POST", out.method());
        assertEquals(TOKEN, out.headers().firstValue("X-Service-Token").orElseThrow());
        assertEquals(2, out.headers().map().size());
        pending.complete(response(200, "{\"session_id\":\"" + "a".repeat(43) + "\",\"reply\":\"ok\",\"debug\":\"hidden\"}"));
        mvc.perform(asyncDispatch(result)).andExpect(status().isOk()).andExpect(header().string("Cache-Control","no-store"))
                .andExpect(jsonPath("$.reply").value("ok")).andExpect(jsonPath("$.debug").doesNotExist());
    }

    @SuppressWarnings("unchecked")
    private HttpResponse<byte[]> response(int status, String body) {
        HttpResponse<byte[]> response = mock(HttpResponse.class);
        when(response.statusCode()).thenReturn(status);
        when(response.body()).thenReturn(body.getBytes(StandardCharsets.UTF_8));
        return response;
    }

    @Test void boundsConcurrencyReleasesOnFailureAndLimitsRate() {
        var g = gateway("true", "http://127.0.0.1:8100", TOKEN);
        var pending = new CompletableFuture<HttpResponse<byte[]>>();
        when(client.sendAsync(any(), org.mockito.ArgumentMatchers.<HttpResponse.BodyHandler<byte[]>>any())).thenReturn(pending);
        var first = g.chat(request(BODY));
        var second = g.chat(request(BODY));
        assertNull(second.getResult());
        assertEquals(429, statusOf(g.chat(request(BODY))));
        pending.completeExceptionally(new HttpTimeoutException("hidden"));
        assertEquals(504, statusOf(first));
        for (int i = 0; i < 3; i++) assertEquals(504, statusOf(g.chat(request(BODY))));
        assertEquals(429, statusOf(g.chat(request(BODY))));
    }

    @Test void acceptsSessionProbeWithoutPassingQueryParameters() {
        var g = gateway("true", BASE, TOKEN);
        var probe = request("{\"message\":\"test\",\"session_id\":\"" + "a".repeat(43) + "\"}");
        probe.setQueryString("url=https://other.invalid");
        doReturn(CompletableFuture.completedFuture(response(410, "hidden"))).when(client).sendAsync(any(), any());
        assertEquals(410, statusOf(g.chat(probe)));
        verify(client).sendAsync(argThat(r -> r.uri().toString().equals(BASE + "/ai/chat")), any());
    }

    @Test void sanitizesUpstreamErrors() {
        var g = gateway("true", BASE, TOKEN);
        for (int code : new int[]{401, 302, 409, 410, 429, 504}) {
            doReturn(CompletableFuture.completedFuture(response(code,"hidden"))).when(client).sendAsync(any(),any());
            var result = (ResponseEntity<?>) g.chat(request(BODY)).getResult();
            assertEquals(code == 401 || code == 302 ? 502 : code, result.getStatusCode().value());
            assertFalse(result.toString().contains("hidden"));
        }
    }
}
