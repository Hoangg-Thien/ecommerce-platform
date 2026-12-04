import re
from collections.abc import Iterable

from app.clients.xoai_api import Product
from app.schemas.chat import ChatReply, ProductCard, ShopLink
from app.services.catalog_search import (
    KNOWN_BRANDS,
    SearchFilters,
    SearchResult,
    normalized,
    price_band,
    size_key,
    sport,
    stock_for,
)
from app.services.conversation import Conversation, Intent, Turn

UNVERIFIED_CLAIMS = re.compile(
    r"\b(?:con hang|het hang|dang giam gia|ma voucher|ma otp|otp|mat khau|so the|"
    r"da dat hang|da thanh toan|da huy don)\b"
)


SPORT_LABELS = {"bong da": "bóng đá", "bong chuyen": "bóng chuyền", "cau long": "cầu lông",
                "bong ro": "bóng rổ", "chay bo": "chạy bộ"}


def money(value: float) -> str:
    return f"{value:,.2f}".rstrip("0").rstrip(".").translate(str.maketrans(",.", ".,")) + " ₫"


def sport_label(category: str) -> str:
    return SPORT_LABELS.get(sport(category), category)


def described(filters: SearchFilters) -> str:
    """"mẫu bóng đá size 41": the shopper's own conditions, repeated back in replies."""
    parts = ["mẫu"]
    if filters.category:
        parts.append(sport_label(filters.category))
    if filters.size:
        parts.append(f"size {filters.size}")
    return " ".join(parts)


def budget_phrase(filters: SearchFilters) -> str:
    if filters.target_price is not None:
        low, high = price_band(filters.target_price)
        return f"trong tầm {money(filters.target_price)} (khoảng {money(low)} – {money(high)})"
    if filters.max_price is not None:
        return f"dưới {money(filters.max_price)}"
    return ""


def respond(reply: str, products: Iterable[Product] = (), links: Iterable[ShopLink] = ()) -> ChatReply:
    return ChatReply(
        reply=reply,
        products=[ProductCard(id=p.id, name=" ".join(p.name.split()), price=p.price) for p in products],
        links=list(links),
    )


def browse_reply(result: SearchResult, filters: SearchFilters, *, promotions: bool = False,
                 more: bool = False) -> ChatReply:
    if not result.products:
        if result.reason == "exhausted":
            if not result.complete:
                return respond("Mình chưa quét hết danh mục và chưa thấy thêm mẫu khác khớp điều kiện. "
                               "Bạn muốn thu hẹp theo môn hoặc tên mẫu không?")
            return respond("Mình đã gợi ý hết các mẫu phù hợp với điều kiện hiện tại trong catalog XOÀI. "
                           "Bạn muốn nới size, hãng hay ngân sách để mình tìm tiếp không?")
        if not result.complete:
            return respond("Mình chưa quét hết danh mục và chưa thấy mẫu khớp. Bạn muốn thu hẹp theo môn hoặc tên mẫu không?")
        nearest = result.nearest
        if result.reason == "price_range" and nearest is not None:
            return respond(f"Mình chưa thấy {described(filters)} còn hàng {budget_phrase(filters)}. "
                           f"Mẫu có giá gần mức bạn muốn nhất là {nearest.name} ({money(nearest.price)}). "
                           "Bạn muốn xem mẫu này hay nới tầm giá?", [nearest])
        if result.reason == "budget" and nearest is not None:
            return respond(f"Các {described(filters)} còn hàng đều vượt mức ngân sách {money(filters.max_price)}. "
                           f"Mẫu rẻ nhất hiện có là {nearest.name} ({money(nearest.price)}). "
                           "Bạn muốn nâng ngân sách hay đổi điều kiện khác?", [nearest])
        explanations = {
            "category": "Mình chưa xác định được danh mục này trong catalog XOÀI.",
            "no_match": "Mình chưa tìm thấy mẫu đáp ứng các điều kiện bạn đưa ra.",
            "brand_metadata": "Catalog chưa ghi rõ hãng của một số mẫu. Mình chưa xác minh được mẫu đúng hãng bạn chọn.",
            "size": f"Các mẫu phù hợp theo danh mục và hãng chưa có biến thể size {filters.size}.",
            "stock": (f"Những mẫu phù hợp có size {filters.size} đang hết hàng ở size này."
                      if filters.size else "Các mẫu phù hợp hiện đã hết hàng."),
            "budget": "Các mẫu còn hàng phù hợp đều vượt mức ngân sách bạn đưa ra.",
            "metadata": "Catalog chưa đủ dữ liệu về size, tồn kho hoặc giá để mình xác nhận mẫu phù hợp.",
            "sale": "Mình chưa thấy mẫu đang giảm giá theo các điều kiện này.",
        }
        return respond(f"{explanations[result.reason]} Bạn muốn đổi điều kiện nào để tìm tiếp?")
    best = result.products[0]
    budget = budget_phrase(filters)
    if budget:
        # The shopper's price condition is the headline; the cheapest item is not.
        if more:
            lead = f"Đây là thêm vài {described(filters)} khác {budget}."
        elif promotions:
            lead = f"Có các mẫu đang giảm giá {budget} theo catalog XOÀI."
        else:
            lead = f"{budget[0].upper()}{budget[1:]}, mình tìm được các {described(filters)} còn hàng sau."
            if filters.target_price is not None:
                lead += " Mẫu đầu tiên có giá sát mức bạn muốn nhất."
        if not filters.size and not promotions:
            lead += " Bạn thường mang size nào để mình kiểm tra kỹ hơn?"
        return respond(lead, result.products)
    if more:
        lead = "Đây là thêm vài mẫu khác phù hợp với điều kiện của bạn."
        if best.price is not None and result.complete:
            lead += f" Trong nhóm này, {best.name} có giá thấp nhất ({money(best.price)})."
        return respond(lead, result.products)
    if promotions:
        lead = "Có các mẫu đang giảm giá theo catalog XOÀI."
    elif filters.size:
        lead = f"Mình tìm được các lựa chọn còn size {filters.size} theo điều kiện của bạn."
    else:
        lead = "Mình tìm được các lựa chọn dưới đây."
    if best.price is not None and result.complete:
        lead += f" Trong các mẫu phù hợp đã kiểm tra, {best.name} có giá thấp nhất ({money(best.price)})."
    if not filters.size and not promotions:
        lead += " Bạn thường mang size nào để mình kiểm tra kỹ hơn?"
    return respond(lead, result.products)


