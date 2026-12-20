# Triển khai chatbot XOÀI với FastAPI trên Render

React gửi `POST /api/v1/ai/chat` đến Spring. Spring gửi `POST /ai/chat` đến Python. Chỉ Python gọi Groq. Python truy vấn catalog bằng GET trên `/api/v1/categories`, `/api/v1/products` và `/api/v1/products/{id}`. Dùng backend staging cho đợt thử đầu nếu có.

## Cấu hình

Thay các placeholder bên dưới trong từng service. Không sao chép nguyên file mẫu giữa các service. Giữ lại các cấu hình e-commerce hiện có. Chỉ lưu token dùng chung ở Spring và Python. Tạo token ngẫu nhiên riêng cho từng môi trường, tối thiểu 32 ký tự ASCII in được, không khoảng trắng. Không đưa token vào Git, frontend, tham số URL hoặc log.

### Python

Render Web Service, runtime Python 3, Free, root `ai-service`. Chọn Python ≥3.12, ưu tiên 3.14.4 nếu có sẵn. Health Check Path là `/health`.

Build Command

```sh
python -m pip install .
```

Start Command

```sh
python -m uvicorn app.main:create_app --factory --host 0.0.0.0 --port $PORT --workers 1 --no-access-log
```

```dotenv
PYTHON_VERSION=<supported-python-version>
AI_CHAT_ENABLED=false
AI_SERVICE_TOKEN=<shared-server-secret>
XOAI_API_BASE_URL=https://<spring-host>
AI_CHAT_TIMEOUT_S=30
AI_CATALOG_TIMEOUT_S=8
AI_MAX_CONCURRENCY=2
AI_SESSION_CAPACITY=200
AI_SESSION_TTL_S=900
AI_CLIENT_RPM=12
```

Chỉ thêm `GROQ_API_KEY=<provider-secret>` trước khi bật chat. Khi bật, cả key và service token đều bắt buộc. Giữ mặc định `GROQ_MODEL`, `GROQ_BASE_URL`. URL Spring chỉ chứa origin, không thêm `/api/v1`. Spring không gửi Origin, nên không cần thêm domain React vào `AI_CORS_ORIGINS` của Python.

### Spring Boot trên Northflank

Dùng service `xoai-backend` trên Northflank. Nếu tạo bản staging, chọn Combined Service, dùng [Dockerfile](../Dockerfile) và build context ở gốc repository. Mở cổng HTTP `8080` và cấu hình các biến bên dưới trong Runtime variables. Dùng TCP trên cổng `8080` để kiểm tra khởi động vì endpoint chat có thể bị tắt.

```dotenv
AI_GATEWAY_ENABLED=false
AI_SERVICE_BASE_URL=https://<python-host>
AI_SERVICE_TOKEN=<shared-server-secret>
CORS_ALLOWED_ORIGINS=<existing-origins>,https://<frontend-host>
```

Cấu hình CORS tương ứng thuộc tính `cors.allowed-origins`. Giữ các origin hợp lệ sẵn có, phân tách bằng dấu phẩy, không dùng wildcard. URL Python không có path, query hoặc thông tin đăng nhập. Gateway chỉ cho HTTP trên localhost và 127.0.0.1. Sai URL hoặc token thiếu/ngắn khiến gateway trả 503. Không cần thêm Groq key trên Spring.

### React trên Vercel

Trên Vercel, chọn Vite, thư mục gốc `frontend/`, lệnh build `npm run build` và thư mục đầu ra `dist/`. [vercel.json](../frontend/vercel.json) chuyển các đường dẫn của React Router về `index.html`. Đặt các biến trước khi build.

```dotenv
VITE_API_BASE_URL=https://<spring-host>/api/v1
VITE_AI_CHAT_ENABLED=false
```

Biến base URL dùng chung với storefront. Kiểm tra đúng backend trước khi rebuild. Không còn dùng `AI_CHAT_PROXY_TARGET` hay proxy Vite. Không đặt secret trong dịch vụ React.

## Local

Cấp biến qua IDE hoặc môi trường riêng từng tiến trình. Python không tự đọc file dotenv. Dùng các giá trị local trong `.env.example`. Spring chạy ở 8080, Python dùng `python -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8100 --workers 1 --no-access-log` từ `ai-service`. React chạy `npm run dev` từ `frontend` ở 5173. Dùng cùng trình tự bật cờ như khi triển khai. Chạy các test mock bên dưới nếu không muốn dùng quota.

