.PHONY: install run test lint demo docker

install:
	pip install -e ".[dev]"

run:
	uvicorn aegis.main:app --reload --port 8000

test:
	pytest -q

lint:
	ruff check src tests

demo:
	python scripts/demo.py

docker:
	docker compose up --build
