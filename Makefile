up:
	docker compose up --build

down:
	docker compose down

test:
	cd backend && pytest tests

lint:
	cd backend && ruff check .

compile:
	cd backend && python -m compileall app