# XOÀI trên Northflank 512 MB

Áp dụng cho Spring Boot tại `afe50c4`. Giữ PostgreSQL của XOÀI ở Supabase. Không liên kết service, database hoặc nhóm biến của To-do App.

## 1. Chuẩn bị trước khi tạo service

Northflank có thể build và chạy ngay khi tạo [Combined Service](https://northflank.com/docs/v1/application/getting-started/build-and-deploy-your-code). Chỉ lưu service khi đã có cấu hình cho môi trường thử nghiệm tách biệt. Nếu chưa có database thử nghiệm, dừng ở màn hình cấu hình.

- Dùng project riêng cho XOÀI nếu tài khoản cho phép. Kiểm tra gói miễn phí và chi phí dự kiến trước khi lưu.
- Chọn repository backend, branch `main`, kiểm tra commit dự kiến. Chọn Dockerfile ở gốc `/Dockerfile`, build context `/`. Dockerfile cần truy cập `backend/pom.xml` và `backend/src`.
- Chọn một instance 512 MB. Giữ nguyên lệnh chạy của image. Dockerfile đã đặt profile `prod` và sử dụng `JAVA_OPTS`.
- Tắt tự động deploy trong giai đoạn chuyển đổi. Chọn [port HTTP 8080](https://northflank.com/docs/v1/application/network/configure-ports). Chỉ bật public khi cần nhận HTTPS từ frontend. Không trỏ domain đang phục vụ khách trong lúc thử.
- [Startup probe](https://northflank.com/docs/v1/application/observe/configure-health-checks) đề xuất TCP 8080, delay 10 giây, period 10 giây, failure threshold 12. Readiness ban đầu dùng TCP 8080. Xác minh catalog riêng vì mở cổng chưa đảm bảo DB sẵn sàng. Không dùng chat làm health check.

## 2. Runtime variables

Nhập trong Runtime variables của service XOÀI. Không đưa vào Docker build arguments. Đây là điểm khởi đầu theo benchmark local trên OpenJDK 21, cần đo lại với image Temurin Alpine và CPU thực tế.

```dotenv
SERVER_PORT=8080
JAVA_OPTS=-Xms64m -Xmx256m -XX:+UseSerialGC -XX:TieredStopAtLevel=1 -XX:+ExitOnOutOfMemoryError
SERVER_TOMCAT_THREADS_MAX=30
SERVER_TOMCAT_THREADS_MIN_SPARE=3
SPRING_DATASOURCE_HIKARI_MAXIMUM_POOL_SIZE=5
SPRING_DATASOURCE_HIKARI_MINIMUM_IDLE=1
AI_GATEWAY_ENABLED=false
```

Đặt toàn bộ giá trị JAVA_OPTS trên một dòng. Với dịch vụ chạy lâu, theo dõi độ trễ trước khi quyết định giữ TieredStopAtLevel=1. Không tắt rate limiting như trong bài đo tải.

### Phần chủ tài khoản tự nhập

Dùng trường bí mật hoặc nhóm biến riêng chỉ gắn với XOÀI. Dùng giá trị phù hợp với từng môi trường. Giữ các biến production khác của backend cũ khi chuyển chính thức. Không gửi thông tin đăng nhập, ảnh màn hình chứa giá trị hay log cho người khác.

| Tên | Cách điền |
|---|---|
| DB_URL | Giữ JDBC URL hoạt động của XOÀI nếu tương thích. Với IPv4, lấy Session pooler từ Supabase Connect, dạng `jdbc:postgresql://<pooler-host>:5432/<database>?sslmode=require`. Không nhúng mật khẩu vào URL. Giữ chế độ kiểm tra TLS chặt hơn nếu đang dùng. |
| DB_USERNAME | Dùng đúng tên user tương ứng với kiểu kết nối trong Supabase Connect. |
| DB_PASSWORD | Nhập riêng mật khẩu database của môi trường đang triển khai. |
| JWT_SECRET_KEY | Dùng secret riêng khi thử. Khi chuyển production, giữ khóa ký đang dùng nếu muốn token cũ tiếp tục được xác minh. |
| CORS_ALLOWED_ORIGINS | Origin HTTPS của frontend, giữ các origin cần thiết, cách nhau bằng dấu phẩy, không thêm path. |
| VNPAY_ENABLED | Tắt ở staging. Khi chuyển production, giữ cấu hình hiện hành đã được xác minh. |
| VNPAY_TMN_CODE, VNPAY_HASH_SECRET | Nếu bật VNPay, chủ tài khoản nhập trực tiếp cấu hình đúng môi trường. |
| VNPAY_RETURN_URL | Khi bật, dùng `https://<backend-host>/api/v1/payments/vnpay/return`. |
| VNPAY_FRONTEND_ORIGIN | Origin HTTPS của storefront khi bật VNPay. |

Xem [các loại kết nối Supabase](https://supabase.com/docs/guides/database/connecting-to-postgres). Dùng đúng host, port và username theo cùng một tùy chọn. Giữ frontend trỏ về backend cũ đến khi hoàn tất kiểm tra. Không cần Groq key trên Spring.

## 3. Trước khi dùng database thật

- `DatabaseSeeder` chạy khi khởi động, thêm danh mục và sản phẩm mẫu thiếu theo tên. Nếu không chấp nhận việc này, dừng trước khi kết nối thật và bổ sung cơ chế tắt seed riêng cho production. Hiện chưa thấy cờ tắt seeder trong lớp này.
- `PaymentTimeoutScheduler` chạy mỗi 5 phút. Các tác vụ dọn refresh token và khóa idempotency chạy theo lịch. Không để hai backend cùng chạy trên database thật khi chưa kiểm tra cơ chế phối hợp. Tắt gateway hoặc ẩn public port vẫn để các tác vụ chạy.
- Xác nhận sao lưu và khả năng khôi phục Supabase, đối chiếu migration, chọn khung bảo trì và kiểm tra giao dịch đang chờ. Dừng backend cũ trước khi khởi động bản mới trên cùng DB. Chú ý các lần rolling deploy về sau cũng có thể tạo khoảng trùng.
- Nếu dùng VNPay, ưu tiên giữ domain API ổn định. Kiểm tra IPN đăng ký phía VNPay tại `https://<backend-host>/api/v1/payments/vnpay/ipn` và URL return. Không chuyển khi chưa có phương án nhận callback đang chờ.

## 4. Kiểm tra và chuyển đổi

1. Xác minh đúng một instance, không restart liên tục, không OOM. Kiểm tra RAM khi khởi động và khi có tải.
2. Kiểm tra HTTPS GET `/api/v1/categories` và `/api/v1/products?size=1` trả 200 JSON và đúng catalog. POST `/api/v1/ai/chat` với JSON hợp lệ phải trả 503 trong khi gateway tắt.
3. Dùng tài khoản thử kiểm tra CORS, đăng nhập, refresh sau tải lại trang, cookie và giỏ hàng. Chỉ thử thanh toán bằng sandbox tách biệt.
4. Nếu domain API đổi, đặt `VITE_API_BASE_URL=https://<backend-host>/api/v1` trước khi build lại React. Giữ `VITE_AI_CHAT_ENABLED=false`. Khi bật chatbot sau này, đặt `XOAI_API_BASE_URL=https://<backend-host>` trên Python.
5. Nếu cần quay lại, dừng instance mới, xác nhận schema tương thích với bản cũ, bật lại backend cũ và khôi phục định tuyến, callback và cấu hình frontend. Việc quay lại ứng dụng không tự hoàn tác dữ liệu đã ghi hay migration.
