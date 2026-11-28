# XOÀI — E-Commerce Platform

[Live demo](https://ecommerce-web-z14y.onrender.com/) · [Run locally](#local-development)

The first API request may take longer after inactivity due to a Render cold start.

| Storefront | Checkout | Admin orders |
| --- | --- | --- |
| [![Storefront catalog with category filters and sale prices](docs/screenshots/storefront.webp)](docs/screenshots/storefront.webp) | [![Checkout with an applied voucher and order totals](docs/screenshots/checkout.webp)](docs/screenshots/checkout.webp) | [![Admin order list with COD and VNPay Sandbox payment statuses](docs/screenshots/admin.webp)](docs/screenshots/admin.webp) |

Screenshots captured locally with sample data.

## Overview

XOÀI is a full-stack sneaker store with a React storefront and admin console backed by a Spring Boot API and PostgreSQL. Its backend focuses on reliable checkout, consistent inventory updates, and payment review.

## Key Features

- **Storefront** — Browse and filter the catalog, select sizes, manage a cart, preview checkout totals, and view order history.
- **Payments** — Pay by cash on delivery (COD) or an optional VNPay Sandbox session. Customers can reopen an unexpired VNPay session from order history.
- **Administration** — Manage products, size-level inventory, categories, promotions, and order status. View customer accounts, dashboard metrics, and payment review flags.

## Engineering Highlights

- **Transactional checkout and database-backed idempotency** — A unique checkout key is committed in PostgreSQL with the order, payment, and applicable stock, cart, and voucher changes. The order owner can recover a committed result after a lost response.
- **Server-authoritative pricing** — The server recalculates shipping and discounts, requests reconfirmation when the total changes, and stores a pricing snapshot. The winning voucher is reserved against its quota at checkout and released once on cancellation. [Checkout and promotions](docs/CHECKOUT-AND-PROMOTIONS.md)
- **Concurrency control** — Optimistic locking protects variant stock updates. VNPay callbacks, expiry processing, and order transitions use row locks where they compete for the same state.
- **Authentication and authorization** — Spring Security uses JWT access tokens and enforces role-based access. Passwords are hashed with BCrypt. Refresh tokens are rotated, stored as hashes, and delivered in an `HttpOnly` cookie. Bucket4j applies per-instance rate limits to selected endpoint groups.
- **VNPay callback integrity** — Signed IPNs are checked against the stored payment and processed idempotently. The browser return is read-only. Uncertain or exceptional results enter manual review. [VNPay Sandbox guide](docs/VNPAY-SANDBOX.md)
- **PostgreSQL product search** — Product-name search ranks exact, prefix, and substring matches with case and accent normalization. Flyway manages the schema, including the trigram index.

## System Architecture

The React client calls a versioned Spring Boot REST API. The API is a package-by-feature monolith with modules for catalog, cart, checkout, promotions, orders, payments, and authentication. Controllers delegate business rules to services, and Spring Data JPA persists state in PostgreSQL.

COD and VNPay use separate payment strategies. The optional AI service reads the public catalog API through a separate FastAPI process.

## Tech Stack

| Area | Technologies |
| --- | --- |
| Backend | Java 21, Spring Boot 3.5.13, Spring Security, Spring Data JPA |
| Database | PostgreSQL 17.9 (local and integration tests), Flyway |
| API and infrastructure | springdoc-openapi 2.8.9, JJWT 0.12.7, Bucket4j, Caffeine, Docker, GitHub Actions |
| Frontend | React 19.2.8, React Router 7.18.2, Vite 8.2.1, Axios 1.19.0 |
| Testing | JUnit 5, Mockito, MockMvc, Testcontainers, Node.js test runner and Chromium |
| AI service (WIP) | Python 3.12+, FastAPI 0.165.0, Groq |

## Project Structure

```text
backend/             Spring Boot API, tests, and Flyway migrations
frontend/            React storefront, admin console, and browser tests
ai-service/          Optional FastAPI sneaker assistant (WIP)
docs/                Checkout, promotions, and VNPay documentation
.github/workflows/   Backend and frontend CI
Dockerfile           Multi-stage backend image
docker-compose.yml   Local PostgreSQL service
```

[Backend development guide](backend/README.md)

## API Documentation

- [Swagger UI](http://localhost:8080/swagger-ui.html)
- [OpenAPI JSON](http://localhost:8080/v3/api-docs)

Swagger UI and OpenAPI JSON are public in the `prod` profile for demo use.

REST endpoints use the `/api/v1` prefix. Protected endpoints accept a JWT access token via `Authorization: Bearer <token>`. Checkout submission and result lookup also use the `Idempotency-Key` header.

## Local Development

Use JDK 21, Docker with Compose, and Node.js 20.19+. The backend commands use the bundled Maven Wrapper. The core store runs with COD and requires no gateway or AI credentials.

1. From the repository root, copy the local environment template. Set `DB_PASSWORD` and `JWT_SECRET_KEY` in `.env`. Use a Base64-encoded key of at least 32 random bytes. Generate one privately with `openssl rand -base64 32`.

   ```bash
   cp .env.example .env
   ```

2. Start PostgreSQL and the backend from the repository root. Compose exposes PostgreSQL on port `5433`, and the backend imports the root `.env` and applies Flyway migrations on startup.

   ```bash
   docker compose up -d
   cd backend
   sh ./mvnw spring-boot:run
   ```

3. In a second terminal, start the frontend from the repository root.

   ```bash
   cd frontend
   npm ci
   npm run dev
   ```

Open the storefront and register an account to try COD. The frontend defaults to `http://localhost:8080/api/v1`. Set `VITE_API_BASE_URL` in the frontend environment to override it. Set `CORS_ALLOWED_ORIGINS` on the backend when using a different storefront origin. [Local storefront](http://localhost:5173)

### Local admin access

The default startup seeds the catalog. The admin seeder runs only with the `dev` profile. To use your own local admin account, register in the storefront, open PostgreSQL with `docker compose exec postgre psql -U postgres -d ecommerce`, and promote the registered email in the local database.

```sql
UPDATE users SET role = 'ADMIN' WHERE email = 'your-email@example.com';
```

Sign in again with that account to load the new role. [Local admin sign-in](http://localhost:5173/admin/login)

## Testing

The default Maven suite runs **435 backend tests**.

```bash
# From the repository root, with Docker running
(cd backend && sh ./mvnw test)

# From the repository root, after installing frontend dependencies
(cd frontend && node --test tests/payment.test.mjs)
```

Backend unit and integration tests cover token rotation, pricing, checkout, stock races, Flyway migrations, and locally signed VNPay callbacks. Integration tests use disposable PostgreSQL containers. Chromium tests are opt-in. [Browser test commands](docs/CHECKOUT-AND-PROMOTIONS.md#browser-tests)

GitHub Actions runs backend tests and packages the JAR on pushes and pull requests. Frontend CI installs dependencies and builds on pushes that change `frontend/`.

## Deployment

The multi-stage Dockerfile runs the backend as a non-root user with the `prod` Spring profile. Admin accounts require separate provisioning in this profile. Configure the services in the Render dashboard. [Backend Dockerfile](Dockerfile)

- **Render backend** — Use a Docker web service built from the repository root. Set `DB_URL` (a PostgreSQL JDBC URL), `DB_USERNAME`, `DB_PASSWORD`, `JWT_SECRET_KEY`, and `CORS_ALLOWED_ORIGINS` in the service environment. The database must permit Flyway to use `pg_trgm` and `unaccent`. [Render Docker documentation](https://render.com/docs/docker)
- **Render frontend** — Use a static site rooted at `frontend/` with `NODE_VERSION=24`, build command `npm ci && npm run build`, and publish directory `dist`. Set `VITE_API_BASE_URL` to the HTTPS backend URL ending in `/api/v1` and add a `/*` → `/index.html` rewrite for client-side routes. [Render static site documentation](https://render.com/docs/static-sites)

VNPay is disabled by default. Sandbox use requires HTTPS callbacks reachable from VNPay and manual handling for flagged payments or refunds. [Sandbox setup and operations](docs/VNPAY-SANDBOX.md)

## Project Status

**AI Sneaker Assistant (Work in Progress).** The optional FastAPI service uses Groq (`openai/gpt-oss-20b`) and read-only product data from Spring Boot. The storefront widget is disabled by default while conversation handling, context retention, and recommendations are being refined. [AI service documentation](ai-service/README.md)
