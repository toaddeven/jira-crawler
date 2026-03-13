# Makefile for testing

.PHONY: help test unit-test e2e-test coverage clean install

help:
	@echo "Available commands:"
	@echo "  make install       - Install dependencies"
	@echo "  make test         - Run all tests"
	@echo "  make unit-test    - Run unit tests only"
	@echo "  make e2e-test     - Run E2E tests only"
	@echo "  make coverage     - Run with coverage"
	@echo "  make clean        - Clean up"

install:
	pip install -r requirements.txt
	pip install pytest pytest-cov pytest-xdist

unit-test:
	pytest tests/unit/ -v $(ARGS)

e2e-test:
	pytest tests/e2e/ -v $(ARGS)

test:
	pytest tests/ -v $(ARGS)

coverage:
	pytest tests/ --cov=jira_crawler --cov-report=html --cov-report=term

test-parallel:
	pytest tests/ -n auto

test-watch:
	pytest tests/ --watch

test-failed:
	pytest tests/ --lf

clean:
	rm -rf .pytest_cache
	rm -rf __pycache__
	find . -type d -name "__pycache__" -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf htmlcov/
	rm -rf .coverage

# 运行特定模块
test-jira:
	pytest tests/unit/test_jira_client.py -v

test-downloader:
	pytest tests/unit/test_downloader.py -v

test-storage:
	pytest tests/unit/test_storage.py -v

test-knowledge:
	pytest tests/unit/test_knowledge_output.py -v
