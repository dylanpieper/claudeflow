---
paths:
  - "**/*.py"
  - "**/pyproject.toml"
---

# Python

A project `CLAUDE.md` or `AGENTS.md` overrides this file.

## Tools

- Use `uv` for Python versions, environments, dependencies, and scripts (`uv add`, `uv run`).
- Do not use `pip`, `poetry`, or `conda`.
- Use `datar` and a fast backend (`datar-arrow`) as the default data wrangling tool.
  - Do not use `numpy`, `pandas`, or `polars` unless already used.
  - `duckdb` and `pyarrow` are fine alternatives, for example for large data or SQL-based work.
- Use `plotnine` as your default visualization tool.

## Paths

- Use `pathlib.Path` for paths and file work. Do not use `os.path`, `os.chdir()`, or string paths.
- Use `shutil` for recursive copy, move, and delete.
- In scripts and apps, anchor paths to the code, not the working directory: `Path(__file__).resolve().parent`.
- In a package, read files shipped inside it with `importlib.resources.files()`, not `__file__`.
- Put user config, cache, and data files in the directories from `platformdirs`. Add it with `uv add platformdirs`.

For a web app, also read `~/.claude/rules/web.md`.
