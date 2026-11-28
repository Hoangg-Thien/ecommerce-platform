# VNPay Sandbox

VNPay is an optional Sandbox payment method for the store. Sandbox transactions use test funds. COD works with the default configuration.

## Enable Sandbox checkout

Set the following in the root `.env` for local use or in the backend service environment on Render. Use a public HTTPS backend or an HTTPS tunnel for local testing.

| Variable | Setting |
| --- | --- |
| `VNPAY_ENABLED` | Set to `true` to offer VNPay at checkout. The default is `false`. |
| `VNPAY_TMN_CODE` | Sandbox merchant code, eight alphanumeric characters. |
| `VNPAY_HASH_SECRET` | Sandbox signing secret, supplied privately to the backend. |
| `VNPAY_PAY_URL` | Keep the default Sandbox gateway URL. The enabled integration accepts only that URL. |
| `VNPAY_RETURN_URL` | Public HTTPS URL ending in `/api/v1/payments/vnpay/return`, with no query or fragment. |
| `VNPAY_FRONTEND_ORIGIN` | Storefront origin for the browser redirect. Use HTTPS on hosted environments or HTTP on `localhost` or `127.0.0.1`. |

Register the public HTTPS URL ending in `/api/v1/payments/vnpay/ipn` in the Sandbox merchant portal. Spring Boot does not consume `VNPAY_IPN_URL` from the environment templates. The merchant registration determines where VNPay sends callbacks.

## Payment lifecycle

- Checkout creates an `AWAITING_PAYMENT` order and a `PENDING` payment with one signed, 15-minute session. The minimum total is 5,000 VND. The retry endpoint reopens the stored URL for an order still awaiting payment with an unpaid, unexpired session. Stock is checked at checkout without holding a reservation while the customer pays.
- The browser Return validates the gateway data and redirects to the storefront result page. It does not update the order or payment. The storefront reads the result from `GET /api/v1/payments/order/{orderId}`.
- The IPN verifies the HMAC-SHA512 signature, merchant, transaction reference, payment method, Sandbox environment, and exact amount. Order and payment row locks protect processing, and a new result is acknowledged after the transaction commits. A duplicate does not repeat fulfilment.
- Only `ResponseCode=00` and `TransactionStatus=00` are classified as success. A successful callback normally confirms the order, deducts stock, and clears the purchased cart lines. Other code pairs are recorded for reconciliation.

## Manual reconciliation and refunds

- The expiry job runs every five minutes. It cancels expired, unpaid VNPay orders, releases any applied voucher, and flags the payment for reconciliation because the local timeout cannot establish the gateway result.
- A verified payment received after cancellation or when stock is unavailable remains `PAID` and is flagged `REQUIRED_MANUAL`. An admin cancellation of a paid VNPay order also leaves the payment `PAID` and flags it for manual handling.
- Admin order filters expose `RECONCILIATION_REQUIRED` and `REQUIRED_MANUAL`. Use the stored transaction reference and gateway evidence to look up the payment in the merchant portal and arrange any required fulfilment or refund outside XOÀI. Automated status queries, refund API calls, and in-app resolution are outside the current integration.
- Recovery from a failed IPN attempt depends on gateway retries. If the callback is missed during downtime or a cold start, review the order after expiry. The automated tests use locally signed callbacks. Live Sandbox delivery depends on the merchant and hosting setup.
