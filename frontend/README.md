# E-Commerce Frontend

The React storefront and admin console for [XOÀI](../README.md). The storefront handles product browsing, cart, checkout, order history, and JWT-based authentication against the Spring Boot API.

This README covers the frontend only. For backend architecture, API details, and deployment, see the [root README](../README.md).

## Tech Stack

| Category | Technology |
|---|---|
| Framework | React 19 |
| Build tool | Vite 8 |
| Routing | React Router 7 |
| HTTP client | Axios |
| Icons | lucide-react |
| Linting | ESLint 10 |

## Pages & Routing

Routes are declared in `src/App.jsx`:

| Path | Page | Notes |
|---|---|---|
| `/` | `ProductList` | Home / product catalog |
| `/product/:id` | `ProductDetail` | Single product view |
| `/cart` | `Cart` | Shopping cart |
| `/checkout` | `Checkout` | Shipping + payment method selection |
| `/payment-result` | `PaymentResult` | VNPay Sandbox result screen |
| `/orders` | `OrderList` | Logged-in user's order history |
| `/login`, `/register` | `Login`, `Register` | Auth pages |

`/admin` and `/admin/login` open the admin sign-in page. `ProtectedRoute` requires the `ADMIN` role for the dashboard, product, category, order, user, and promotion routes. Spring Security also authorizes the underlying API calls.

## State Management

No external state library — global state is handled with React Context:

- **`AuthContext`** — holds the logged-in user (`id`, `email`, `role`), restores the session on page reload by calling `/auth/refresh` (the refresh token lives in an HttpOnly cookie set by the backend) and re-populating the in-memory access token, and exposes `login`/`register`/`logout`.
- **`CartContext`** — fetches the cart via `cartApi` whenever `user` becomes non-null, clears it locally on logout.
- **`ToastContext`** — app-wide toast notifications.

## API Layer

`src/api/` wraps backend resources such as auth, catalog, checkout, orders, payments, and promotions through a shared `axiosClient`.

- Base URL: `VITE_API_BASE_URL` env var, falling back to `http://localhost:8080/api/v1`.
- `withCredentials: true` so the HttpOnly refresh-token cookie is sent automatically.
- The access token is kept in memory and attached to requests by an interceptor when available.
- A response interceptor catches `401`/`403`, calls `/auth/refresh` once, retries the original request with the new access token, and redirects to `/login` if the refresh itself fails. This mirrors the backend's refresh-token rotation model.

The client caches user metadata in `localStorage` and restores the logged-in view after a successful refresh on page load.

## Project Structure

```
frontend/
├── index.html
├── vite.config.js
├── package.json
└── src/
    ├── api/            # axiosClient + one module per backend resource
    ├── components/
    │   ├── layout/     # Header, MainLayout
    │   ├── auth/ cart/ checkout/ order/ product/ ui/
    │   ├── Navbar.jsx
    │   └── ProtectedRoute.jsx
    ├── context/        # AuthContext, CartContext, ToastContext
    ├── pages/          # one folder per route (see table above)
    ├── styles/         # design-tokens.css
    ├── App.jsx         # route declarations
    └── main.jsx        # app entry point
```

## Local Development

```bash
npm ci
npm run dev       # starts Vite dev server (default http://localhost:5173)
npm run build     # production build
npm run preview   # preview the production build locally
npm run lint      # ESLint
```

### Environment Variables

| Variable | Purpose | Default |
|---|---|---|
| `VITE_API_BASE_URL` | Base URL of the backend API | `http://localhost:8080/api/v1` |

For local overrides, use `frontend/.env`. On Vercel, set `VITE_API_BASE_URL` to the Northflank HTTPS origin followed by `/api/v1` and rebuild. Use `frontend/` as the project root so Vercel picks up the [React Router rewrites](vercel.json).

## XOÀI shopping assistant

The storefront widget is a work in progress and is disabled by default. Run the following from `frontend/` with the chat service listening on port 8100. [AI service documentation](../ai-service/README.md)

```sh
VITE_AI_CHAT_ENABLED=true npm run dev
```

The Vite development proxy forwards `/ai/chat` to `http://127.0.0.1:8100/ai/chat`. Set the process environment variable `AI_CHAT_PROXY_TARGET` to use another service origin. For a static deployment, build with `VITE_AI_CHAT_ENABLED=true npm run build` and configure the storefront reverse proxy to forward `POST /ai/chat` before its SPA fallback. The browser uses the same-origin endpoint. Session IDs and the most recent 20 completed exchanges are kept in tab session storage.

Run the widget browser regression from this directory with a local Chromium executable. The test starts its own Vite server on port 5179 and mocks the chat and catalog responses.

```bash
CHROME_PATH=/usr/bin/microsoft-edge node --test tests/chat.browser.test.mjs
```

When FastAPI requires `AI_SERVICE_TOKEN`, supply it to the Vite process environment for local development. Vite injects it on the upstream request. The storefront widget sends only the chat request and its anonymous session ID. Set `AI_CORS_ORIGINS` on FastAPI to include the actual storefront origin, including the Vite port.