## Triển khai và kiểm tra

1. Xác định origin của ba dịch vụ. Deploy Spring với gateway tắt. Kiểm tra GET catalog public trả JSON và POST chat trả 503. Kiểm tra OPTIONS từ origin React cho POST với Content-Type được phép.
2. Deploy Python với chat tắt. GET /health phải trả 200 và `chat_enabled=false`. Health không kiểm tra Groq, catalog hay token.
3. Bật `AI_GATEWAY_ENABLED=true` trên Spring. Khi Python tắt, POST chat qua Spring vẫn trả 503. Riêng mã này chưa chứng minh cấu hình token khớp vì Python kiểm tra cờ trước khi xác thực.
4. Khi sẵn sàng cho phép dùng quota, thêm key vào Python và bật `AI_CHAT_ENABLED=true`. GET /health phải trả `chat_enabled=true`. POST trực tiếp Python không có token phải trả 401. Gửi JSON `{"message":"test","session_id":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"}` qua Spring với Content-Type application/json. ID giả 43 ký tự phải trả 410 trước khi gọi Groq. Nếu trả 502, kiểm tra URL, TLS và token hai bên. Không đưa token vào trình duyệt.
5. Bật `VITE_AI_CHAT_ENABLED=true` và rebuild frontend thử nghiệm. Kiểm tra request chỉ tới Spring, không mang cookie, Authorization hoặc X-Service-Token. Thử câu hỏi danh mục và câu hỏi tiếp theo bằng dữ liệu giả. Hai lượt này có thể tiêu quota. Xác minh 200, session được giữ và thông tin sản phẩm khớp catalog.
6. Theo dõi RAM, độ trễ, 429 và tải GET catalog. Kiểm tra khi service ngủ hoặc restart. Không ghi nội dung chat, headers, query tìm kiếm hay session ID vào log. Tin nhắn và tóm tắt phiên được gửi đến Groq.

## Giới hạn vận hành

- Spring giới hạn theo IP bằng token bucket dung lượng 6, nạp 6/phút, độc lập với công tắc rate limit chung. Kiểm tra cấu hình proxy tin cậy trước khi dựa vào IP. Nhiều người có thể chung IP. Python thấy IP của gateway, do đó 12 lượt/phút có thể là giới hạn chung. Endpoint Spring công khai khi bật, token chỉ bảo vệ chặng Spring đến Python. Dùng môi trường staging giới hạn truy cập nếu cần thử nội bộ.
- Tối đa hai lượt đồng thời trên mỗi Spring instance, tính cả lúc đọc body. Request tối đa 16 KiB, message tối đa 1.000 ký tự, response Python tối đa 64 KiB. Servlet đọc body đồng bộ, chờ Python bất đồng bộ. Không retry tự động. Catalog có thể tốn 10 GET mỗi lần tìm kiếm và chịu rate limit riêng của Spring.
- Connect timeout Spring 5 giây, Python xử lý tối đa 30 giây, Spring chờ 45 giây, widget 60 giây. Cold start có thể gây 502/504 hoặc widget hết thời gian chờ. Chờ rồi thử lại. Không tăng worker để khắc phục cold start.
- 409 báo phiên đang xử lý, 410 yêu cầu bắt đầu lại, 429 yêu cầu chờ. Bộ nhớ phiên và bộ đếm cục bộ mất khi restart. Widget lưu tối đa 20 lượt trong sessionStorage của tab.
- Rollback khẩn cấp bằng cách tắt `AI_GATEWAY_ENABLED` và `AI_CHAT_ENABLED`, áp dụng lại cấu hình. Tắt `VITE_AI_CHAT_ENABLED` rồi rebuild. Xác minh 503 và widget biến mất. Giữ nguyên catalog và cấu hình e-commerce.

## Regression tests

Chạy từng lệnh từ thư mục tương ứng trong môi trường test tách biệt, không có cấu hình thật. Các test sau dùng mock.

- backend — `./mvnw -Dtest=ChatGatewayTest test`
- ai-service — `python -B -m unittest tests.app.test_gateway`
- frontend — `node --test tests/chatGateway.test.mjs`
