# Checkout and Promotions

## Pricing and confirmation

1. `POST /api/v1/checkout/preview` calculates a quote for selected `cartItemIds`. If the list is empty or omitted, it quotes the whole cart. Preview checks stock and voucher eligibility without reserving stock, price, or quota.
2. The highest applicable product discount is rounded per unit in whole VND. The best automatic order discount competes with one voucher, and the voucher wins ties. A voucher that loses consumes no quota. Percentage discounts round half up to whole VND. A maximum discount is a ceiling, so a fractional maximum rounds down. Programs apply from their start time up to, but excluding, their end time.
3. The backend adds its flat shipping fee after discounts. Set `SHIPPING_FLAT_FEE` to override the default of 30,000 VND. Checkout calculates the fee from server configuration.
4. `POST /api/v1/checkout` requires an `Idempotency-Key` header and a numeric `expectedTotal`. The server recalculates the quote. A changed total produces HTTP `409 PRICE_CHANGED` with the updated breakdown and rolls back checkout. If the breakdown changes while the total stays the same, checkout stores the pricing actually applied.

## Transaction and recovery

- Checkout inserts a unique idempotency key and links it to the order in the same transaction as the order, payment, and applicable stock, cart, and voucher updates. A duplicate submission does not create another order. After a lost response, the order owner can use `GET /api/v1/checkout/result` with the same key. A `404` can also mean the original transaction is still in progress. A retry of the same attempt should keep the key. A daily cleanup removes keys older than 24 hours.
- COD deducts size-level stock and clears purchased cart lines at checkout. Completing a COD order marks the payment `PAID`. Pending VNPay orders leave stock and cart unchanged until a verified IPN reports success. [VNPay Sandbox](VNPAY-SANDBOX.md)
- JPA version fields detect conflicting updates. The concurrent checkout integration test exercises the last-unit race through MockMvc against PostgreSQL.

## Voucher lifecycle and snapshots

- A winning voucher is reserved after the order has an ID. Quota consumption and the usage record commit with the order. A quota race can return `409 VOUCHER_SOLD_OUT`, rolling back checkout. A database constraint allows one active usage per voucher and customer.
- Cancellation releases an applied voucher once. Completed orders retain their redemption. Orders and order items retain the applied voucher code, shipping, prices, and discounts for historical totals.
- The catalog caches base data. Current sale prices are calculated from active promotion rules when read.

## Browser tests

Install frontend dependencies and point `CHROME_PATH` at a local Chrome or Chromium executable. Run the suites sequentially because they reuse port `5179`.

```bash
# From the repository root
export CHROME_PATH=/path/to/chromium
(cd frontend && npm run test:promotion)
(cd frontend && node --test --test-concurrency=1 tests/auth-refresh.browser.test.mjs tests/vnpay.browser.test.mjs tests/vnpay-review.browser.test.mjs)

# Also requires Docker for disposable PostgreSQL
(cd backend && sh ./mvnw -Dtest=PromotionBrowserE2E test)
```

The frontend browser suites use fixtures. `PromotionBrowserE2E` runs against a Spring Boot HTTP server and PostgreSQL with locally signed VNPay callbacks. [Historical promotion acceptance results](PROMOTION-ACCEPTANCE.md)
