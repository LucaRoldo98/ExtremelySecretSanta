# Secret Santa Bot

The bot keeps its active sessions and previous circle hashes in `assignments.json`, so restarting the process does not lose the current draw. The circle hash is based on the canonical rotation of participant IDs: `1,2,3,4` and `3,4,1,2` are treated as the same circle.

## Running

```sh
export TELEGRAM_BOT_TOKEN="..."
python3 secretSantaBot.py
```

Optional settings:

- `ASSIGNMENTS_FILENAME` changes the JSON path.
- `SHOW_CIRCLE=true` adds `showCircle` with the actual participant order to the JSON for debugging. It is off by default.

Commands:

- `/join` registers yourself in the group’s upcoming draw.
- `/start_secret_santa` (administrator only) locks participants and creates the first circle.
- `/new_secret_santa` (administrator only) creates a new circle without repeating a previous circle.
- `/block_circle 337113480 1104982891 ...` (administrator only) records a historical circle that must never be reused. IDs are safest; usernames and comma-separated display names such as `Riccardo Carbone` are also accepted. Run it after everyone has joined and before starting the draw.
- `/block_pair user_id user_id` (administrator only) prevents two participants from gifting to each other in either direction. IDs, usernames, and display names are accepted.
- `/participants` (administrator only) lists registered Telegram IDs and usernames for seeding historical circles.
- `/get_secret_santa` can be used in a group; the assignment is sent privately and the group only receives a generic confirmation. It also works in private chat. In private chat, optionally provide a group title or ID; without one, the first active session is used.
- `/show_circle on|off` (administrator only) changes debug output immediately while the bot is running.
- `/help` lists the available commands. The same commands are also registered in Telegram's command menu.

The bot cannot enumerate all regular Telegram group members, so registration through `/join` is intentional. The Telegram token should never be committed; rotate the old token if it was real, since it appeared in the previous source file.

User records, including Telegram IDs, usernames, names, and custom command messages, are stored in the JSON file. User-specific assignment text is configured in `user_messages.py`; for example, `stoezz` receives `Niente putti quest anno` after `/get_secret_santa`. Historical circles can be seeded with either IDs or usernames, but IDs are preferred.

Incoming message logging is enabled by default. Set `LOG_INCOMING_MESSAGES=false` to disable it; `LOG_LEVEL=DEBUG` or `LOG_LEVEL=WARNING` controls general log verbosity.

## Web application

The React frontend lives in `frontend/` and the FastAPI backend is `web_app.py`. Run them locally in two terminals:

```sh
# Terminal 1: from the project root
python3 -m pip install -r requirements-dev.txt
alembic upgrade head
uvicorn web_app:app --reload
```

```sh
# Terminal 2: from the project root
cd frontend
npm install
npm run dev
```

The frontend should then be available at `http://localhost:5173` and the API at `http://localhost:8000`. For this local setup, no web-specific environment variables are required: the defaults already point to those addresses. Restart the Vite server after changing frontend environment variables.

The backend uses SQLAlchemy repositories and SQLite. `JsonSessionStore` remains available for the Telegram bot, while the web app uses `SqlAlchemySessionRepository` and `SqlAlchemyWebAccessRepository`. The SQLite session state is normalized into relational tables for users, participants, circles, history, confirmations, blocked pairs, and custom messages. Alembic owns schema creation and upgrades; run the migration before starting the web app.

If you already started an earlier version of the web app and the SQLite tables already exist, mark that existing schema as the initial migration once, then apply the normalization migration:

```sh
alembic stamp 0001_initial
alembic upgrade head
```

For a new database, use `alembic upgrade head` instead. The normalization migration intentionally replaces the old JSON `sessions.payload` table, so back up the SQLite file before upgrading it.

The frontend is written in TypeScript, with typed API models and separate pages, components, and SCSS styling.

Backend layout:

```text
backend/
  domain/       business entities and rules
  application/  use cases, ports, and command definitions
  models/       SQLAlchemy ORM models and HTTP schemas
  repositories/ JSON/SQLite persistence implementations
  adapters/
    telegram/   Telegram bot and message sender
    web/        FastAPI application
```

### Environment variables

These are the supported variables. They are optional for the default local setup.

| Variable | Used by | Default | Purpose |
| --- | --- | --- | --- |
| `TELEGRAM_BOT_TOKEN` | Telegram bot | none | Telegram bot token; required only by `secretSantaBot.py` |
| `ASSIGNMENTS_FILENAME` | Telegram bot | `assignments.json` | JSON persistence file for Telegram sessions |
| `SHOW_CIRCLE` | Telegram bot | `false` | Stores the participant order for debugging |
| `LOG_INCOMING_MESSAGES` | Telegram bot | `true` | Logs received messages and commands |
| `LOG_LEVEL` | Telegram bot | `INFO` | Log verbosity |
| `SQLITE_FILENAME` | Web backend | `data/secretsanta.sqlite3` | SQLite database path |
| `CORS_ORIGINS` | Web backend | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated frontend origins allowed by the API |
| `VITE_API_URL` | Web frontend | `http://localhost:8000` | API base URL used by the browser |

For example, when the frontend and backend are both local, run:

```sh
alembic upgrade head
uvicorn web_app:app --reload
```

If the frontend is hosted elsewhere, configure both sides. The frontend needs the API URL at build/dev-server startup, and the backend needs the exact frontend origin:

```sh
export VITE_API_URL="https://api.example.com"
export CORS_ORIGINS="https://www.example.com"
```

`VITE_API_URL` is read by Vite and is not a backend setting. `CORS_ORIGINS` accepts comma-separated values; spaces around commas are ignored. A `.env` file is not loaded by the Python backend automatically, so use `export` (or explicitly source your own environment file). Never commit secrets such as `TELEGRAM_BOT_TOKEN`.

For deployment, connect the GitHub repository to a host such as Render. Deploy the backend as a Python web service with:

```text
Build command: pip install -r requirements.txt
Start command: uvicorn web_app:app --host 0.0.0.0 --port $PORT
```

Deploy `frontend/` as a static site with `npm install && npm run build` and publish `dist`. Set the frontend's `VITE_API_URL` to the backend URL and the backend's `CORS_ORIGINS` to the frontend URL. Attach persistent storage and set `SQLITE_FILENAME=/var/data/secretsanta.sqlite3`; otherwise SQLite data will disappear during redeploys.
