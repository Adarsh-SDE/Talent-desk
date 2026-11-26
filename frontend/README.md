# TalentDesk Frontend

TalentDesk is a recruiter workspace built with React 19, TypeScript, Vite, Tailwind CSS v4, React Router data mode, TanStack Query, and an OpenAPI-generated client. The current implementation is Phase 1: sign-in, session restoration, protected routes, responsive app shell, generated backend types, and standalone frontend container. Jobs, candidate workflow, documents, and chat are staged for the next phases.

## Run locally

Start the backend first. From this directory:

```powershell
Copy-Item .env.example .env
npm ci
npm run gen:api
npm run dev
```

Vite serves the UI on port 5173 and proxies `/api` to the backend. Set `VITE_DEV_PROXY_TARGET` if the backend listens elsewhere. The API client always uses relative `/api/...` paths; production Nginx forwards those requests to `API_UPSTREAM`.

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

| Variable                 | Used by          | Purpose                                                  |
| ------------------------ | ---------------- | -------------------------------------------------------- |
| `VITE_DEV_PROXY_TARGET`  | Vite dev server  | Backend origin for `/api` proxying.                      |
| `VITE_MAX_UPLOAD_MB`     | Browser build    | Client-side upload limit used in the documents phase.    |
| `VITE_SHOW_DEMO_HINT`    | Browser build    | Shows local demo account hints on the login form.        |
| `API_UPSTREAM`           | Nginx container  | Backend origin for production API and SSE proxying.      |
| `BACKEND_DOCKER_NETWORK` | Compose override | External Docker network name, default `backend_default`. |

Build-time `VITE_*` values are public browser configuration and must never contain credentials or secrets. Demo accounts are shown only when `VITE_SHOW_DEMO_HINT=true`.

## Authentication and security

The OAuth2 access token is kept in memory and `sessionStorage`, then checked with `/api/auth/me` on reload. The shared OpenAPI middleware adds its bearer token and clears the session on a 401. `sessionStorage` survives reloads in the tab but is readable by JavaScript, so a successful XSS could expose the token. An HttpOnly, Secure, SameSite cookie would reduce JavaScript access, but requires backend cookie and CSRF support; the current backend issues bearer tokens.

Role-based UI checks only hide recruiter controls. The backend must continue enforcing every permission. Browser routes redirect unauthenticated users to login and return them to their prior path after a successful sign-in.

## API types and architecture

`src/api/schema.d.ts` is generated from the live backend OpenAPI endpoint. Regenerate it after backend contract changes:

```sh
npm run gen:api
```

Set `API_URL` to change the backend origin for generation. The feature folders own their pages and hooks; `src/api/client.ts` is the only API client, and `src/api/errors.ts` translates HTTP errors into a UI-safe shape.

```mermaid
flowchart LR
  Browser --> Router[React Router]
  Router --> Features[Feature pages and hooks]
  Features --> Query[TanStack Query]
  Query --> Client[OpenAPI fetch client]
  Client --> Proxy[Vite or Nginx /api proxy]
  Proxy --> API[FastAPI backend]
```

## Checks

```sh
npm run lint
npm run typecheck
npm test
npm run build
```

`npm ci` uses the project `.npmrc` peer-dependency setting because the selected TypeScript 6 compiler is newer than the current OpenAPI generator's declared TypeScript 5 peer range; the app and generator are pinned by `package-lock.json` and verified with typecheck/build.

## Assumptions

- The backend is a separate service and keeps its own Compose project. The frontend defaults to the backend's published host port.
- The login endpoint is the only feature endpoint available in the backend's current OpenAPI schema, so jobs and documents screens are placeholders in this phase.
- The backend seed credentials are `recruiter@example.com / Recruiter123!` and `viewer@example.com / Viewer123!`. The login demo hint is disabled in container builds unless explicitly enabled.
- Browser state is limited to authentication in this phase; server data and the remaining feature query keys arrive with their feature implementations.