def product_reply(product: Product, intent: Intent, size: str | None) -> ChatReply:
    name = " ".join(product.name.split())
    price = f"Giá hiện tại của {name} là {money(product.price)}." if product.price is not None else (
        f"Mình chưa xác minh được giá hiện tại của {name}."
    )
    in_stock = list(dict.fromkeys(v.size for v in product.variants or () if v.stock))
    alternatives = f" Mẫu này hiện còn size {', '.join(in_stock)}." if in_stock else ""
    if size:
        variants = [v for v in product.variants or () if size_key(v.size) == size_key(size)]
        if product.variants is None or (variants and stock_for(product, size) is None):
            availability = f"Mình chưa xác minh được tồn kho size {size} của {name}."
        elif not variants:
            availability = f"{name} không có size {size} trong catalog.{alternatives}"
        elif stock_for(product, size) == 0:
            availability = f"{name} có size {size} nhưng hiện đã hết ở size này.{alternatives}"
        else:
            availability = f"{name} còn size {size}."
    elif product.variants is None or stock_for(product) is None:
        availability = f"Mình chưa xác minh được size còn hàng của {name}."
    else:
        sizes = dict.fromkeys(v.size for v in product.variants if v.stock)
        availability = (
            f"{name} còn các size {', '.join(sizes)}." if sizes else f"{name} hiện hết hàng."
        )

    if intent in {"buy", "add_cart"}:
        intro = ("Mình chưa đặt hàng thay bạn được, nhưng bạn có thể tự đặt mẫu này từ trang sản phẩm. "
                 if intent == "buy" else
                 "Mình chưa thêm vào giỏ thay bạn được, nhưng bạn có thể thêm mẫu này từ trang sản phẩm. ")
        if size and (stock_for(product, size) or 0) > 0:
            next_step = f"Mở mẫu bên dưới, chọn size {size} rồi bấm thêm vào giỏ nhé."
        elif size:
            next_step = "Bạn có thể mở trang sản phẩm để xem size khác, hoặc mình kiểm tra một mẫu tương tự."
        else:
            next_step = "Mở mẫu bên dưới để kiểm tra và chọn size còn hàng."
        return respond(f"{intro}{availability} {next_step}", [product])
    if intent == "price":
        return respond(price, [product])
    if intent == "sizes":
        return respond(availability, [product])
    category = f" Mẫu thuộc danh mục {product.category_name}." if product.category_name else ""
    return respond(f"{price}{category} {availability}", [product])


