---
paths:
  - "**/*.py"
  - "**/pyproject.toml"
  - "**/*.{ts,tsx,js,jsx}"
  - "**/*.{css,html}"
  - "**/package.json"
  - "**/migrations/*.sql"
---

# Web apps

A project `CLAUDE.md` or `AGENTS.md` overrides this file.

## Scope

These rules apply when you build a web app with an API and a UI, or a function app that serves endpoints or data flows.

- For a Shiny or shinyreact app with an R server, use `~/.claude/rules/r.md`, not these rules.
- For the app database, these rules override the data stack in `~/.claude/rules/data.md`.
- For analytical or file-based work, also inside the app, read `~/.claude/rules/data.md` and use that data stack.

## Stack

Use the stack that the project already has.
For new work, use TypeScript for the web app and Python for data work.

- Web app backend in TypeScript:
  - Run the `.ts` files directly with a current Node LTS release, without a build step.
  - Use `node:http` for a small API.
  - Validate request bodies at the route before they get to a service.
- Data work in Python as Azure Functions:
  - Use the Python v2 programming model with `func.FunctionApp()` and decorators.
  - An HTTP trigger is a route: it parses the request, calls a service, and returns a response.
  - Use FastAPI only when the project already uses it.
- Frontend: use React, with Node for the frontend tooling.

The two can share one PostgreSQL database.
For example, a function app endpoint starts a data flow that writes to PostgreSQL, and the web app reads the result.

- Only one project owns the schema and its migrations.
  Do not add migrations in the other project.
- If the owner is not clear, ask me.

## Visual style

Use the style that the project already has.
For a new UI, let me choose the style before you build it.

- Show the options as a preview page, not as a list of hex or RGB values.
  - Copy `~/.claude/skills/viz/scripts/style-preview.py`, change `STYLES` (and `PALETTES` if the UI has charts), and run it.
  - The page goes to `.superpowers/style/preview.html`. Open it with `open`.
  - Show each option on the same sample card.
- Offer these styles, in this order:
  - Minimal black and white (recommended): white, black, and a grey scale, with one dark main action.
  - Zen: off-white paper, soft black ink, a serif, and no color.
  - Natbrutalist: thick bark-brown borders, a hard pine shadow, sandstone paper, and river ice for the main action.
- Use color only when it has a clear job, for example the brand or to separate elements.
  Take it from the chart palette that I chose, so the UI and the charts match.
- Do not use neon or saturated colors.

## Database

- Use PostgreSQL by default.
  - In TypeScript, use the `postgres` package.
  - In Python, use `psycopg` (version 3) with its connection pool.
- Use SQLite for local development before the dev PostgreSQL resources are ready, or for a small app with no shared data.
  - Use the built-in `node:sqlite` or `sqlite3` module.
  - When SQLite is a dev bridge, write the migrations for PostgreSQL. Keep the SQLite version apart, and delete it after the move.
  - Before you deploy, test the repositories against PostgreSQL.
- Keep migrations as numbered `.sql` files in `migrations/`.
  Apply them in order, and record each applied file in a table.
  Use Alembic only when the project already uses it.
- Write queries as plain SQL by default. Do not add an ORM.
  - Always pass values as parameters. Never put values into the SQL text.
  - Each repository function returns a typed result.
- Use SQLAlchemy only when the project already uses it.
  Then use typed `select()` queries.

## Layer separation

Keep each layer distinct.
Dependencies point down: a layer can use other modules in its own layer and the layers below it.
Routes are the exception: they pass repositories to services but do not call repository methods.
Never import from a layer above.

| Layer | Owns | Keep out |
|-------|------|----------|
| Frontend | UI, client state, HTTP calls to the API | Business rules and database access |
| Routes | HTTP: parse, validate, call a service, return a response | Database queries and business rules |
| Services | Business rules as plain functions | Web framework and HTTP details |
| Repositories | All database queries | Business rules |
| Migrations | Table definitions and migration history | Business rules |

- Migrations can hold column defaults and database constraints.
  Put workflow and cross-entity rules in services.
- API schemas are the shared contract.
  - Routes and services can import them.
  - Keep them separate from database row types.
  - Map between the two in the service layer.
- A service gets its repository as an argument.
- Build the database pool and repositories only in one dependency module.
  - Make one pool for each process and reuse it in all requests and function calls.
  - Routes get repositories from that module and give them to services.
  - In FastAPI, use the providers in `api/deps.py` with `Depends`.
  - Tests, migrations, and scripts can build their own.
- Test each layer alone.
  - Test services with a fake repository.
  - Test repositories against a real test database of the same engine.
- Suggested layout:
  - Web app: `backend/src/{routes,services,repositories,schemas}/`, `backend/migrations/`, and `frontend/`.
  - Function app: `function_app.py` for the triggers, and `app/{services,repositories,schemas}/` for the rest.
