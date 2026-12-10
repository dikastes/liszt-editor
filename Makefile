server: manage.py
	uv run manage.py runserver
makemig: manage.py
	uv run manage.py makemigrations
migrate:
	uv run manage.py migrate
import: liszt_csv/ import_manifestations.sh
	./import_manifestations.sh liszt_csv
lint:
	uv run ruff check .
lint-fix:
	uv run ruff check --fix .
format:
	uv run ruff format .
format-check:
	uv run ruff format --check .
.PHONY: server makemig migrate lint lint-fix format format-check