def compare_reply(products: list[Product], plan: Turn, filters: SearchFilters) -> ChatReply:
    if not products:
        return respond("Mình chưa có mẫu còn hàng phù hợp trong danh sách vừa xem. Bạn muốn tìm thêm theo điều kiện nào?")
    priced = [p for p in products if p.price is not None]
    best = min(priced, key=lambda p: p.price, default=None)
    if plan.comparison == "cheapest" and best:
        qualifier = "Trong các mẫu vừa xem còn hàng có giá xác minh được"
        return respond(f"{qualifier}, {best.name} có giá thấp nhất ({money(best.price)}).", [best])
    lead = "Bạn có thể đối chiếu giá hiện tại của các mẫu vừa xem bên dưới."
    if plan.comparison == "fit":
        if filters.size and best:
            lead = (f"{best.name} là lựa chọn ưu tiên nếu bạn cần size {filters.size} "
                    "và muốn tiết kiệm nhất trong các mẫu có giá xác minh được.")
        else:
            lead += " Bạn thường mang size nào để mình đối chiếu mẫu còn hàng?"
    return respond(lead, products)


def advice_question(filters: SearchFilters) -> str:
    """Ask for the next missing preference instead of repeating what the shopper already said."""
    if not filters.category:
        return "Bạn muốn chọn giày để chơi môn nào hay để đi hằng ngày?"
    if not filters.size:
        return f"Với giày {sport_label(filters.category)}, bạn thường mang size nào để mình lọc mẫu còn hàng?"
    if not filters.max_price and not filters.target_price:
        return f"Bạn đang mang size {filters.size}. Ngân sách của bạn khoảng bao nhiêu để mình gợi ý sát hơn?"
    return "Mình đã có môn, size và ngân sách của bạn. Bạn muốn mình tìm mẫu phù hợp ngay không?"


def general_reply(plan: Turn, state: Conversation | None = None) -> ChatReply:
    orders = ShopLink(label="Đơn hàng của tôi", path="/orders")
    if plan.intent == "payment":
        return respond("Bạn mở giỏ hàng, kiểm tra mẫu và size rồi vào trang thanh toán để chọn COD hoặc VNPay.",
                       links=[ShopLink(label="Mở giỏ hàng", path="/cart")])
    if plan.intent in {"cancel", "exchange", "order_status"}:
        responses = {
            "cancel": "Bạn mở Đơn hàng của tôi để kiểm tra trạng thái đơn. Nếu cần hủy, hãy dùng kênh liên hệ trên xác nhận mua hàng nếu có.",
            "exchange": "Bạn mở Đơn hàng của tôi để xem đơn cần đổi size. Nếu đã nhận hàng, hãy kiểm tra thông tin liên hệ trên đơn hoặc xác nhận mua hàng để hỏi điều kiện đổi.",
            "order_status": "Bạn vào Đơn hàng của tôi và chọn đơn muốn kiểm tra để xem trạng thái cập nhật.",
        }
        return respond(responses[plan.intent], links=[orders])
    if plan.intent == "voucher":
        return respond("Bạn có thể kiểm tra mã mình đã nhận ở bước thanh toán. Mình có thể tìm các mẫu được giảm giá trực tiếp trong catalog.",
                       links=[ShopLink(label="Mở giỏ hàng", path="/cart")])
    if plan.intent == "support":
        return respond("Nếu câu hỏi liên quan đến một đơn, hãy mở đơn để xem thông tin và dùng kênh liên hệ ghi trên xác nhận mua hàng.",
                       links=[orders])
    if plan.intent == "policy":
        if plan.topic == "payment":
            return respond("XOÀI có COD và VNPay. Bạn có thể xem lựa chọn cho đơn của mình ở bước thanh toán.",
                           links=[ShopLink(label="Mở giỏ hàng", path="/cart")])
        return respond("Mình chưa có chính sách đã xác minh cho trường hợp này. Nếu đã đặt hàng, bạn có thể kiểm tra thông tin trên đơn hoặc xác nhận mua hàng.",
                       links=[orders])
    if plan.intent in {"chat", "advice"}:
        reply = plan.reply.strip()
        words = normalized(reply)
        # Product and transaction facts must come from the catalog or verified storefront routes.
        if (reply and not UNVERIFIED_CLAIMS.search(words)
                and not any(f" {brand} " in f" {words} " for brand in KNOWN_BRANDS)
                and not re.search(r"\d|[<>\[\]₫]|https?://|www\.", reply)):
            return respond(reply)
        if plan.intent == "chat":
            return respond("Chào bạn! Mình có thể giúp bạn chọn giày theo môn chơi hoặc kiểm tra một mẫu bạn đang xem.")
        return respond(advice_question(state.filters if state else SearchFilters()))
    return respond("Mình có thể tư vấn sneaker, kiểm tra mẫu, size và giá tại XOÀI. Bạn đang cần hỗ trợ phần nào?")
