from dataclasses import dataclass

"""
    Thông tin ngữ cảnh của một request gửi tới LLM.
    mang theo request_id và user_id để LLM có thể log và phân tích, đồng thời mang locale để LLM trả về text phù hợp với ngôn ngữ của user.
    
    Góc nhìn AI (bảo mật): đây là kênh danh tính tách khỏi LLM. Nếu sau này có tool “xem đơn hàng
    của tôi”, tool phải lấy user_id từ RequestContext chứ không bao giờ lấy từ tham số LLM gửi.
"""

@dataclass(frozen=True)
class RequestContext:
    """Thông tin ngữ cảnh của một request gửi tới LLM.
        - request_id: mã định danh của request
        - user_id: mã định danh của user gửi request
        - locale: ngôn ngữ của request, dùng để LLM trả về text phù hợp. mặc định là "vi"
    """
    request_id: str
    user_id: int | None = None
    locale: str = "vi"