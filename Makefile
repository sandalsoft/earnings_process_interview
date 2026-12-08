.PHONY: sync run benchmark test lint clean

sync:
	uv sync

run:
	uv run python -m src.pipeline

benchmark:
	uv run python -m src.benchmark

test:
	REDUCTO_API_KEY="" uv run pytest

lint:
	uv run ruff check schemas src tests

clean:
	rm -rf out/*.xlsx out/*.pdf out/validation_report.json out/benchmark_results.md
