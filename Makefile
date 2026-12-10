up:
	docker compose up --build
down:
	docker compose down
test:
	docker compose exec api pytest -q
migrate:
	docker compose exec api alembic upgrade head
