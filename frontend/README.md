# TalentDesk Frontend

TalentDesk is a recruiter workspace built with React 19, JavaScript and JSDoc, Vite, Tailwind CSS v4, React Router, TanStack Query, and a small fetch-based API client. Forms use React Hook Form and Zod for validation.

## Run locally

Start the backend first. From this directory:

```powershell
Copy-Item .env.example .env
npm ci --legacy-peer-deps
npm run dev
```

Vite serves the UI on port 5173 and proxies `/api` to the backend. Set `VITE_DEV_PROXY_TARGET` if the backend listens elsewhere. The API client uses relative `/api` paths; production Nginx forwards those requests to `API_UPSTREAM`.

## Run in Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open [http://localhost:8080](http://localhost:8080). The frontend stack is separate from `backend/docker-compose.yml`. By default it connects to a backend published on the host at `http://localhost:8000`.

To use the backend Compose network instead, start the backend first, set `API_UPSTREAM=http://api:8000` in `.env`, then run:

```sh
docker compose -f docker-compose.yml -f docker-compose.backend-network.yml up --build
```

The default network name is `backend_default`; set `BACKEND_DOCKER_NETWORK` if the backend Compose project uses another name.

## Environment

| Variable                 | Used by          | Purpose                                                      |
| ------------------------ | ---------------- | ------------------------------------------------------------ |
| `VITE_DEV_PROXY_TARGET`  | Vite dev server  | Backend origin for `/api` proxying.                          |
| `VITE_MAX_UPLOAD_MB`     | Browser build    | Client-side upload limit.                                    |
| `VITE_SHOW_DEMO_HINT`    | Browser build    | Shows local demo account hints when `true`.                  |
| `API_UPSTREAM`           | Nginx container  | Backend origin for production API and SSE proxying.          |
| `BACKEND_DOCKER_NETWORK` | Compose override | External Docker network name; defaults to `backend_default`. |

Build-time `VITE_*` values are public browser configuration and must never contain credentials or secrets.

## Authentication and security

The OAuth2 access token is kept in memory and tab-scoped `sessionStorage`, then checked with `/api/auth/me` on reload. The fetch client adds the bearer token and clears the session on a 401. Session storage is readable by JavaScript, so an XSS could expose the token. An HttpOnly, Secure, SameSite cookie reduces JavaScript access but requires backend cookie and CSRF support; this backend issues bearer tokens.

Role checks hide recruiter controls in the UI. The backend remains responsible for enforcing permissions. Browser routes redirect unauthenticated users to login and return them to their prior path after sign-in.

## API client and architecture

`src/api/client.js` is the only module that calls `fetch`. It handles JSON and form bodies, bearer authentication, 401 cleanup, and normalized API errors. `src/api/endpoints.js` exposes one documented function per endpoint; `src/api/types.js` provides JSDoc typedefs. `src/api/sse.js` owns chat event parsing.

Feature folders own pages and hooks. TanStack Query manages server state, and Zod validates forms. A central query-key factory supports consistent cache invalidation after mutations.

```mermaid
flowchart LR
  Browser --> Router[React Router]
  Router --> Features[Feature pages and hooks]
  Features --> Query[TanStack Query]
  Query --> Client[Fetch API client]
  Client --> Proxy[Vite or Nginx /api proxy]
  Proxy --> API[FastAPI backend]
```

## Checks

```sh
npm run lint
npm test
npm run build
```

## Assumptions

- The backend is a separate service and keeps its own Compose project. The frontend defaults to the backend's published host port.
- Demo credentials are `recruiter@talentdesk.dev / Recruiter123!` and `viewer@talentdesk.dev / Viewer123!`; showing them in the login page is opt-in.
- Server data stays in TanStack Query; authentication stays in memory and tab-scoped session storage.
- Contract differences discovered during implementation are recorded in `docs/integration-notes.md`.
- With more time, add browser-level accessibility and responsive checks and split production bundles by route.
