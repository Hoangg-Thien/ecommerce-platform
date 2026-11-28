# Trợ lý sneaker XOÀI

Tính năng đang được phát triển (Work in Progress). Widget tư vấn mặc định tắt.

Widget React gọi `POST /ai/chat` cùng origin. FastAPI gọi Groq Cloud để phân tích lời khách và dùng các tool chỉ đọc để lấy sản phẩm từ Spring Boot. Spring Boot sở hữu catalog, tồn kho, giá khuyến mãi, giỏ hàng, đơn hàng và thanh toán.

## Chạy local

1. Chạy Spring Boot và PostgreSQL theo [README của repo](../README.md). Kiểm tra `GET http://localhost:8080/api/v1/categories`.
2. Từ thư mục gốc chạy các lệnh sau. Dùng Python 3.12 trở lên và nhập Groq key khi terminal hỏi.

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

3. Mở một terminal khác. Từ thư mục `frontend/`, chạy `npm ci` nếu chưa cài dependencies, rồi chạy `VITE_AI_CHAT_ENABLED=true npm run dev`. Mở URL Vite in ra và nhấn **Hỏi XOÀI**. Nếu Vite chọn cổng khác, thêm origin đó vào `AI_CORS_ORIGINS` của FastAPI.

Cấu hình đọc từ environment của process. [env.example](env.example) liệt kê các biến và giá trị mẫu. `GROQ_API_KEY` chỉ cần khi FastAPI bật chat. Hai cờ FastAPI và React đều mặc định tắt. Model cố định là `openai/gpt-oss-20b` trên Groq Cloud. [Model card của Groq](https://console.groq.com/docs/model/openai/gpt-oss-20b)

| Biến FastAPI | Mặc định | Vai trò |
| --- | --- | --- |
| `AI_CHAT_ENABLED` | `false` | Bật endpoint chat |
| `GROQ_API_KEY` | Trống | Key riêng của FastAPI |
| `GROQ_MODEL` | `openai/gpt-oss-20b` | Xác nhận đúng model khi khởi động |
| `GROQ_BASE_URL` | `https://api.groq.com/openai/v1` | Host Groq đã xác định để chỉ gửi key đến Groq |
| `XOAI_API_BASE_URL` | `http://localhost:8080` | Origin Spring Boot |
| `AI_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Danh sách origin storefront, phân cách bằng dấu phẩy |
| `AI_SERVICE_TOKEN` | Trống | Token gateway tùy chọn, tối thiểu 32 ký tự ASCII không có khoảng trắng |
| `AI_CHAT_TIMEOUT_S` | `30` | Hạn toàn lượt, tối đa 55 giây |
| `AI_CATALOG_TIMEOUT_S` | `4` | Timeout cho mỗi yêu cầu catalog |
| `AI_SESSION_TTL_S` | `1800` | Thời gian giữ phiên từ lượt thành công gần nhất |
| `AI_SESSION_CAPACITY` | `2000` | Số phiên tối đa trong worker |
| `AI_CLIENT_RPM` | `12` | Số lượt tối đa mỗi IP trong 60 giây |
| `AI_MAX_CONCURRENCY` | `3` | Số lượt xử lý đồng thời trong worker |

## Hợp đồng HTTP

`GET /health` trả trạng thái và cờ `chat_enabled`. `POST /ai/chat` nhận JSON có `message` từ 1 đến 1.000 ký tự và `session_id` tùy chọn. Lượt đầu bỏ qua `session_id`. Các lượt sau dùng giá trị trả từ máy chủ.

```bash
curl -sS -X POST http://127.0.0.1:8100/ai/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Shop bán những loại giày nào?"}'
```

Phản hồi gồm `session_id`, `reply` dạng văn bản, `products` gồm `id`, `name`, `price` (VND hoặc null), và `links` gồm `label`, `path`. Widget tạo link sản phẩm `/product/:id` theo route React. Giá và ID sản phẩm lấy từ dữ liệu Spring Boot.

| Mã | Xử lý |
| --- | --- |
| `401`, `403` | Kiểm tra token tại gateway và origin của storefront |
| `409` | Một lượt khác của cùng phiên đang chạy |
| `410` | Phiên hết hạn hoặc đã bị giải phóng. Bắt đầu lại bằng request thiếu `session_id` |
| `413`, `415`, `422` | Kiểm tra kích thước body, Content-Type và cấu trúc JSON |
| `429` | Quá giới hạn của client, worker hoặc Groq. Chờ theo `Retry-After` |
| `502` | Kiểm tra `detail.code` để phân biệt `catalog_unavailable` và `provider_unavailable` |
| `503` | Kiểm tra `AI_CHAT_ENABLED` |
| `504` | Kiểm tra latency của Spring Boot và Groq |

## Catalog và ngữ cảnh

| Tool | Hợp đồng Spring Boot |
| --- | --- |
| `list_categories` | `GET /api/v1/categories` |
| `search_products` | `GET /api/v1/products?page=&size=&categoryId=` |
| `find_products_by_name` | `GET /api/v1/products?page=&size=&q=` |
| `get_product_detail` | `GET /api/v1/products/{id}` |

Tìm sản phẩm theo danh mục, bằng chứng hãng trong tên, ngân sách và tồn kho của đúng biến thể. Giá so sánh là `salePrice` do Spring tính, dùng `price` khi trường giá giảm không có giá trị. Khuyến mãi sản phẩm dựa trên chênh lệch giữa hai giá. Tìm kiếm đọc tối đa 10 trang, mỗi trang 50 mục. Khi bị giới hạn, phản hồi tránh kết luận rằng toàn bộ catalog không có kết quả.

Spring hiện cung cấp danh mục và biến thể, nhưng chưa có trường hãng hoặc trạng thái hiển thị riêng trong DTO. Hãng chỉ được xác minh khi tên catalog có tiền tố hãng rõ ràng, vì vậy các mẫu thiếu hãng có thể bị bỏ qua. Widget dùng giá và tồn kho vừa đọc từ API, còn checkout tính lại khi khách thật sự đặt. Các API quản trị khuyến mãi là API riêng. Hướng dẫn voucher, hủy, đổi size và hỗ trợ dựa trên đường dẫn storefront. Điều khoản chi tiết và mã giảm giá cần nguồn chính thức của shop.

FastAPI giữ trạng thái theo mã phiên ngẫu nhiên. Trạng thái gồm ý định, điều kiện tìm, ID và tên mẫu đang trao đổi, tối đa bốn mẫu vừa hiển thị và yêu cầu mua đang chờ. Mỗi lượt gửi trạng thái rút gọn cùng tin nhắn hiện tại cho Groq. Lượt đính chính cập nhật điều kiện hoặc mẫu tham chiếu và khôi phục ý định đang dang dở. Lượt hỏi tồn kho hoặc mua tiếp luôn đọc lại chi tiết mẫu theo ID. Mỗi phiên xử lý tuần tự, và lỗi timeout/provider/catalog giữ trạng thái của lượt thành công trước đó.

## Groq, quota và triển khai

- Một completion tối đa mỗi lượt với tên tool phân tích cố định, reasoning thấp và tối đa 650 completion tokens. Python kiểm tra schema và tự điều phối catalog. Các đường đọc catalog dùng ID hoặc truy vấn hợp lệ và tạo phản hồi từ dữ liệu đã kiểm tra. [Groq Chat Completions](https://console.groq.com/docs/api-reference) · [Local tool calling](https://console.groq.com/docs/tool-use/local-tool-calling)
- Worker đặt ngân sách trượt 25 request và 7.800 token mỗi phút, 900 request và 190.000 token mỗi ngày. Bộ đếm dùng số token dự toán khi gửi và đối chiếu usage khi có. Sau 429 worker chờ theo header của Groq. [Groq rate limits](https://console.groq.com/docs/rate-limits)
- Chạy một worker FastAPI để phiên, giới hạn IP và ngân sách provider dùng chung trong một process. Nếu cần nhiều worker hoặc instance, đưa các giới hạn và session store vào dịch vụ dùng chung. Khởi động lại hiện sẽ hết phiên.
- Khi build frontend cho môi trường có chat, dùng `VITE_AI_CHAT_ENABLED=true`. Tại reverse proxy, route chính xác `POST /ai/chat` đến FastAPI trước SPA fallback, đặt origin storefront trong `AI_CORS_ORIGINS`, giữ FastAPI trên mạng nội bộ và cấu hình timeout gateway đủ cho một lượt.
- Nếu dùng `AI_SERVICE_TOKEN`, reverse proxy ghi đè header `X-Service-Token` bằng giá trị từ secret store. Proxy Vite làm tương tự nếu process của Vite được cấp token. Browser chỉ gửi JSON qua route cùng origin.
- Mặc định local dùng `--no-proxy-headers`. Để rate limit theo IP qua reverse proxy, proxy ghi đè `X-Forwarded-For` và FastAPI chỉ tin địa chỉ hoặc CIDR proxy đã biết bằng `--proxy-headers --forwarded-allow-ips=<proxy>`. Giữ access log của route ở chế độ bỏ request body, query nhạy cảm và header bí mật.

## Kiểm thử

```bash
# Trong ai-service/ với test dependencies đã cài
python -m pytest -q

# Trong frontend/ với Chromium và node_modules đã cài
CHROME_PATH=/usr/bin/microsoft-edge node --test tests/chat.browser.test.mjs
```

Các bài kiểm thử dùng LLM giả, HTTP mock và fixture catalog. Để thử Groq thủ công sau khi tự nhập key, trên cùng phiên chat gửi lần lượt “Mình chơi bóng chuyền”, “Sky Elite FF MT3 có những size nào?”, “Không có size 50 à?” và “Vậy đặt giúp mình size 41”. Kiểm tra các lượt chi tiết và mua đều dẫn đến cùng ID mẫu, và lời hướng dẫn phù hợp tồn kho size 41 tại thời điểm thử.
