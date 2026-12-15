---
paths:
  - "**/*.{csv,tsv,parquet,xlsx,xls,ndjson,feather,arrow}"
  - "**/data/**/*.json"
  - "**/*.geojson"
  - "**/*.{duckdb,ddb,sqlite,db}"
  - "**/data-dict.{yaml,yml}"
  - "**/*.{R,r,Rmd,qmd,py,ipynb,sql}"
---

# Data

A project `CLAUDE.md` or `AGENTS.md` overrides this file.

## Data stack

- When a task needs a data stack, recommend a modern one. Show alternatives in order of best fit.
- Most work: use SQLite or PostgreSQL.
  - SQLite: local or small data, local development, and many small row reads and writes.
  - PostgreSQL: shared data, many users, and data that apps read and write on a server.
- Queries over data files, or large or heavy analytical work (power, memory, or storage): use DuckDB, with Arrow or Parquet as necessary.
  - DuckDB is best for large column scans and aggregations.
  - Data lakes, cataloging, or multiple clients: use DuckLake.
  - Other tools are fine when they fit:
    - R: `duckplyr`, `dplyr` with `dbplyr`, or `arrow`.
    - Python: `datar` with `datar-arrow`, `pyarrow`, or `duckdb`.

## Data dictionaries

- Read CSV or Excel files from a file list. Do not rely on exact filenames.
- Check the schema before you assign data to variables.
- When a project relies on data files, describe them in `data-dict.yaml`. It is the data contract.
- Run the `data-dict` skill commands first:
  - `data-dict skill-read` before you read a dictionary.
  - `data-dict skill-create` before you create or change one.
- Check the data against the dictionary:
  - Parquet: `data-dict validate-meta` and `data-dict validate-data`.
  - Other sources: `data-dict translate` gives the checks in R, Python, or SQL.
- Write code that continues to work when data files, connections, or schemas change.
- When the data and the dictionary do not agree, warn loudly.
- If `data-dict` is not available, tell me. Then check the schemas in code.

## Data flow docs

Document each pipeline, job, or script that moves or changes data.
A reader must be able to follow the data from start to end without reading the code.

- Record these four parts:
  - **Source**: the system and the table or file.
    Also how the data is read (query, API, or export) and how often it refreshes.
  - **Transformation**: the steps in order.
    Include the filters, joins, and business rules, and the rows that are dropped and why.
  - **Destination**: the system, the table or file, and the write mode (append, replace, or upsert).
  - **Owner**: the person or team that owns the source data and the destination, when known.
    If you do not know the owner, write `unknown` and ask me. Do not guess.
- Put the docs in three places:
  - The project docs: a page for each flow on the existing docs website, for example a Quarto site.
    If there is no docs website, use a `docs/` folder.
    Add a diagram from source to destination when the flow has more than one step.
  - A header comment or docstring at the top of each pipeline script.
  - `data-dict.yaml`, when the project has one.
    - Set `origin` to the script.
    - Set `source` to this flow's destination. In data-dict, `source` tells where to read the table.
    - Put the flow's sources, the transformation summary, and the owner in the table's `details`.
- Change the docs in the same commit as the code that changes the flow.
