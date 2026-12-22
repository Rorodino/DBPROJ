# Judicial Proceedings and Forensic Evidence Management

A university database project for exploring fictional judicial cases, participants, forensic evidence, proceedings, and outcomes. The Streamlit application includes case exploration, the original 26 queries, 11 analytical queries, evidence graphs, trial posture, and case timelines.

**Authors:** Brandon Chang and Rohit Satish.

## Requirements and installation

Use Python 3.11+ and a MySQL server and command-line client. The supplied schema was tested on MySQL 5.7.24; compatibility with other server versions has not been verified. Run all commands from the project root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

Edit `.env` with your MySQL host, port, username, password, and database name (`judicial_proceedings` by default). The application and query validator load this file automatically; environment variables take precedence. Keep real credentials out of version control. A SELECT-only account is sufficient for the app and query validator. Database creation/import and population verification require a separate account with the necessary write privileges.

## Initialize and populate the database

Configure a MySQL CLI login path using your existing database administration account; replace `YOUR_MYSQL_USER`. Its password is requested interactively. CLI login paths are separate from the application's `.env` settings.

```sh
mysql_config_editor set --login-path=judicial_project --host=localhost --user=YOUR_MYSQL_USER --password
mysql --login-path=judicial_project -e "CREATE DATABASE judicial_proceedings CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql --login-path=judicial_project judicial_proceedings < sql/Judicial_Proceedings_DDL.sql
mysql --login-path=judicial_project judicial_proceedings < sql/Judicial_Proceedings_Data.sql
```

Use a new, empty database. Stop if an import fails; do not load the INSERT file twice. If choosing another database name, use it consistently in these commands, `.env`, and the population verifier. The supplied dataset is ready to import; regeneration is unnecessary.

## Run and validate

```sh
python -m streamlit run app.py
python scripts/validate_queries.py
python scripts/verify_population.py --login-path=judicial_project --database=judicial_proceedings
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`). The population verifier checks counts, foreign keys, chronology, and constraints; its negative insert/update tests run in rolled-back transactions.

For a query parsing check without MySQL, keep its outputs separate from database execution results:

```sh
python scripts/validate_queries.py --parse-only --output-dir results/validation/parse_only --report results/validation/parse_only.md
```

The validator exports successful query results to `results/query_outputs/` and its latest report to `results/validation/query_validation_latest.md`. The original report remains in `documentation/Query_Validation.md`. An optional `--manifest data/demonstration_cases.csv` supports semantic assertions; that CSV is **not supplied**. The existing `data/scenario_manifest.json` describes demonstrations but is not the validator's assertion format. See `documentation/Query_Logic_Review.md` for the CSV contract and known query limitations.

## Project layout

```text
app.py, database.py, analytics.py, visualizations.py  Application modules
requirements.txt, .env.example, .gitignore          Setup and local configuration
sql/                                               DDL, data, 26 queries, analytics SQL
scripts/                                           Acquisition, generation, validation, population checks
data/source_data/                                  Saved source responses and distributions
data/                                              Generation summary and scenario manifest
results/                                           Background statistical comparisons
results/query_outputs/                             Query validation outputs
results/validation/                                Historical and organization verification artifacts
documentation/                                     Methodologies, SQL review, visualization notes
  601.415.pr2.pdf                                   Assignment instructions
  phase_I/                                         Original DOCX, diagram PDF, submission metadata
```

The post-organization execution exports all 26 query results in `results/query_outputs/organization_run/`. Representative historical query samples are in `results/validation/query_smoke_samples.tsv`; query counts, population/rebuild checks, and reproducibility hashes are alongside it. `results/background_comparison.csv` compares background simulation distributions with source aggregates. Browser downloads from the app go to your browser's download directory. No screenshots were supplied.

## Data and optional regeneration

The supplied dataset contains 400 fictional cases and 8,646 rows across 36 tables. Five curated demonstration cases supplement a background simulation informed by saved Baltimore Police 2024 aggregate records and historical Bureau of Justice Statistics defendant/trial statistics. These populations are distinct; synthetic outcomes are not empirical findings about Baltimore. Maryland court CSV access failed, and its failed response is retained as provenance.

To regenerate offline from the saved distributions and fixed seed:

```sh
python scripts/generate_data.py
```

This overwrites `sql/Judicial_Proceedings_Data.sql`, `data/scenario_manifest.json`, `data/generation_summary.json`, and `results/background_comparison.csv`. Import regenerated SQL only into a fresh database.

Optional source refresh (network access; changes the submitted snapshot), or distribution derivation from the saved sources:

```sh
python scripts/acquire_sources.py
# Alternatively, derive weights without downloading:
python scripts/acquire_sources.py --derive-only
```

See `documentation/Data_Methodology.md` and `documentation/Analytics_Methodology.md` for provenance, assumptions, and analytical limitations. Historical verification reports describe their original runs; current organization checks are recorded in `results/validation/organization_verification.md`.
