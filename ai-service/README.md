# XOÀI Sneaker Assistant

The sneaker assistant is a work in progress. The React widget calls the same-origin `POST /ai/chat` endpoint. FastAPI uses Groq Cloud to interpret shopper messages and read-only tools to retrieve product data from Spring Boot. Spring Boot owns the catalog, stock, promotional prices, carts, orders, and payments.

## Local Development

1. Start Spring Boot and PostgreSQL, then check `GET http://localhost:8080/api/v1/categories`. [Repository setup](../README.md)
2. Use Python 3.12 or later. Run the following from the repository root and enter your Groq API key when prompted.

   ```bash
   cd ai-service
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -e '.[test]'
   read -rsp 'Groq API key: ' GROQ_API_KEY
   printf '\n'
   export GROQ_API_KEY AI_CHAT_ENABLED=true
   python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8100 \
     --no-proxy-headers --no-access-log
   ```

3. Open another terminal in `frontend/`. Run `npm ci` if dependencies are missing, then run `VITE_AI_CHAT_ENABLED=true npm run dev`. Open the URL printed by Vite and select **Hỏi XOÀI**. If Vite uses a different port, add its origin to FastAPI's `AI_CORS_ORIGINS`.

The service reads its settings from the process environment. The FastAPI endpoint and React widget are both disabled by default. Enabling the FastAPI endpoint requires a `GROQ_API_KEY`. The service uses the fixed Groq Cloud model `openai/gpt-oss-20b`. [Environment template](env.example) · [Groq model card](https://console.groq.com/docs/model/openai/gpt-oss-20b)

| FastAPI variable | Default | Purpose |
| --- | --- | --- |
| `AI_CHAT_ENABLED` | `false` | Enable the chat endpoint |
| `GROQ_API_KEY` | Unset | Server-side Groq API key |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Expected model, validated at startup |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | Fixed Groq endpoint that receives the API key |
| `XOAI_API_BASE_URL` | `http://localhost:8080` | Spring Boot origin |
| `AI_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated storefront origins |
| `AI_SERVICE_TOKEN` | Unset | Optional gateway token of at least 32 ASCII characters without whitespace |
| `AI_CHAT_TIMEOUT_S` | `30` | Per-turn timeout in seconds, capped at 55 |
| `AI_CATALOG_TIMEOUT_S` | `4` | Timeout in seconds for each catalog request |
| `AI_SESSION_TTL_S` | `1800` | Session lifetime in seconds from the last successful turn |
| `AI_SESSION_CAPACITY` | `2000` | Maximum sessions per worker |
| `AI_CLIENT_RPM` | `12` | Maximum turns per IP in a 60-second window |
| `AI_MAX_CONCURRENCY` | `3` | Maximum concurrent turns per worker |

## HTTP API

`GET /health` returns the service status and the `chat_enabled` flag. `POST /ai/chat` accepts a JSON `message` of 1–1,000 characters and an optional `session_id`. Omit `session_id` on the first turn and send the value returned by the server on subsequent turns.

```bash
curl -sS -X POST http://127.0.0.1:8100/ai/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Shop bán những loại giày nào?"}'
```

The response includes `session_id`, a text `reply`, `products` with `id`, `name`, and `price` (VND or `null`), and `links` with `label` and `path`. The widget builds product links using the React route `/product/:id`. Spring Boot supplies product IDs and prices.

| Status | What to check |
| --- | --- |
| `401`, `403` | Check the gateway token and storefront origin |
| `409` | Wait for the active turn in the same session to finish |
| `410` | The session expired or was evicted. Start a new one by omitting `session_id`. |
| `413`, `415`, `422` | Check body size, `Content-Type`, and JSON structure |
| `429` | A client, worker, or Groq limit was reached. Wait for the interval in `Retry-After`. |
| `502` | Check `detail.code` for `catalog_unavailable` or `provider_unavailable` |
| `503` | Check `AI_CHAT_ENABLED` |
| `504` | Check Spring Boot and Groq response times |

## Catalog and Conversation Context

| Tool | Spring Boot endpoint |
| --- | --- |
| `list_categories` | `GET /api/v1/categories` |
| `search_products` | `GET /api/v1/products?page=&size=&categoryId=` |
| `find_products_by_name` | `GET /api/v1/products?page=&size=&q=` |
| `get_product_detail` | `GET /api/v1/products/{id}` |

Search uses category, brand evidence in product names, budget, and stock for the matching variant. It compares the Spring Boot `salePrice`, falling back to `price` when needed, and identifies promotions from the difference between those values. Search reads up to 10 pages of 50 items. If it reaches the limit, the response avoids making catalog-wide availability claims.

Spring Boot exposes categories and variants. Brand and visibility have no dedicated fields in the catalog response, so the assistant verifies a brand only from an explicit prefix in the product name. This can exclude items with no brand prefix. The widget uses the latest prices and stock returned by the API, and checkout recalculates pricing when the shopper places an order. Promotion administration uses its own endpoints. The assistant points shoppers to storefront routes for vouchers, cancellations, size exchanges, and support. Detailed terms and discount codes require an official store source.

FastAPI stores conversation state under a randomly generated session ID. This includes intent, filters, the referenced product ID and name, up to four recently shown products, and any pending purchase request. Each turn sends a compact state summary and the current message to Groq. Corrections update the filters or product reference and resume the pending intent. Stock and purchase follow-ups fetch current product details by ID. Turns run sequentially within each session.

After Groq classifies a turn, Python applies deterministic follow-up rules (`normalize_turn` in `app/services/intent.py`):

- A message that only adds a size, such as "size 41" or "có size 50 không?", refines the current search. If a product is in focus, it checks that product's sizes instead.
- Requests such as "còn mẫu nào không?" or "xem thêm" show products not suggested yet for the same filters. When none are left, the reply says so.
- References such as "đôi đó" or "mẫu này" resolve to the product in focus.
- The assistant ignores any product name that Groq returns if the shopper did not type it.
- Side questions about payment, policy, or categories keep the shopping context.
- Price conditions have two kinds. Wording such as "dưới", "tối đa", "không quá", or "ngân sách" sets an upper bound (`max_price`). Results are sorted by price, lowest first. Wording such as "giá", "khoảng", "tầm", "quanh", or "mức", or an amount with a money unit and no keyword ("1500k"), sets a target price (`target_price`). Results then fall within ±20% of that amount (`TARGET_BAND` in `app/services/catalog_search.py`) and are sorted by distance from it. Ties go to the lower price, then the lower ID. An upper bound phrase after the amount, such as "1tr5 đổ lại", makes it an upper bound. Amounts can be written as 1tr5, 1.5tr, 1,5 triệu, 1 triệu 5, 1 triệu rưỡi, 1500k, or 1.500.000đ/đồng/vnd/₫. A new price replaces the previous one. "Bỏ ngân sách" or "không giới hạn" clears it. Sport and size stay unchanged.
- When a price condition applies, the reply repeats it ("Trong tầm 1.500.000 ₫…", "Dưới 1.500.000 ₫…") instead of highlighting the cheapest item. If nothing matches, the reply says so and offers only the closest product, labelled as such.
- Changing the sport keeps the known size. Wording such as "bỏ qua" or "bắt đầu lại" clears everything.
- The assistant cannot place orders or add items to the cart. Purchase replies state this and point shoppers to the product page. A timeout, provider error, or catalog error preserves the state from the previous successful turn.

## Groq Limits and Deployment

- Each turn uses at most one completion with a fixed analysis tool name, low reasoning effort, and up to 650 completion tokens. Python validates the schema, selects catalog calls, and builds responses from validated results. [Groq Chat Completions](https://console.groq.com/docs/api-reference) · [Local tool calling](https://console.groq.com/docs/tool-use/local-tool-calling)
- Each worker enforces rolling limits of 25 requests and 7,800 tokens per minute and 900 requests and 190,000 tokens per day. It reserves estimated tokens at request time and adjusts the count when actual usage is available. On a `429`, it backs off according to Groq's response headers. [Groq rate limits](https://console.groq.com/docs/rate-limits)
- Run one FastAPI worker to keep sessions, IP limits, and provider budgets in one process. Use shared storage and counters for multiple workers or instances. Restarting the worker clears its sessions.
- Build the frontend with `VITE_AI_CHAT_ENABLED=true` where chat is enabled. Configure the reverse proxy to forward exactly `POST /ai/chat` to FastAPI before the SPA fallback. Set the storefront origin in `AI_CORS_ORIGINS`, keep FastAPI on an internal network, and allow enough gateway timeout for a full turn.
- When using `AI_SERVICE_TOKEN`, have the reverse proxy overwrite `X-Service-Token` with the value from the secret store. The Vite proxy also injects this header when its process has the token. The browser sends JSON to the same-origin endpoint.
- Local startup uses `--no-proxy-headers`. To apply per-IP rate limits behind a reverse proxy, have it overwrite `X-Forwarded-For` and use `--proxy-headers --forwarded-allow-ips=<proxy>` to trust only the known proxy address or CIDR. Exclude request bodies, sensitive query parameters, and secret headers from access logs.

## Testing

```bash
# From ai-service/ with test dependencies installed
python -m pytest -q

# From frontend/ with Chromium and node_modules installed
CHROME_PATH=/usr/bin/microsoft-edge node --test tests/chat.browser.test.mjs
```

The tests use a fake LLM, HTTP mocks, and catalog fixtures. To try Groq manually after setting your API key, send these messages in one session.

1. “Mình chơi bóng chuyền”
2. “Sky Elite FF MT3 có những size nào?”
3. “Không có size 50 à?”
4. “Vậy đặt giúp mình size 41”

Check that the product-detail and purchase turns use the same product ID and that the guidance for size 41 matches current stock.
