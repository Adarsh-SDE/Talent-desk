.PHONY: up down logs rebuild seed test-backend test-frontend contract smoke test-e2e clean

up:
	@test -f .env || cp .env.example .env
	docker compose up --build -d --wait

down:
	docker compose down --remove-orphans

logs:
	docker compose logs -f --tail=100

rebuild:
	docker compose build --no-cache

seed:
	docker compose exec api python -m app.seed

test-backend:
	docker compose run --rm test

test-frontend:
	cd frontend && npm ci && npm run lint && npm test && npm run build

contract:
	node scripts/check-contract.mjs http://localhost:8080/api/openapi.json

smoke:
	bash scripts/smoke.sh

test-e2e:
	cd frontend && npm run test:e2e

clean:
	docker compose down -v --remove-orphans
