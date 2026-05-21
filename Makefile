.PHONY: dev test lint build-cli install sync

install sync:
	uv sync

dev:
	./scripts/dev.sh

build-cli:
	cargo build --release -p intent-cli

test:
	cargo test
	uv run pytest python/intent-runtime/tests -q

lint:
	cargo clippy -- -D warnings
	uv run ruff check python/
