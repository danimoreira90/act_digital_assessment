.PHONY: install lint type-check test test-unit test-integration test-eval ingest run venv pre-commit-install

venv:
	python3.11 -m venv .venv
	.venv/Scripts/pip install -e ".[dev]"
	@echo "Activate with: .venv\Scripts\activate (Windows) or source .venv/bin/activate (Unix)"

install:
	pip install -e ".[dev]"

lint:
	ruff check src/ tests/
	ruff format --check src/ tests/

format:
	ruff format src/ tests/

type-check:
	mypy src/

test:
	pytest tests/ -v --cov=src --cov-report=term-missing

test-unit:
	pytest tests/unit/ -v

test-contract:
	pytest tests/contract/ -v

test-integration:
	pytest tests/integration/ -v

test-properties:
	pytest tests/unit/test_properties.py -v

test-eval:
	python evals/runners/run_compliance_eval.py
	python evals/runners/run_adversarial_eval.py

ingest:
	python scripts/ingest.py --documents-dir data/documents

run:
	uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

pre-commit-install:
	pip install pre-commit
	pre-commit install
