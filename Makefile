.DEFAULT_GOAL := help

.PHONY: help install update run lint lint-fix format format-check test test-unit test-integration test-cov check clean

help: ## Exibe a lista de comandos disponíveis
	@awk 'BEGIN {FS = ":.*## "} /^[a-zA-Z0-9_-]+:.*## / {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Instala e sincroniza todas as dependências com uv
	uv sync

update: ## Atualiza o arquivo uv.lock e sincroniza o ambiente
	uv lock --upgrade
	uv sync

run: ## Inicia o REPL interativo do Shell-IA
	uv run shell-ia

lint: ## Executa análise estática de código com Ruff
	uv run ruff check .

lint-fix: ## Executa o Ruff aplicando correções automáticas seguras
	uv run ruff check --fix .

format: ## Formata o código-fonte e os testes com Ruff
	uv run ruff format .

format-check: ## Verifica se a formatação do código está conforme o padrão
	uv run ruff format --check .

test: ## Executa toda a suíte de testes automatizados com pytest
	uv run pytest -v

test-unit: ## Executa apenas os testes unitários
	uv run pytest -v tests/unit

test-integration: ## Executa apenas os testes de integração
	uv run pytest -v tests/integration

test-cov: ## Executa os testes com relatório de cobertura (mínimo 85%)
	uv run pytest -v --cov=shell_ia --cov-report=term-missing

check: lint format-check test-cov ## Executa lint, checagem de formatação e testes com cobertura

clean: ## Remove caches e artefatos temporários de build/testes
	rm -rf .pytest_cache .ruff_cache .coverage htmlcov build dist *.egg-info
	find . -type d -name "__pycache__" -not -path "./.venv/*" -exec rm -rf {} +
