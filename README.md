# Docket

Judicial Proceedings and Forensic Evidence Management by Brandon Chang and Rohit Satish.

Run these commands from `DBPROJ/frontend` with Node.js 24 or later.

```sh
npm ci
npm start
```

Open [Docket](http://127.0.0.1:4173). After installation, `npm start` builds the React interface and starts the local Node server. Use Ctrl+C to stop it. The server loads the project's SQL schema and insert file into memory via SQLite when database settings are absent. Restart after editing source files or SQL.

## Run the SQL in MySQL

From the project root, import the schema and data once into a new, empty database. Replace USER with your MySQL username.

```sh
mysql -u USER -p -e "CREATE DATABASE judicial_proceedings CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
mysql -u USER -p judicial_proceedings < sql/Judicial_Proceedings_DDL.sql
mysql -u USER -p judicial_proceedings < sql/Judicial_Proceedings_Data.sql
```

Run queries from `sql/Judicial_Proceedings_All_26_Queries.sql` and `sql/Judicial_Proceedings_Analytics.sql` against that database.

## Connect to MySQL

Shell variables take precedence, followed by `frontend/.env` and then `DBPROJ/.env`. For a local connection, put the following in `frontend/.env` and substitute the credentials for a read-only account on the populated database.

```dotenv
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=your_reader
DB_PASSWORD=your_password
DB_NAME=judicial_proceedings
```

Use `DB_SOCKET` for a Unix socket connection. Restart the server and check the data source at the bottom of the sidebar. MySQL mode reads the 36 tables in a read-only transaction on page load. Refresh to load changes. Each report executes the SQL in the project’s query files with the selected parameters.

## Explore

- [Case 1](http://127.0.0.1:4173/#/cases/1) includes a homicide investigation with disputed testimony, evidence and an appeal. Select a person or exhibit to follow its links. The evidence board starts at one link and supports up to four. Times are UTC.
- [Query library](http://127.0.0.1:4173/#/queries) ranks the 26 prepared questions by keyword. Try “conflicting witnesses” or “custody gaps”. Open a row to review all its fields. CSV downloads include all filtered rows across pages.
- [Analytics](http://127.0.0.1:4173/#/analytics) uses the 11 analytical queries. The charts describe fictional cases. Each analysis explains its units and limitations.

## Regenerate the dataset

From the project root, run `python3 database_generation/scripts/generate_data.py` to rebuild `sql/Judicial_Proceedings_Data.sql` and the summaries in `database_generation/outputs/`. This uses the saved weights in `database_generation/source_data/` and the Python standard library.

To recompute the weights from the saved sources, install `requests` and run `python3 database_generation/scripts/acquire_sources.py --derive-only` before generating the data. See the [data methodology](database_generation/Data_Methodology.md) for sources and assumptions.
