# XOÀI Backend

The Spring Boot REST API for XOÀI. It handles catalog search, accounts, carts, checkout, inventory, promotions, orders, and payments. The backend uses Java 21, Spring Boot 3.5.13, Spring Security, Spring Data JPA, PostgreSQL, and Flyway. [Project overview](../README.md)

## Run locally

Use JDK 21 and Docker with Compose. From the repository root, copy `.env.example` to `.env` and set `DB_PASSWORD` and `JWT_SECRET_KEY`. Generate a Base64-encoded key with `openssl rand -base64 32`. [Environment template](../.env.example)

```bash
docker compose up -d postgre
(cd backend && sh ./mvnw spring-boot:run)
```

The API listens on port `8080`. Compose exposes PostgreSQL on port `5433`. Flyway applies migrations at startup, and Hibernate validates the resulting schema.

| Variable | Local behavior |
| --- | --- |
| `DB_URL` | Defaults to `jdbc:postgresql://localhost:5433/ecommerce` |
| `DB_USERNAME` | Defaults to `postgres` |
| `DB_PASSWORD` | Use the same password for Compose and Spring Boot |
| `JWT_SECRET_KEY` | Required for signing JWTs |
| `CORS_ALLOWED_ORIGINS` | Comma-separated storefront origins. The default includes `http://localhost:5173`. |
| `VNPAY_ENABLED` | Defaults to `false`. COD is available without gateway credentials. |

The default startup seeds a sample catalog. The optional `dev` profile also seeds an administrator. To use your own admin account, follow the [local admin setup](../README.md#local-admin-access).

## API

[Swagger UI](http://localhost:8080/swagger-ui.html) · [OpenAPI JSON](http://localhost:8080/v3/api-docs)

Routes use the `/api/v1` prefix. Protected routes accept `Authorization: Bearer <access-token>`. Refresh tokens rotate on use and are sent in an `HttpOnly` cookie.

| Area | Routes under `/api/v1` | Behavior |
| --- | --- | --- |
| Catalog | `GET /products`, `GET /categories` | Public reads, including product search and category filtering |
| Authentication | `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh` | Account registration and session renewal |
| Shopping | `/carts`, `/orders`, `GET /payments/order/{orderId}` | Authenticated customer operations |
| Checkout | `POST /checkout/preview`, `POST /checkout`, `GET /checkout/result` | Quote, submit, and recover a committed checkout |
| Administration | `/admin/dashboard`, `/admin/orders`, `/admin/users`, `/admin/promotions` | Requires `ADMIN`. Catalog writes also require `ADMIN`. |

Run a quick public endpoint check once the API is up.

```bash
curl -fsS http://localhost:8080/api/v1/categories
```

## Checkout and payments

- Checkout recalculates the quote and compares it with `expectedTotal`. A changed total returns `409 PRICE_CHANGED` and requires reconfirmation.
- Submit checkout with an `Idempotency-Key`. PostgreSQL commits the key with the order and associated changes. After a lost response, the order owner can use the same key with the result endpoint. [Checkout and promotion rules](../docs/CHECKOUT-AND-PROMOTIONS.md)
- Inventory updates use optimistic locking on product variants. VNPay callbacks lock the order and payment rows before recording a result or fulfilling an order.
- COD deducts stock during checkout. VNPay Sandbox deducts it after a signature-verified server callback. Uncertain payment results require manual review. [VNPay setup and operations](../docs/VNPAY-SANDBOX.md)

## Source layout

The backend is organized by feature. Each feature groups its controllers, services, repositories, and DTOs as needed under `com.ecommerce`.

| Path | Contents |
| --- | --- |
| `src/main/java/com/ecommerce/` | Feature packages for auth, catalog, cart, checkout, promotions, orders, payments, and administration |
| `src/main/java/com/ecommerce/common/` | Shared exception handling, idempotency, caching, and rate limiting |
| `src/main/resources/db/migration/` | Versioned Flyway migrations |
| `src/test/java/com/ecommerce/` | Unit, integration, migration, and concurrency tests |

## Test and build

Run these commands from `backend/`. The full suite needs Docker for PostgreSQL Testcontainers. The focused pricing unit test runs without Docker.

```bash
sh ./mvnw -Dtest=PricingCalculatorTest test
sh ./mvnw test
sh ./mvnw -DskipTests package
```

CI runs the backend tests and packages the executable JAR. [Backend workflow](../.github/workflows/backendci.yml)

## Deployment

Northflank builds the [Dockerfile](../Dockerfile) from the repository root and exposes HTTP port `8080`. The API runs with the `prod` profile. Configure the Supabase JDBC connection, JWT secret and allowed frontend origins in Northflank runtime variables. Flyway requires `pg_trgm` and `unaccent`. Swagger UI and OpenAPI JSON remain public for demo use. [Deployment overview](../README.md#deployment)
