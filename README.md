# Pulse

Notification orchestration service. See [high-level design](docs/hld.md) for V1 scope and delivery semantics.

Open [the project dashboard](docs/README.md) for the current handoff, decisions and issue map. In Obsidian, open the `docs` folder as a vault.

## Local development

Requires Docker with Compose v2. This stack is for local development only (Django's development server and private, unauthenticated Redis on a Compose network).

1. Copy the sample configuration:

   ```sh
   cp .env.example .env
   ```

2. Edit `.env`. Use a generated local `DJANGO_SECRET_KEY` and a local `POSTGRES_PASSWORD`. For example, generate random values with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Never commit `.env` or real credentials.

3. Start all services; migrations run before the API starts:

   ```sh
   docker compose up --build -d --wait
   curl --fail http://127.0.0.1:8000/health/
   ```

   The readiness endpoint returns HTTP 200 when PostgreSQL and Redis respond; an unavailable dependency changes it to HTTP 503. It does not expose raw error messages. Expected healthy response:

   ```json
   {"status":"ok","checks":{"postgres":"ok","redis":"ok"}}
   ```

4. Run the checks:

   ```sh
   docker compose exec -T web python manage.py check
   docker compose exec -T web python manage.py migrate --check
   docker compose exec -T web python manage.py test pulse
   ```

5. Stop the stack:

   ```sh
   docker compose down
   ```

   PostgreSQL data survives normal restarts. If you intentionally want a fresh **development** database, `docker compose down -v` deletes the local data volume.

GitHub Actions runs the same Compose setup on PRs to `main`, checks Django configuration and migrations, runs unit tests, and checks the actual readiness endpoint over HTTP.

No notification models, API keys, Celery workers or delivery provider are included in this initial bootstrap. The API is loopback-only; only its health endpoint is implemented.

## Python dependencies

Docker installs the Python 3.12 app from `uv.lock`. For local Python work, install uv (CI uses 0.14.0) and run `uv sync --locked`. Use `uv add <package>` for runtime dependencies and `uv add --group review <package>` for reviewer tools. Commit `pyproject.toml` and `uv.lock` together. Run `uv lock --check` before pushing.

See the [review guide](docs/PR%20Review.md) for reviewer tests. Running with only the review group replaces the app packages in the local virtual environment. Run `uv sync --locked` to restore them.
