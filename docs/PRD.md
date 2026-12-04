# XOÀI — Tài liệu yêu cầu sản phẩm (PRD)

## 0. Thông tin tài liệu

| Mục | Nội dung |
| --- | --- |
| Sản phẩm | XOÀI — cửa hàng sneaker trực tuyến |
| Phiên bản | 1.0 |
| Ngày | 04/12/2026 |
| Tác giả | Lê Viết Hoàng Thiên |
| Trạng thái | MVP đã phát hành; giai đoạn 2 (trợ lý tư vấn) đang phát triển |

**Lịch sử thay đổi**

| Phiên bản | Ngày | Nội dung |
| --- | --- | --- |
| 1.0 | 04/12/2026 | Viết PRD đầy đủ: persona, user story, chỉ số thành công, lộ trình, rủi ro |

**Mục lục**

- [XOÀI — Tài liệu yêu cầu sản phẩm (PRD)](#xoài--tài-liệu-yêu-cầu-sản-phẩm-prd)
  - [0. Thông tin tài liệu](#0-thông-tin-tài-liệu)
  - [1. Bối cảnh và vấn đề](#1-bối-cảnh-và-vấn-đề)
  - [2. Mục tiêu và ngoài mục tiêu](#2-mục-tiêu-và-ngoài-mục-tiêu)
    - [Mục tiêu](#mục-tiêu)
    - [Ngoài mục tiêu](#ngoài-mục-tiêu)
  - [3. Người dùng mục tiêu](#3-người-dùng-mục-tiêu)
  - [4. User stories theo epic](#4-user-stories-theo-epic)
  - [5. Yêu cầu chức năng](#5-yêu-cầu-chức-năng)
    - [5.1 Bảng yêu cầu](#51-bảng-yêu-cầu)
    - [5.2 Tiêu chí chấp nhận cho các quy tắc cốt lõi](#52-tiêu-chí-chấp-nhận-cho-các-quy-tắc-cốt-lõi)
  - [6. Luồng người dùng và quy trình](#6-luồng-người-dùng-và-quy-trình)
    - [6.1 Sơ đồ use case tổng thể](#61-sơ-đồ-use-case-tổng-thể)
    - [6.2 Luồng mua hàng](#62-luồng-mua-hàng)
    - [6.3 Quy tắc tính giá khuyến mãi](#63-quy-tắc-tính-giá-khuyến-mãi)
    - [6.4 Đặt hàng một lần duy nhất](#64-đặt-hàng-một-lần-duy-nhất)
    - [6.5 Thanh toán VNPay Sandbox](#65-thanh-toán-vnpay-sandbox)
    - [6.6 Vòng đời đơn hàng](#66-vòng-đời-đơn-hàng)
    - [6.7 Trạng thái thanh toán và cờ đối soát](#67-trạng-thái-thanh-toán-và-cờ-đối-soát)
    - [6.8 Trợ lý tư vấn (giai đoạn 2)](#68-trợ-lý-tư-vấn-giai-đoạn-2)
  - [7. Yêu cầu phi chức năng](#7-yêu-cầu-phi-chức-năng)
  - [8. Chỉ số thành công](#8-chỉ-số-thành-công)
  - [9. Phạm vi và lộ trình phát hành](#9-phạm-vi-và-lộ-trình-phát-hành)
  - [10. Giả định, ràng buộc, phụ thuộc](#10-giả-định-ràng-buộc-phụ-thuộc)
  - [11. Rủi ro và giảm thiểu](#11-rủi-ro-và-giảm-thiểu)
  - [12. Câu hỏi mở](#12-câu-hỏi-mở)
  - [13. Cân nhắc kỹ thuật](#13-cân-nhắc-kỹ-thuật)
  - [14. Phụ lục](#14-phụ-lục)
    - [14.1 Thuật ngữ](#141-thuật-ngữ)
    - [14.2 Trạng thái đơn hàng](#142-trạng-thái-đơn-hàng)
    - [14.3 ERD](#143-erd)

---

## 1. Bối cảnh và vấn đề

Mua sneaker online khác mua nhiều mặt hàng khác ở chỗ mỗi mẫu có nhiều size, và tồn kho từng size thường rất ít, nhiều khi chỉ còn một đôi. Người mua và chủ shop gặp những vấn đề khác nhau.

**Phía người mua**

- Thấy giá này ở trang sản phẩm nhưng đến lúc thanh toán lại ra số khác, vì khuyến mãi vừa hết hạn hoặc voucher vừa hết lượt. Người mua chỉ biết khi đã trả tiền.
- Bấm "Đặt hàng" rồi mạng chập chờn, không biết đơn đã tạo chưa. Bấm lại thì có thể bị tạo hai đơn.
- Thanh toán online xong, trang web vẫn báo "chờ thanh toán", hoặc trừ tiền rồi mà shop báo hết hàng.
- Không biết size mình cần còn hàng không, mẫu nào hợp môn thể thao và ngân sách của mình.

**Phía chủ shop**

- Bán vượt tồn kho khi nhiều khách cùng mua đôi cuối cùng, rồi phải xin lỗi và hoàn tiền.
- Khuyến mãi chồng chéo (giảm theo sản phẩm, giảm theo đơn, voucher) làm cửa hàng giảm nhiều hơn dự kiến, hoặc voucher bị dùng quá số lượt phát hành.
- Kết quả thanh toán online đến muộn, đến trùng hoặc không rõ ràng. Nếu không có danh sách các trường hợp cần xem lại, tiền có thể bị bỏ sót.

XOÀI giải quyết các vấn đề trên bằng một cửa hàng có giá minh bạch: hệ thống luôn tính giá ở phía server, hỏi khách xác nhận lại khi giá thay đổi, không tạo trùng đơn, không bán vượt tồn kho, và đưa mọi kết quả thanh toán bất thường vào một hàng đợi để quản trị viên xử lý.

## 2. Mục tiêu và ngoài mục tiêu

### Mục tiêu

| Mã | Mục tiêu |
| --- | --- |
| G1 | Khách hàng tìm được đúng mẫu và đúng size còn hàng, rồi đặt hàng trong một luồng liền mạch. |
| G2 | Tổng tiền khách trả luôn là tổng khách đã nhìn thấy và xác nhận. |
| G3 | Mỗi lần đặt hàng tạo đúng một đơn, kể cả khi khách bấm lại hoặc mất kết nối. |
| G4 | Không bao giờ bán vượt tồn kho của một size. |
| G5 | Mọi kết quả thanh toán bất thường (muộn, trùng, không rõ, hết hàng sau khi đã trả tiền) đều được ghi nhận và đưa vào hàng đợi xử lý. |
| G6 | Chủ shop tự quản lý sản phẩm, tồn kho theo size, khuyến mãi và đơn hàng mà không cần can thiệp kỹ thuật. |
| G7 (giai đoạn 2) | Khách được tư vấn mẫu giày theo môn thể thao, size và ngân sách qua khung chat. |

### Ngoài mục tiêu

- Thanh toán thật bằng VNPay production. Giai đoạn này chỉ dùng VNPay Sandbox.
- Hoàn tiền và truy vấn trạng thái giao dịch tự động. Đối soát thực hiện thủ công.
- Khách tự hủy đơn. Việc hủy do quản trị viên thực hiện.
- Giữ chỗ hàng trong lúc khách đang thanh toán online.
- Tính phí vận chuyển theo địa chỉ hoặc kết nối hãng vận chuyển. Phí ship là một mức cố định.
- Đánh giá sản phẩm, wishlist, ứng dụng di động riêng.
- Trợ lý tư vấn thay khách thêm vào giỏ hoặc đặt hàng.
- Ví điện tử MoMo. Phương thức này đã ngừng; đơn MoMo cũ chỉ còn để tra cứu.

## 3. Người dùng mục tiêu

| Persona | Nhu cầu | Nỗi đau | Hành vi chính |
| --- | --- | --- | --- |
| **Minh — khách hàng thường xuyên** (đã có tài khoản, chơi bóng chuyền) | Mua đúng mẫu, đúng size, đúng giá đã thấy; dùng voucher khi có | Giá thay đổi lúc thanh toán; không biết đơn đã tạo chưa khi mạng lỗi | Tìm theo tên, chọn size, thêm giỏ, áp voucher, thanh toán VNPay hoặc COD, theo dõi đơn |
| **Lan — khách vãng lai** (chưa có tài khoản) | Xem mẫu, giá, size còn hàng trước khi quyết định | Phải đăng ký mới xem được thông tin cơ bản | Duyệt danh mục, tìm kiếm không cần gõ dấu, hỏi trợ lý tư vấn, đăng ký khi muốn mua |
| **Chị Hà — chủ shop / quản trị viên** | Quản lý hàng theo size, chạy khuyến mãi có kiểm soát, xử lý đơn hằng ngày | Bán vượt kho; voucher bị dùng quá lượt; bỏ sót tiền khách đã trả | Cập nhật sản phẩm và tồn kho, tạo chương trình khuyến mãi, chuyển trạng thái đơn, lọc đơn cần đối soát, xem dashboard |
| **VNPay Sandbox — hệ thống thanh toán ngoài** | Gửi kết quả giao dịch và nhận xác nhận đã ghi nhận | Thông báo có thể đến muộn, đến nhiều lần hoặc bị lỡ | Nhận khách chuyển sang trang thanh toán, gửi thông báo kết quả server-to-server, chuyển khách quay lại cửa hàng |

Ngoài bốn persona trên, giai đoạn 2 có thêm một hệ thống ngoài là **dịch vụ LLM (Groq)**, giúp trợ lý tư vấn hiểu câu hỏi của khách.

## 4. User stories theo epic

| Epic | Mã | User story | Yêu cầu |
| --- | --- | --- | --- |
| E1 Tài khoản và đăng nhập | US-01 | Là khách vãng lai, tôi muốn đăng ký bằng email để có thể mua hàng. | FR-01 |
| | US-02 | Là khách hàng, tôi muốn được giữ đăng nhập trong một khoảng thời gian để không phải đăng nhập lại liên tục. | FR-02, FR-03 |
| | US-03 | Là khách hàng, tôi muốn đăng xuất để người khác dùng chung máy không vào được tài khoản của tôi. | FR-04 |
| E2 Khám phá và tìm sản phẩm | US-04 | Là khách vãng lai, tôi muốn lọc sản phẩm theo danh mục và sắp xếp theo giá để nhanh chóng thu hẹp lựa chọn. | FR-06 |
| | US-05 | Là khách vãng lai, tôi muốn gõ tên giày không dấu mà vẫn ra kết quả đúng. | FR-07 |
| | US-06 | Là khách vãng lai, tôi muốn xem giá sale, thời điểm hết sale và tồn kho từng size để quyết định mua. | FR-08 |
| E3 Giỏ hàng | US-07 | Là khách hàng, tôi muốn thêm một size cụ thể vào giỏ và được báo ngay nếu không đủ hàng. | FR-09 |
| | US-08 | Là khách hàng, tôi muốn sửa số lượng hoặc bỏ sản phẩm khỏi giỏ và thấy giá hiện hành. | FR-10 |
| E4 Xem trước giá và đặt hàng | US-09 | Là khách hàng, tôi muốn chọn một phần giỏ hàng và xem bảng giá chi tiết trước khi đặt. | FR-11 |
| | US-10 | Là khách hàng, tôi muốn được hỏi lại nếu giá thay đổi trước khi đơn được tạo, để không bị thu tiền ngoài dự kiến. | FR-12 |
| | US-11 | Là khách hàng, tôi muốn bấm lại khi mạng lỗi mà không bị tạo hai đơn, và biết đơn đã được tạo hay chưa. | FR-13 |
| | US-12 | Là chủ shop, tôi muốn hệ thống không bao giờ nhận đơn vượt tồn kho của một size. | FR-14 |
| | US-13 | Là chủ shop, tôi muốn mỗi đơn lưu lại giá và khuyến mãi tại thời điểm đặt, để sửa khuyến mãi sau đó không làm sai đơn cũ. | FR-15 |
| E5 Khuyến mãi và voucher | US-14 | Là khách hàng, tôi muốn tự động nhận mức giảm tốt nhất mà không phải tự so sánh. | FR-16, FR-17 |
| | US-15 | Là khách hàng, tôi muốn biết rõ vì sao voucher của tôi không áp dụng được. | FR-18 |
| | US-16 | Là chủ shop, tôi muốn voucher không bị dùng quá số lượt phát hành và được trả lại lượt khi đơn bị hủy. | FR-19 |
| E6 Thanh toán | US-17 | Là khách hàng, tôi muốn trả tiền khi nhận hàng (COD). | FR-20 |
| | US-18 | Là khách hàng, tôi muốn thanh toán online qua VNPay và thấy kết quả ngay khi quay lại cửa hàng. | FR-21, FR-22, FR-23, FR-24 |
| | US-19 | Là khách hàng, tôi muốn mở lại trang thanh toán nếu lỡ đóng, khi phiên còn hiệu lực. | FR-25 |
| | US-20 | Là chủ shop, tôi muốn đơn chờ thanh toán quá hạn được tự hủy và trả lại lượt voucher. | FR-26 |
| | US-21 | Là chủ shop, tôi muốn mọi khoản tiền đến muộn hoặc kết quả không rõ được đánh dấu để tôi xử lý. | FR-27 |
| E7 Theo dõi đơn hàng | US-22 | Là khách hàng, tôi muốn xem lịch sử và trạng thái các đơn của mình. | FR-28 |
| E8 Quản trị | US-23 | Là quản trị viên, tôi muốn quản lý sản phẩm, tồn kho theo size và danh mục. | FR-29 |
| | US-24 | Là quản trị viên, tôi muốn tạo chương trình khuyến mãi có thời hạn, gồm giảm theo sản phẩm, giảm theo giá trị đơn và voucher. | FR-30 |
| | US-25 | Là quản trị viên, tôi muốn lọc đơn theo trạng thái, phương thức và cờ đối soát. | FR-31 |
| | US-26 | Là quản trị viên, tôi muốn chuyển trạng thái đơn theo đúng quy trình, có hoàn kho khi hủy. | FR-32 |
| | US-27 | Là quản trị viên, tôi muốn xem danh sách người dùng và cấp quyền quản trị. | FR-33 |
| | US-28 | Là chủ shop, tôi muốn xem nhanh doanh thu, đơn theo trạng thái và hàng sắp hết. | FR-34 |
| E9 Trợ lý tư vấn AI (giai đoạn 2) | US-29 | Là khách vãng lai, tôi muốn mô tả nhu cầu (môn thể thao, size, ngân sách) và nhận gợi ý mẫu còn hàng. | FR-35 |
| | US-30 | Là chủ shop, tôi muốn trợ lý không bị lạm dụng và không tự ý tạo giao dịch. | FR-36 |

## 5. Yêu cầu chức năng

Ưu tiên: **P0** là bắt buộc để bán được hàng, **P1** quan trọng, **P2** bổ sung. Giai đoạn: **MVP** đã phát hành, **GĐ2** đang phát triển.

### 5.1 Bảng yêu cầu

| Mã | Tên | Mô tả | Vai trò | Ưu tiên | Giai đoạn |
| --- | --- | --- | --- | --- | --- |
| **E1** | | | | | |
| FR-01 | Đăng ký | Người dùng đăng ký bằng email và mật khẩu. Tài khoản mới luôn có vai trò khách hàng. Email đã tồn tại bị từ chối. | Khách vãng lai | P0 | MVP |
| FR-02 | Đăng nhập | Đăng nhập bằng email và mật khẩu. Sai thông tin thì nhận một thông báo chung, không cho biết sai email hay sai mật khẩu. | Khách vãng lai | P0 | MVP |
| FR-03 | Duy trì phiên | Phiên truy cập ngắn hạn được làm mới tự động bằng một token dài hạn. Mỗi lần làm mới, token cũ bị vô hiệu. Nếu một token đã vô hiệu bị dùng lại, mọi phiên của tài khoản đó bị thu hồi. | Khách hàng, Quản trị viên | P0 | MVP |
| FR-04 | Đăng xuất | Người dùng đăng xuất; thông tin phiên trên trình duyệt bị xóa. | Khách hàng, Quản trị viên | P1 | MVP |
| FR-05 | Phân quyền | Khách vãng lai chỉ xem được catalog. Giỏ hàng, đặt hàng và đơn hàng cần đăng nhập. Chức năng quản trị chỉ dành cho quản trị viên. | Tất cả | P0 | MVP |
| **E2** | | | | | |
| FR-06 | Duyệt catalog | Danh sách sản phẩm có phân trang (tối đa 50 sản phẩm mỗi trang), lọc theo danh mục, sắp xếp theo tên, giá hoặc độ liên quan. | Tất cả | P0 | MVP |
| FR-07 | Tìm kiếm | Tìm theo tên sản phẩm, không phân biệt hoa thường và dấu tiếng Việt (kể cả "d"/"đ"). Từ khóa dài 2–100 ký tự. Kết quả khớp chính xác xếp trước, rồi đến khớp đầu từ, rồi khớp một phần. | Tất cả | P1 | MVP |
| FR-08 | Chi tiết sản phẩm | Hiển thị giá gốc, giá sale hiện hành, % giảm, thời điểm hết sale và tồn kho từng size. | Tất cả | P0 | MVP |
| **E3** | | | | | |
| FR-09 | Thêm vào giỏ | Thêm một size cụ thể với số lượng mong muốn. Tổng số lượng trong giỏ của size đó không được vượt tồn kho. | Khách hàng | P0 | MVP |
| FR-10 | Quản lý giỏ | Xem, sửa số lượng, xóa dòng. Giỏ luôn hiển thị giá sale hiện hành. | Khách hàng | P0 | MVP |
| **E4** | | | | | |
| FR-11 | Xem trước giá | Với các dòng được chọn (mặc định cả giỏ) và voucher tùy chọn, hệ thống trả bảng giá gồm giá từng dòng, tạm tính, ưu đãi đơn, phí ship, tổng và kết quả voucher. Xem trước không giữ hàng và không trừ lượt voucher. | Khách hàng | P0 | MVP |
| FR-12 | Đặt hàng với xác nhận giá | Khách gửi kèm tổng tiền đã xác nhận. Hệ thống tính lại toàn bộ giá phía server; nếu tổng khác thì từ chối với mã `PRICE_CHANGED`, trả bảng giá mới và không tạo đơn. | Khách hàng | P0 | MVP |
| FR-13 | Không tạo trùng đơn | Mỗi lần đặt hàng mang một khóa idempotency. Gửi lại cùng khóa không tạo đơn thứ hai. Khách có thể hỏi kết quả theo khóa đó trong 24 giờ. | Khách hàng | P0 | MVP |
| FR-14 | Không bán vượt tồn kho | Tồn kho từng size không bao giờ âm. Khi nhiều khách cùng mua đơn vị cuối cùng, chỉ một đơn thành công. | Hệ thống | P0 | MVP |
| FR-15 | Snapshot giá | Đơn lưu giá gốc, giá sau giảm, % giảm, chương trình áp dụng, mã voucher hoặc ưu đãi đơn, phí ship và tổng tại thời điểm đặt. | Hệ thống | P0 | MVP |
| **E5** | | | | | |
| FR-16 | Giảm theo sản phẩm | Nếu nhiều mức giảm cùng áp cho một sản phẩm, chỉ mức cao nhất được dùng. Đơn giá sau giảm làm tròn tới đồng. Chương trình có hiệu lực từ thời điểm bắt đầu đến **trước** thời điểm kết thúc. | Hệ thống | P1 | MVP |
| FR-17 | Một ưu đãi đơn hàng | Mỗi đơn có tối đa một ưu đãi cấp đơn: ưu đãi theo giá trị đơn tốt nhất **hoặc** voucher. Voucher thắng khi giảm bằng hoặc nhiều hơn. Ngưỡng tối thiểu so với tạm tính sau giảm theo sản phẩm. Mức trần là giới hạn trên. Phí ship cộng sau cùng và không được giảm. | Hệ thống | P0 | MVP |
| FR-18 | Kiểm tra voucher | Voucher bị từ chối có lý do rõ ràng: không tồn tại, chương trình tạm dừng, chưa bắt đầu, đã hết hạn, voucher tạm dừng, hết lượt, chưa đạt giá trị tối thiểu, đã dùng. Voucher hợp lệ nhưng giảm ít hơn ưu đãi đơn sẵn có chỉ được thông báo, không chặn đặt hàng. | Khách hàng | P1 | MVP |
| FR-19 | Vòng đời voucher | Chỉ voucher thắng mới bị trừ lượt, cùng lúc với việc tạo đơn. Mỗi khách chỉ có một lượt dùng đang hiệu lực cho mỗi voucher. Hủy đơn trả lại lượt đúng một lần; đơn hoàn tất giữ lượt. | Hệ thống | P0 | MVP |
| **E6** | | | | | |
| FR-20 | Thanh toán COD | Đơn COD vào trạng thái `PENDING`, trừ tồn kho và xóa các dòng đã mua khỏi giỏ ngay khi đặt. Thanh toán chuyển `PAID` khi đơn hoàn tất. Đơn 0 đồng chỉ cho phép COD. | Khách hàng | P0 | MVP |
| FR-21 | Tạo phiên VNPay | Khi VNPay được bật và tổng từ 5.000 đồng trở lên, đơn vào `AWAITING_PAYMENT` kèm một liên kết thanh toán đã ký, hiệu lực 15 phút. Chưa trừ tồn kho, chưa xóa giỏ. | Khách hàng | P0 | MVP |
| FR-22 | Ghi nhận kết quả thanh toán | Chỉ chấp nhận thông báo có chữ ký hợp lệ, đúng merchant, đúng mã giao dịch và đúng số tiền. Chỉ cặp mã thành công chính thức mới được coi là đã thanh toán; khi đó hệ thống trừ tồn kho, xác nhận đơn (`CONFIRMED`) và xóa giỏ. Thông báo trùng không bị xử lý lại. Xác nhận gửi VNPay chỉ sau khi đã lưu xong. | VNPay Sandbox | P0 | MVP |
| FR-23 | Quay lại từ cổng thanh toán | Khi khách được chuyển về cửa hàng, hệ thống chỉ chuyển tiếp tới trang kết quả, không thay đổi trạng thái đơn hay thanh toán. | Khách hàng | P0 | MVP |
| FR-24 | Trang kết quả thanh toán | Trang kết quả hỏi trạng thái tối đa 8 lần, giãn cách 2, 4 rồi 8 giây. Hết số lần mà chưa có kết quả thì báo cho khách rằng hệ thống chưa nhận được kết quả thanh toán. Chỉ chủ đơn xem được. | Khách hàng | P0 | MVP |
| FR-25 | Mở lại phiên thanh toán | Khách mở lại đúng liên kết cũ khi đơn còn chờ thanh toán và phiên chưa hết hạn. Không tạo phiên mới. | Khách hàng | P1 | MVP |
| FR-26 | Hết hạn thanh toán | Hệ thống quét định kỳ mỗi 5 phút. Đơn VNPay chưa thanh toán và quá hạn bị hủy, trả lại lượt voucher, và thanh toán được gắn cờ `RECONCILIATION_REQUIRED`. | Hệ thống | P0 | MVP |
| FR-27 | Kết quả bất thường | Tiền về sau khi đơn đã hủy, hoặc khi hết hàng: thanh toán được ghi `PAID` và gắn cờ `REQUIRED_MANUAL`; nếu hết hàng thì đơn bị hủy. Kết quả không thuộc cặp thành công: gắn cờ `RECONCILIATION_REQUIRED`, đơn giữ nguyên trạng thái. | Hệ thống | P0 | MVP |
| **E7** | | | | | |
| FR-28 | Lịch sử đơn | Khách xem danh sách đơn có phân trang và chi tiết từng đơn, gồm trạng thái đơn và trạng thái thanh toán. Không xem được đơn của người khác. | Khách hàng | P0 | MVP |
| **E8** | | | | | |
| FR-29 | Quản lý sản phẩm và danh mục | Thêm, sửa, xóa sản phẩm với danh sách size và tồn kho; quản lý danh mục. Một sản phẩm không có hai size trùng nhau. Hai người sửa tồn kho cùng lúc thì người sau nhận thông báo xung đột thay vì ghi đè. | Quản trị viên | P1 | MVP |
| FR-30 | Quản lý khuyến mãi | Tạo, sửa, bật/tắt chương trình có thời hạn, gồm voucher (mã, %, ngưỡng, trần, số lượt), bậc giảm theo giá trị đơn, và giảm theo sản phẩm. Khuyến mãi đã gắn với đơn thì không xóa được, chỉ tắt được. Không giảm số lượt xuống dưới số đã dùng. | Quản trị viên | P1 | MVP |
| FR-31 | Danh sách đơn và đối soát | Lọc đơn theo trạng thái đơn, email khách, phương thức, trạng thái thanh toán và cờ đối soát (`RECONCILIATION_REQUIRED`, `REQUIRED_MANUAL`). | Quản trị viên | P0 | MVP |
| FR-32 | Chuyển trạng thái đơn | Chỉ cho phép chuyển trạng thái theo quy trình ở mục 6.6. Hủy đơn đã trừ kho thì hoàn kho. Đơn VNPay chỉ được giao hoặc hoàn tất khi đã thanh toán và không có cờ đối soát. Hủy đơn VNPay đã thanh toán thì gắn cờ `REQUIRED_MANUAL`. | Quản trị viên | P0 | MVP |
| FR-33 | Quản lý người dùng | Xem và lọc người dùng theo vai trò, email; đổi vai trò. Quản trị viên không thể tự đổi vai trò của chính mình. | Quản trị viên | P2 | MVP |
| FR-34 | Dashboard | Doanh thu tổng và hôm nay (chỉ tính đơn hoàn tất), số đơn theo trạng thái, số người dùng, số sản phẩm, số size sắp hết (1–5 đôi) và hết hàng, sản phẩm bán chạy, đơn gần đây. | Quản trị viên | P2 | MVP |
| **E9** | | | | | |
| FR-35 | Tư vấn hội thoại | Khách hỏi bằng tiếng Việt tự nhiên. Trợ lý hiểu môn thể thao, size, ngân sách ("dưới 1tr5", "tầm 1.500k") và các câu nối tiếp ("đôi đó còn size 41 không?"). Trợ lý gợi ý sản phẩm còn hàng với giá và liên kết lấy từ catalog hiện hành. | Khách vãng lai, Khách hàng | P2 | GĐ2 |
| FR-36 | An toàn trợ lý | Tắt mặc định. Mỗi IP tối đa 12 lượt mỗi phút; phiên hết hạn sau 30 phút không hoạt động; tin nhắn tối đa 1.000 ký tự. Trợ lý chỉ đọc dữ liệu, không thêm giỏ, không đặt hàng, và không tự nghĩ ra mã giảm giá hay chính sách. | Hệ thống | P1 | GĐ2 |

### 5.2 Tiêu chí chấp nhận cho các quy tắc cốt lõi

**FR-12 — Xác nhận lại khi giá đổi**
- *Given* khách đã xem trước tổng 1.200.000 đồng, *when* quản trị viên tắt chương trình giảm giá trước khi khách bấm đặt hàng, *then* hệ thống trả `PRICE_CHANGED` kèm bảng giá mới, không tạo đơn, không trừ tồn kho và lượt voucher.
- *Given* bảng giá chi tiết thay đổi nhưng tổng vẫn bằng tổng đã xác nhận, *when* khách đặt hàng, *then* đơn được tạo và lưu cách tính giá thực tế đã áp dụng.

**FR-13 — Không tạo trùng đơn**
- *Given* một yêu cầu đặt hàng đã thành công với khóa K, *when* trình duyệt gửi lại yêu cầu với khóa K, *then* không có đơn thứ hai và khách nhận thông báo yêu cầu đã được xử lý.
- *Given* khách mất phản hồi sau khi bấm đặt hàng, *when* khách hỏi kết quả bằng khóa K, *then* hệ thống trả đúng đơn đã tạo nếu khách là chủ đơn, hoặc báo "chưa có kết quả" nếu đơn chưa được tạo.
- *Given* yêu cầu đặt hàng với khóa K thất bại (ví dụ `PRICE_CHANGED`), *when* xem dữ liệu, *then* không có đơn nào gắn với khóa K.

**FR-14 — Không bán vượt tồn kho**
- *Given* size 42 còn đúng 1 đôi, *when* hai khách cùng đặt COD đôi đó cùng lúc, *then* đúng một đơn thành công, đơn kia bị từ chối, và tồn kho bằng 0, không âm.

**FR-19 — Vòng đời voucher**
- *Given* voucher còn 1 lượt, *when* hai khách cùng đặt hàng với voucher đó, *then* chỉ một đơn được tạo; khách còn lại nhận `VOUCHER_SOLD_OUT` cùng bảng giá mới để xác nhận lại.
- *Given* một đơn dùng voucher bị hủy, *when* hủy được xử lý lại lần nữa (ví dụ hết hạn và quản trị viên hủy gần như cùng lúc), *then* lượt voucher chỉ được trả lại một lần.
- *Given* voucher thua ưu đãi theo giá trị đơn, *when* đặt hàng, *then* voucher không bị trừ lượt.

**FR-22 — Ghi nhận kết quả thanh toán**
- *Given* thông báo thành công hợp lệ cho đơn đang `AWAITING_PAYMENT` và còn đủ hàng, *when* hệ thống xử lý, *then* thanh toán là `PAID`, đơn là `CONFIRMED`, tồn kho giảm đúng số lượng, các dòng đã mua bị xóa khỏi giỏ.
- *Given* cùng thông báo đó được gửi lại, *when* hệ thống xử lý, *then* tồn kho và lượt voucher không thay đổi thêm, và VNPay nhận phản hồi "đã ghi nhận".
- *Given* thông báo có chữ ký sai hoặc số tiền khác đơn, *when* hệ thống xử lý, *then* đơn và thanh toán không thay đổi.

**FR-26 — Hết hạn thanh toán**
- *Given* đơn VNPay đã quá 15 phút mà chưa có kết quả, *when* lượt quét định kỳ tiếp theo chạy, *then* đơn là `CANCELLED`, lượt voucher được trả lại, thanh toán vẫn `PENDING` và có cờ `RECONCILIATION_REQUIRED`.
- *Given* đơn COD đang `PENDING`, *when* lượt quét chạy, *then* đơn không bị ảnh hưởng.

**FR-27 — Kết quả muộn hoặc không rõ**
- *Given* đơn VNPay đã bị hủy do hết hạn, *when* thông báo thành công hợp lệ đến muộn, *then* đơn vẫn `CANCELLED`, thanh toán là `PAID` với cờ `REQUIRED_MANUAL`, và đơn xuất hiện khi quản trị viên lọc theo cờ này.
- *Given* đơn đang chờ thanh toán nhưng size đã hết, *when* thông báo thành công đến, *then* đơn bị hủy, thanh toán `PAID` với cờ `REQUIRED_MANUAL`, và lượt voucher được trả lại.

## 6. Luồng người dùng và quy trình

### 6.1 Sơ đồ use case tổng thể

Sơ đồ cho thấy ai làm gì với XOÀI. "Đặt hàng" luôn bao gồm bước xem trước và xác nhận giá (include). "Áp voucher" và "Thanh toán VNPay" chỉ xảy ra khi khách chọn (extend).

![Sơ đồ use case tổng thể](diagrams/img/use-case.png)

### 6.2 Luồng mua hàng

Khách đi từ giỏ hàng, qua bước xem trước, tới đặt hàng. Có hai nhánh buộc khách xác nhận lại: giá đã đổi (`PRICE_CHANGED`) và voucher vừa hết lượt (`VOUCHER_SOLD_OUT`). Đơn COD hoàn tất ngay; đơn VNPay chuyển sang luồng ở mục 6.4.

![Luồng mua hàng từ giỏ đến đặt hàng](diagrams/img/activity-purchase.png)

### 6.3 Quy tắc tính giá khuyến mãi

Giá được tính theo ba lớp cố định: giảm theo sản phẩm, rồi một ưu đãi cấp đơn duy nhất, cuối cùng cộng phí ship. Thứ tự này giúp khách luôn nhận mức giảm tốt nhất mà cửa hàng không bao giờ giảm chồng nhiều lớp ở cấp đơn.

![Quy tắc tính giá khuyến mãi](diagrams/img/activity-promotion-pricing.png)

### 6.4 Đặt hàng một lần duy nhất

Toàn bộ việc đặt hàng diễn ra trong một transaction: ghi khóa, tính lại giá, tạo đơn, trừ kho, trừ lượt voucher. Hoặc mọi bước cùng thành công, hoặc không bước nào có hiệu lực. Khi mất phản hồi, web app dùng lại cùng khóa để hỏi kết quả thay vì gửi một đơn mới.

![Đặt hàng một lần duy nhất với khóa idempotency](diagrams/img/sequence-checkout.png)

### 6.5 Thanh toán VNPay Sandbox

Trạng thái thanh toán chỉ thay đổi khi nhận được thông báo server-to-server (IPN) đã kiểm chữ ký. Việc trình duyệt quay lại cửa hàng chỉ dùng để hiển thị. Trang kết quả hỏi lại vài lần, vì IPN có thể đến sau khi khách đã quay về.

![Thanh toán qua VNPay Sandbox](diagrams/img/sequence-vnpay.png)

### 6.6 Vòng đời đơn hàng

Đơn COD bắt đầu ở `PENDING`, còn đơn VNPay bắt đầu ở `AWAITING_PAYMENT` và chỉ sang `CONFIRMED` khi tiền đã về. `DONE` và `CANCELLED` là trạng thái cuối. Khách không tự hủy được đơn; việc hủy đến từ quản trị viên hoặc từ việc hết hạn thanh toán.

![Vòng đời đơn hàng](diagrams/img/state-order-payment.png)

### 6.7 Trạng thái thanh toán và cờ đối soát

Mỗi khoản thanh toán có hai thông tin độc lập: trạng thái tiền (`PENDING`, `PAID`, `FAILED`) và cờ đối soát (`NONE`, `RECONCILIATION_REQUIRED`, `REQUIRED_MANUAL`). Cờ đối soát chỉ dùng cho VNPay, và là cách hệ thống đưa các trường hợp bất thường vào hàng đợi của quản trị viên.

![Trạng thái thanh toán và cờ đối soát](diagrams/img/state-payment.png)

### 6.8 Trợ lý tư vấn (giai đoạn 2)

Trợ lý dùng LLM để hiểu câu hỏi, nhưng mọi thông tin sản phẩm, giá và tồn kho đều lấy từ catalog của cửa hàng. Trợ lý không bao giờ tạo giao dịch thay khách.

![Trợ lý tư vấn XOÀI (giai đoạn 2)](diagrams/img/sequence-ai-chat.png)

## 7. Yêu cầu phi chức năng

| Mã | Nhóm | Yêu cầu | Tiêu chí |
| --- | --- | --- | --- |
| NFR-01 | Bảo mật | Mật khẩu không được lưu dạng đọc được. | Mật khẩu băm bằng BCrypt; không API nào trả mật khẩu. |
| NFR-02 | Bảo mật | Phiên đăng nhập ngắn hạn, có thể thu hồi. | Access token hết hạn sau 15 phút; refresh token sau 7 ngày, nằm trong cookie `HttpOnly`, chỉ lưu dạng băm ở máy chủ, xoay vòng mỗi lần dùng. |
| NFR-03 | Bảo mật | Chống dò mật khẩu và spam. | Giới hạn mỗi phút, tính theo IP hoặc theo tài khoản: đăng nhập 5, đăng ký 3, làm mới phiên 10, đặt hàng 10, thao tác giỏ 30, đọc catalog 100. Vượt ngưỡng trả HTTP 429 kèm thời gian chờ. |
| NFR-04 | Bảo mật | Kết quả thanh toán không thể giả mạo. | Mọi thông báo từ cổng thanh toán phải có chữ ký HMAC-SHA512 hợp lệ, đúng merchant và đúng số tiền; thông báo không hợp lệ không làm thay đổi dữ liệu. |
| NFR-05 | Bảo mật | Chỉ đúng người xem đúng dữ liệu. | Khách chỉ đọc được đơn và thanh toán của mình; chỉ các origin được cấu hình mới gọi được API từ trình duyệt. |
| NFR-06 | Toàn vẹn và đồng thời | Đặt hàng là nguyên tử. | Đơn, thanh toán, tồn kho, giỏ, lượt voucher và khóa idempotency được ghi trong cùng một transaction. |
| NFR-07 | Toàn vẹn và đồng thời | Xử lý tranh chấp an toàn. | Tồn kho, lượt voucher và trạng thái đơn được bảo vệ bằng khóa hoặc kiểm tra phiên bản; ràng buộc cơ sở dữ liệu chặn tồn kho âm và số lượt dùng vượt số phát hành. |
| NFR-08 | Toàn vẹn và đồng thời | Tiền tệ chính xác. | Mọi số tiền là số nguyên VND không âm; quy tắc làm tròn cố định như FR-16 và FR-17. |
| NFR-09 | Tính sẵn sàng | Không mất kết quả thanh toán khi lỗi tạm thời. | Chỉ xác nhận với cổng thanh toán sau khi đã lưu thành công; nếu lưu lỗi thì phản hồi để cổng gửi lại. |
| NFR-10 | Vận hành | Thay đổi schema có kiểm soát. | Mọi thay đổi cơ sở dữ liệu đi qua migration có phiên bản; ứng dụng từ chối khởi động nếu schema không khớp. |
| NFR-11 | Vận hành | Kiểm thử tự động trước khi tích hợp. | Mỗi lần push hoặc mở pull request đều chạy toàn bộ test backend và đóng gói ứng dụng; thay đổi frontend được build lại tự động. |
| NFR-12 | Vận hành | Triển khai lặp lại được. | Backend đóng gói thành Docker image chạy bằng user không phải root; cấu hình nhạy cảm chỉ truyền qua biến môi trường. |
| NFR-13 | Khả năng sử dụng | Dùng được trên điện thoại. | Mục tiêu: các trang mua hàng (danh sách, chi tiết, giỏ, đặt hàng, kết quả) không bị cuộn ngang trên màn hình rộng từ 375px. |
| NFR-14 | Khả năng sử dụng | Thông báo lỗi giúp khách tự xử lý. | Mỗi lỗi đặt hàng và voucher có mã ổn định và thông điệp tiếng Việt cho biết khách cần làm gì tiếp. |
| NFR-15 | Hiệu năng | Phản hồi kịp thời khi máy chủ đã sẵn sàng. | Mục tiêu p95: đọc catalog và tìm kiếm dưới 500 ms, đặt hàng dưới 1 giây, không tính lần khởi động lạnh. Một lượt trả lời của trợ lý có thời gian chờ tối đa 30 giây. |

## 8. Chỉ số thành công

Đây là các mục tiêu đặt cho sản phẩm, không phải số liệu đã đo.

| Mã | Chỉ số | Mục tiêu | Cách đo |
| --- | --- | --- | --- |
| SM-01 | Số đơn trùng do gửi lại cùng một lần đặt hàng | 0 | Đếm khóa idempotency gắn với nhiều hơn một đơn |
| SM-02 | Số lần bán vượt tồn kho | 0, kể cả dưới tải đồng thời | Tồn kho âm, hoặc số lượng bán của một size vượt số nhập |
| SM-03 | Tỷ lệ kết quả thanh toán bất thường được gắn cờ | 100% | Mọi đơn VNPay bị hủy mà có thanh toán `PAID` đều có cờ `REQUIRED_MANUAL` |
| SM-04 | Thời gian xử lý đơn có cờ đối soát | Xử lý trong vòng 1 ngày làm việc | Thời điểm gắn cờ so với thời điểm quản trị viên xử lý (cần bổ sung ghi nhận) |
| SM-05 | Số lượt voucher vượt số phát hành | 0 | So sánh số lượt dùng với số lượt phát hành |
| SM-06 | Tỷ lệ hoàn tất đặt hàng | Đặt mục tiêu sau khi có số liệu cơ sở | Số đơn tạo thành công trên số lần xem trước giá (cần bổ sung analytics) |
| SM-07 | Tỷ lệ `PRICE_CHANGED` trên tổng số lần đặt hàng | Theo dõi xu hướng; tăng đột biến là dấu hiệu khuyến mãi bị đổi khi đang có khách | Đếm phản hồi `PRICE_CHANGED` |
| SM-08 (GĐ2) | Tỷ lệ phiên trợ lý dẫn tới xem trang sản phẩm | Đặt mục tiêu khi mở trợ lý cho khách | Số lượt bấm liên kết sản phẩm từ khung chat trên số phiên |

## 9. Phạm vi và lộ trình phát hành

| Giai đoạn | Trạng thái | Nội dung |
| --- | --- | --- |
| **MVP** | Đã hoàn thiện | E1–E8: tài khoản, catalog và tìm kiếm không dấu, giỏ hàng, xem trước giá và đặt hàng idempotent, khuyến mãi ba lớp và voucher, COD, VNPay Sandbox với hết hạn tự động và cờ đối soát, trang quản trị, dashboard, CI, triển khai trên hạ tầng đám mây miễn phí. |
| **Giai đoạn 2** | Đang phát triển | E9: trợ lý tư vấn sneaker bằng hội thoại tiếng Việt. Đang hoàn thiện cách xử lý câu nối tiếp, giữ ngữ cảnh và chất lượng gợi ý. Tắt mặc định cho đến khi sẵn sàng. |
| **Hướng mở rộng** | Chưa lên kế hoạch | Truy vấn trạng thái giao dịch tự động (QueryDR) để giảm đối soát thủ công; hoàn tiền qua API; xử lý cờ đối soát ngay trong trang quản trị; cho phép nhiều lần thanh toán cho một đơn; VNPay production; khách tự hủy đơn; giữ chỗ hàng khi đang thanh toán; phí ship theo địa chỉ. |

**Cố ý để ngoài giai đoạn này:** hoàn tiền và đối soát tự động (cần hợp đồng merchant thật), giữ chỗ hàng (tăng độ phức tạp, dễ bị giữ hàng ảo), và trợ lý tạo giao dịch (rủi ro đặt nhầm và lạm dụng).

## 10. Giả định, ràng buộc, phụ thuộc

**Giả định**
- Khách hàng có email và đăng ký tài khoản trước khi mua.
- Lượng truy cập ở mức một cửa hàng nhỏ, một instance backend là đủ.
- Quản trị viên kiểm tra danh sách đơn có cờ đối soát ít nhất mỗi ngày làm việc.

**Ràng buộc**
- VNPay chỉ ở môi trường Sandbox, tiền là tiền thử nghiệm. Thanh toán VNPay tắt mặc định và cần URL HTTPS công khai để nhận thông báo.
- Tổng tối thiểu cho VNPay là 5.000 đồng; phiên thanh toán có hiệu lực 15 phút.
- Hạ tầng miễn phí có thể ngủ khi không có truy cập; request đầu tiên sau đó chậm hơn (cold start), và thông báo thanh toán gửi lúc máy chủ đang khởi động có thể bị lỡ.
- Giới hạn tần suất và bộ nhớ đệm nằm trong từng instance; chạy nhiều instance thì các giới hạn này không được chia sẻ.
- Trợ lý tư vấn chạy một worker để giữ phiên hội thoại và hạn mức LLM nhất quán; khởi động lại worker sẽ xóa các phiên.

**Phụ thuộc**
- PostgreSQL có extension `pg_trgm` và `unaccent` (phục vụ tìm kiếm không dấu).
- VNPay Sandbox: cổng thanh toán và thông báo kết quả.
- Groq Cloud (model `openai/gpt-oss-20b`) cho trợ lý ở giai đoạn 2, chịu hạn mức của gói đang dùng.
- Dịch vụ hosting cho backend (Docker), frontend (static site) và cơ sở dữ liệu.

## 11. Rủi ro và giảm thiểu

| Rủi ro | Tác động | Khả năng | Giảm thiểu |
| --- | --- | --- | --- |
| Mất thông báo IPN (máy chủ ngủ, lỗi mạng) | Khách đã trả tiền nhưng đơn bị hủy khi hết hạn | Trung bình | Chỉ xác nhận sau khi lưu để cổng gửi lại; đơn hết hạn luôn được gắn `RECONCILIATION_REQUIRED`; quản trị viên tra cứu trên cổng merchant |
| Tiền về sau khi đơn đã hủy | Giữ tiền của khách mà không giao hàng | Trung bình | Ghi nhận `PAID` và gắn `REQUIRED_MANUAL`; đơn hiện trong bộ lọc đối soát để giao bù hoặc hoàn tiền thủ công |
| Hết hàng sau khi khách đã thanh toán | Khách mất tiền, không có hàng | Thấp–trung bình (không giữ chỗ hàng) | Hủy đơn, trả lượt voucher, gắn `REQUIRED_MANUAL`; cân nhắc giữ chỗ hàng ở giai đoạn sau |
| Thông báo thanh toán giả mạo | Đơn được xác nhận mà không có tiền | Thấp | Kiểm chữ ký, merchant, mã giao dịch, số tiền; trang quay lại từ cổng không thay đổi trạng thái |
| Hai khách tranh mua đôi cuối hoặc lượt voucher cuối | Bán vượt kho, voucher vượt lượt | Cao vào lúc sale | Transaction cùng khóa và ràng buộc dữ liệu; người thua nhận thông báo rõ và bảng giá mới |
| Quản trị viên sửa khuyến mãi khi khách đang đặt hàng | Khách trả khác số đã thấy | Trung bình | Bắt buộc xác nhận lại qua `PRICE_CHANGED`; đơn lưu snapshot giá |
| Lạm dụng trợ lý tư vấn (spam, đốt hạn mức LLM) | Chi phí tăng, trợ lý ngừng phục vụ | Trung bình | Giới hạn lượt theo IP và theo worker, hạn mức token theo phút và ngày, tắt mặc định, giới hạn độ dài tin nhắn |
| Trợ lý trả lời sai giá, sai tồn kho hoặc bịa chính sách | Khách hiểu lầm, mất uy tín | Trung bình | Giá và tồn kho luôn lấy từ catalog; khi đặt hàng giá được tính lại; trợ lý chuyển câu hỏi chính sách sang kênh chính thức |
| Đăng nhập trái phép bằng token bị lộ | Chiếm tài khoản | Thấp | Access token ngắn hạn; xoay vòng refresh token; dùng lại token cũ thì thu hồi mọi phiên |

## 12. Câu hỏi mở

1. Thời hạn cam kết xử lý đơn có cờ đối soát là bao lâu, và ai chịu trách nhiệm?
2. Có cho khách tự hủy đơn khi đơn còn `PENDING` (COD) không? Nếu có, giới hạn thời gian là bao lâu?
3. Khi chuyển sang VNPay production, có tích hợp QueryDR và hoàn tiền qua API ngay hay vẫn xử lý thủ công một thời gian?
4. Có giữ chỗ hàng trong 15 phút chờ thanh toán VNPay không, chấp nhận rủi ro giữ hàng ảo?
5. Đăng xuất có cần thu hồi phiên trên mọi thiết bị, hay chỉ trên thiết bị hiện tại?
6. Phí ship cố định có đổi theo khu vực hoặc miễn phí trên một ngưỡng giá trị đơn không?
7. Tiêu chí nào để bật trợ lý tư vấn cho toàn bộ khách (độ chính xác gợi ý, chi phí LLM mỗi phiên)?
8. Cần bổ sung công cụ analytics nào để đo SM-04, SM-06 và SM-08?

## 13. Cân nhắc kỹ thuật

- **Kiến trúc:** web app React (SPA) gọi REST API có phiên bản của một backend Spring Boot. Backend là monolith chia module theo tính năng: catalog, giỏ, đặt hàng, khuyến mãi, đơn hàng, thanh toán, xác thực. Một monolith đủ cho quy mô hiện tại và giữ được transaction đơn giản.
- **Cơ sở dữ liệu:** PostgreSQL. Chọn vì transaction và khóa dòng đáng tin cậy, ràng buộc dữ liệu mạnh, và có sẵn tìm kiếm trigram cùng bỏ dấu cho tiếng Việt. Schema quản lý bằng Flyway.
- **Idempotency:** khóa idempotency lưu trong cơ sở dữ liệu, ghi cùng transaction với đơn và gắn vào đơn khi commit, nên không cần thêm bộ nhớ đệm phân tán.
- **Đồng thời:** optimistic locking cho cập nhật tồn kho thông thường; khóa dòng cho các luồng tranh chấp trực tiếp (thông báo thanh toán, hết hạn, quản trị viên đổi trạng thái).
- **Giá phía server:** một bộ tính giá thuần (không phụ thuộc cơ sở dữ liệu) dùng chung cho xem trước và đặt hàng, nên hai bước luôn cho cùng kết quả với cùng đầu vào.
- **Thanh toán:** mỗi phương thức là một strategy riêng (COD, VNPay), nên thêm phương thức mới không ảnh hưởng luồng đặt hàng.
- **Xác thực:** JWT không trạng thái cho API; refresh token trong cookie `HttpOnly` để giảm rủi ro bị script đọc.
- **Trợ lý tư vấn:** dịch vụ FastAPI tách riêng để cô lập phụ thuộc LLM và hạn mức; chỉ đọc catalog qua API công khai, không truy cập cơ sở dữ liệu.
- **Triển khai:** backend chạy Docker, frontend là static site; CI trên GitHub Actions.

## 14. Phụ lục

### 14.1 Thuật ngữ

| Thuật ngữ | Nghĩa |
| --- | --- |
| COD | Thanh toán khi nhận hàng |
| VNPay Sandbox | Môi trường thử nghiệm của cổng VNPay, dùng tiền giả lập |
| IPN | Thông báo kết quả thanh toán từ cổng gửi thẳng tới máy chủ cửa hàng (server-to-server) |
| Return | Trình duyệt của khách được cổng chuyển về cửa hàng sau khi thanh toán; chỉ dùng để hiển thị |
| Idempotency key | Mã duy nhất cho một lần đặt hàng; gửi lại cùng mã không tạo thêm đơn |
| Preview / xem trước giá | Bảng giá tính trước khi đặt hàng, không giữ hàng và không trừ lượt voucher |
| Snapshot giá | Bản lưu giá và khuyến mãi tại thời điểm đặt, không đổi theo khuyến mãi sau này |
| Giảm theo sản phẩm | Mức % giảm áp cho từng sản phẩm trong một chương trình |
| Ưu đãi theo giá trị đơn | Bậc giảm % khi tạm tính đạt ngưỡng tối thiểu, có thể có mức trần |
| Voucher | Mã giảm giá có số lượt giới hạn; mỗi khách dùng một lần cho mỗi voucher |
| `PRICE_CHANGED` | Phản hồi khi tổng tính lại khác tổng khách đã xác nhận |
| `VOUCHER_SOLD_OUT` | Phản hồi khi voucher hết lượt vào đúng lúc đặt hàng |
| `RECONCILIATION_REQUIRED` | Cờ: chưa rõ kết quả thanh toán, cần đối chiếu với cổng |
| `REQUIRED_MANUAL` | Cờ: đã nhận tiền nhưng không giao được hàng, cần giao bù hoặc hoàn tiền thủ công |
| QueryDR | API truy vấn trạng thái giao dịch của VNPay (hướng mở rộng) |
| Cold start | Độ trễ khi máy chủ trên hạ tầng miễn phí khởi động lại sau thời gian không có truy cập |

### 14.2 Trạng thái đơn hàng

| Trạng thái | Nghĩa |
| --- | --- |
| `AWAITING_PAYMENT` | Đơn VNPay đang chờ thanh toán |
| `PENDING` | Đơn COD chờ cửa hàng xác nhận |
| `CONFIRMED` | Đã xác nhận (COD do quản trị viên xác nhận, VNPay khi tiền đã về) |
| `SHIPPING` | Đang giao |
| `DONE` | Hoàn tất |
| `CANCELLED` | Đã hủy |

### 14.3 ERD

ERD cốt lõi gồm người dùng, catalog, giỏ hàng, đơn hàng, thanh toán và khóa idempotency.

![ERD cốt lõi - người dùng, catalog, giỏ, đơn hàng, thanh toán](diagrams/img/erd-core.png)

ERD khuyến mãi gồm chương trình, voucher, ưu đãi theo giá trị đơn, giảm theo sản phẩm, lượt dùng voucher, và các liên kết snapshot trên đơn hàng.

![ERD khuyến mãi và voucher](diagrams/img/erd-promotion.png)
