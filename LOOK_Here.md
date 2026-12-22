# Start here: a walkthrough of the project

This guide is for someone opening the project for the first time. You do not need to have written the code to follow it. For the shorter installation reference, see [README.md](README.md).

## 1. What this project does

The project stores fictional court cases and lets you explore the people, incidents, evidence, hearings, and outcomes connected to them. It supports criminal cases and civil lawsuits.

There are three main parts:

| Part | What it does | Where it lives |
| --- | --- | --- |
| MySQL database | Stores the records and their relationships | Runs as a separate database server on your computer or another host |
| SQL files | Define the tables, load records, and ask questions | `sql/` |
| Streamlit application | Gives you a browser interface for exploring the database | `app.py`, with three supporting Python modules |

**The supplied judicial records are synthetic.** Real source aggregates helped inform generation, but the fictional case outcomes are not findings about actual Baltimore courts.

Opening a CSV shows a saved result. Opening the app runs queries against the configured MySQL database. Editing the data SQL file does not automatically change a database that has already been loaded.

## 2. Follow one request through the code

Suppose you open Case Explorer and search for a case:

```text
Browser: you enter filters and press Apply filters
    -> app.py: case_explorer() builds a SQL query and its parameters
    -> app.py: fetch() calls database.query()
    -> database.py: opens a MySQL connection and executes the query
    -> MySQL: returns matching records
    -> database.py: turns them into a pandas DataFrame (a table in Python)
    -> app.py: displays that table in your browser
```

Selecting a case and pressing **Open case details** stores its ID in Streamlit's session state. That is temporary information retained while you use the app. `case_details()` then uses that ID to load the selected case.

The app's tables come from database queries. They are not populated by reading the CSV files in `results/`.

## 3. The files to read, in order

| File | Why you would open it |
| --- | --- |
| [app.py](app.py) | Understand the screens, navigation, case filters, and detail tables |
| [database.py](database.py) | Understand how Python connects to MySQL and handles errors |
| [Judicial_Proceedings_DDL.sql](sql/Judicial_Proceedings_DDL.sql) | See every table, column, key, and relationship |
| [Judicial_Proceedings_All_26_Queries.sql](sql/Judicial_Proceedings_All_26_Queries.sql) | Read the SQL for the 26 original project questions |
| [visualizations.py](visualizations.py) | Understand the evidence board, trial posture, and timeline |
| [analytics.py](analytics.py) | Understand analytical filters, charts, and downloads |
| [Judicial_Proceedings_Analytics.sql](sql/Judicial_Proceedings_Analytics.sql) | Read the 11 analytical SQL queries |
| [generate_data.py](scripts/generate_data.py) | Understand how fictional records were constructed; reading does not require running it |

`Judicial_Proceedings_Data.sql` is the large file of generated records. Start with the schema and application before trying to read thousands of INSERT statements.

## 4. Database terms and relationships

A **table** stores one kind of record. A **row** is one record. A **column** is a field, such as a name or filing date. A **primary key** uniquely identifies a row. A **foreign key** points to a record in another table. A **join** combines related rows when answering a question. `NULL` means a value is missing or unknown; it does not automatically mean zero.

The most useful relationships are:

| Tables | Meaning |
| --- | --- |
| `Cases` → `Courts` | Each case belongs to a court |
| `CaseParticipants` → `Cases`, `People` | A person has a role in a particular case |
| `CaseIncidents` → `Cases`, `Incidents` | Connects judicial cases to underlying incidents |
| `CrimeScenes`, `IncidentEvents` → `Incidents` | Places and events associated with an incident |
| `Evidence` → `Incidents` | An item collected in connection with an incident |
| `Weapons`, `BiologicalEvidence`, `DigitalEvidence` → `Evidence` | Extra fields for particular evidence types |
| `ForensicExaminations` → `Evidence`, `People`, `Laboratories` | Who examined an item, where, and what they recorded |
| `EvidenceUsage` → `Evidence`, `Cases` | How an evidence item was used in a case |
| `Charges` → `Cases`, `CaseParticipants` | Criminal allegations against a case participant |
| `Verdicts` → `Charges` | Recorded verdicts for charges |
| `Sentences` → case and defendant | Sentences are stored at the defendant/case level |
| `CivilClaims` → case, plaintiff, defendant | Civil allegations between parties |
| `Damages` → `CivilClaims` | Requested and awarded amounts for a claim |
| `Motions`, `Hearings`, `Appeals` | Requests, proceedings, and review of original cases |

**A PersonID and a ParticipantID are different things.** PersonID identifies a human. ParticipantID identifies that human's assignment to a case and role. Fields named DefendantID in charges refer to a participant, not directly to a person.

**A case and an incident are also different things.** One incident can lead to more than one proceeding. `CaseIncidents` records those links.

A common SQL mistake is joining several lists belonging to the same case. If a case has two charges and three hearings, joining both lists through CaseID produces six combinations. Counting those combinations would overcount charges and hearings. Always identify what one output row is supposed to represent before interpreting a count or average.

## 5. How app.py is organized

Start at `main()` near the bottom. It sets the page layout and uses the sidebar selection to call the appropriate screen function.

| Function or constant | Responsibility |
| --- | --- |
| `QUESTIONS` | English text for the original 26 questions |
| `fetch()` | Calls the database and shows a readable error if it fails |
| `show_table()` | Runs SQL and displays a table or an empty-result message |
| `chart()` | Draws dashboard bar charts |
| `dashboard()` | Loads counts and summary charts |
| `case_explorer()` | Collects filters and lists matching cases |
| `open_case()` | Saves the selected case and changes navigation |
| `case_details()` | Builds the selected case's tabs |
| `render_case_tab()` | Loads the tables for each detail tab |
| `CASE_EVIDENCE` | Combines several explicit paths linking evidence to a case |
| `load_queries()` | Splits the original SQL file into 26 numbered queries |
| `query_explorer()` | Shows the English question, SQL, result, and CSV download |
| `integration()` | Loads the visualization or analytics module and calls its renderer |

Streamlit reruns the Python script when you interact with controls. `st.session_state` retains selected values and query results between reruns. The Case Explorer form collects filter changes until you submit them.

`%s` in a query is a placeholder. The accompanying parameters supply values such as the selected CaseID. Keep user-entered values in parameters rather than inserting them directly into SQL text.

## 6. What the supporting modules do

### database.py

`get_connection()` reads DB settings and opens a connection. `query(sql, params=None)` executes a statement, fetches its rows, and returns a DataFrame with column names. It closes its cursor and connection afterward. It does not commit changes. The app should use an account limited to reading data.

The module reads `.env` beside the code. Existing environment variables take precedence over values in that file. `DatabaseError` provides messages the UI can display without exposing credentials.

### visualizations.py

`SCHEMA` describes keys and foreign-key relationships used to build the graph. `_load(case_id)` retrieves records connected to a case. `_graph()` creates the interactive NetworkX/PyVis graph.

The three public functions are:

- `render_evidence_board(case_id)`: a graph of records and their stored relationships. Filter categories, focus on a record, and change relationship distance.
- `render_trial_posture(case_id)`: a graph and tables emphasizing parties, claims or charges, proceedings, and outcomes.
- `render_case_timeline(case_id)`: dated investigative, forensic, and judicial events, with filters and a date range slider.

Graph arrows represent foreign keys. They do not prove causation or guilt. The timeline lists missing or invalid dates separately instead of inventing dates.

### analytics.py

`_load_queries()` reads A01–A11 from the analytics SQL file. `_filtered_sql()` adds jurisdiction and filing-date conditions at the SQL file's filter markers. `_figure()` builds the appropriate chart. `render_analytics()` ties the controls, SQL execution, explanatory notes, table, and CSV download together.

The analyses cover processing duration, dispositions, exclusions, custody documentation, damages, complexity, witness conflicts, shared evidence, suppression motions, appeals, and expert conclusion text.

Read the notes beside each analysis. For example, different expert wording does not necessarily mean a scientific contradiction. See [Analytics_Methodology.md](documentation/Analytics_Methodology.md) for counting units and limitations.

## 7. Run the project for the first time

These commands use a macOS/Linux-style terminal. Run them from the project root: the folder containing `app.py` and `README.md`. If your folder path contains spaces, quote it when using `cd`.

You need Python 3.11+, a running MySQL server, the MySQL command-line tools, and database credentials. Installing Python packages does not install or start MySQL.

### Step 1: create a Python environment

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

The virtual environment keeps this project's Python packages together. Activate it again when opening a new terminal. Only copy `.env.example` if you have not already configured `.env`.

### Step 2: configure the app's connection

Open `.env` in your editor and fill in these settings using your actual database account:

```dotenv
DB_HOST=localhost
DB_PORT=3306
DB_USER=your_mysql_user
DB_PASSWORD=your_mysql_password
DB_NAME=judicial_proceedings
```

These are placeholders, not supplied credentials. Keep passwords out of submitted files and version control.

### Step 3: create and load the database

Start your MySQL server using the method appropriate to your installation. Then configure a command-line login using an account allowed to create and load a database. Replace `YOUR_MYSQL_USER` below:

```sh
mysql_config_editor set --login-path=judicial_project --host=localhost --user=YOUR_MYSQL_USER --password
mysql --login-path=judicial_project -e "CREATE DATABASE judicial_proceedings CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql --login-path=judicial_project judicial_proceedings < sql/Judicial_Proceedings_DDL.sql
mysql --login-path=judicial_project judicial_proceedings < sql/Judicial_Proceedings_Data.sql
```

Run each command separately and stop if it fails. The first creates the database, the second import creates tables, and the last loads records. Use a fresh database; do not import the records twice. If the database already exists, first determine whether it is already populated rather than deleting it.

The command-line login path and `.env` are separate configurations. Both must point to the intended server/database. A working command-line connection does not automatically configure the app.

The README reports testing on MySQL 5.7.24. Compatibility with other versions has not been established by the latest partial review.

### Step 4: start the interface

```sh
python -m streamlit run app.py
```

Open the local URL printed in the terminal, normally `http://localhost:8501`. Leave that terminal running while using the app. Press Ctrl+C there to stop it. Use a second terminal, with the virtual environment activated, to run checks while the app stays open.

## 8. Take a tour of the interface

1. **Dashboard:** inspect case totals, participants, evidence, and summary charts. Participants counts people; participations counts role assignments.
2. **Case Explorer:** choose criminal, civil, or all cases. Set filters, press **Apply filters**, select a result, and press **Open case details**.
3. **Case Details:** explore the tabs for participants, incidents, evidence, examinations, witnesses, proceedings, outcomes, and related cases. Criminal charges and civil claims are shown separately; some tables will correctly be empty.
4. **Visualizations tab:** select Evidence board, Trial posture, or Case timeline. These are inside Case Details rather than separate sidebar pages.
5. **Query Explorer:** choose an English question, expand **Inspect SQL**, press **Execute query**, and optionally export the result.
6. **Analytics:** select a category and analysis. Change jurisdiction or filing-date filters, then inspect both the chart and its supporting table.

The scenario manifest identifies CaseIDs 1–3 as useful demonstration candidates: disputed homicide evidence and mixed outcomes, a related civil action, and suspected poisoning. CaseIDs 4–5 are deliberately simpler negative controls. A negative control is a case expected not to qualify for specified queries. Consult [scenario_manifest.json](data/scenario_manifest.json) for the exact expectations. The UI labels cases by CaseNumber, while the manifest uses internal CaseID.

## 9. Understand the data and scripts

| Location | What it contains |
| --- | --- |
| `data/source_data/` | Saved source responses, aggregate distributions, and acquisition records |
| `data/generation_summary.json` | Summary of generated data |
| `data/scenario_manifest.json` | Curated demonstration cases and expected behavior |
| `sql/Judicial_Proceedings_Data.sql` | Ready-to-import fictional records |
| `results/background_comparison.csv` | Comparisons of generated background distributions with source aggregates |
| `results/query_outputs/` | Saved query results and validation summaries |
| `results/validation/` | Verification reports from different runs |

`acquire_sources.py` downloads source information or derives distributions from saved inputs. `generate_data.py` uses saved distributions and a fixed seed to generate the data SQL, manifest, summary, and comparison CSV. You do not need to run either script to launch the supplied project. Regeneration overwrites those artifacts.

See [Data_Methodology.md](documentation/Data_Methodology.md) for which inputs came from sources and which relationships were simulated.

## 10. Run checks and understand what they establish

For the original 26 queries:

```sh
python scripts/validate_queries.py
```

This requires a populated database and connection settings. It exports successful results and records execution errors, row counts, and duplicate-row warnings. Its default output files can replace previous runner-owned results.

For population checks:

```sh
python scripts/verify_population.py --login-path=judicial_project --database=judicial_proceedings
```

This uses the MySQL CLI login path. It checks counts, relationships, chronology, and constraints, including negative insert/update tests in rolled-back transactions. It therefore needs more than a SELECT-only account.

Without a database, check the numbered query file separately:

```sh
python scripts/validate_queries.py --parse-only --output-dir results/validation/parse_only --report results/validation/parse_only.md
```

Parsing proves that the expected numbered query blocks are present. It does not prove that MySQL can execute them or that their answers match the English questions.

The validator's optional semantic assertions use a CSV manifest contract documented in [Query_Logic_Review.md](documentation/Query_Logic_Review.md). The supplied JSON scenario manifest is not automatically consumed as that CSV. Do not claim its expectations passed just because queries executed successfully.

**Current review status:** the latest partial review corrected Q2, Q8, and Q13 and passed numbering/parser and Python compilation checks. Live database execution and full application verification were not completed in that review. Older artifacts describe older runs. Read [Query_Validation.md](documentation/Query_Validation.md) and [Query_Logic_Review.md](documentation/Query_Logic_Review.md) before presenting results as verified.

There is also an outdated Q2 warning in `app.py` claiming the original impossible grouping is unchanged. The SQL file has been corrected; that warning does not describe the current query. This guide documents the discrepancy rather than treating it as an actual query result.

## 11. Where to look when something goes wrong

| Symptom | First things to check |
| --- | --- |
| `python` or `mysql` is not found | The required software is installed and available in your terminal's PATH |
| Python says a module is missing | Activate `.venv` and install `requirements.txt` with that environment's Python |
| Database unavailable | MySQL is running; `.env` has the correct host, port, user, password, and database |
| CLI reports a missing MySQL socket | The local server is running and the CLI connection targets the correct server/socket; this alone does not prove the SQL is broken |
| Access denied | Credentials and account permissions for that server |
| Unknown database, missing table, or outdated schema | Database name matches configuration and both imports completed successfully |
| Duplicate-key error while loading | Data may already be loaded; stop instead of repeating the import |
| No matching records | Filters may exclude all rows, the dataset may be absent, or the query may legitimately have no match |
| A visualization cannot render | Terminal traceback, visualization dependencies, database availability, and schema |
| A result looks inflated | Query joins and the intended counting unit; one case can appear in many detail rows |
| CSV disagrees with the screen | Whether the CSV came from an older query/data version or different filters/database |

A connection failure and a successful query with zero rows are different conditions. The app attempts to display them separately.

## 12. Where to make a focused change

| Intended change | Primary location | Also check |
| --- | --- | --- |
| Fix an original question's SQL | `sql/Judicial_Proceedings_All_26_Queries.sql` | English question, query notes, validation results, exported CSVs |
| Fix an analytical calculation | `sql/Judicial_Proceedings_Analytics.sql` | Column names expected by `analytics.py` and methodology notes |
| Change a screen or case detail table | `app.py` | Database schema and selected-case filtering |
| Fix connection handling | `database.py` | App, analytics, and visualizations all use it |
| Fix graph or timeline behavior | `visualizations.py` | `SCHEMA`, record loading, and renderer called by `app.py` |
| Change table structure | DDL SQL | Data generator, queries, application, and visualization schema metadata |

Preserve `-- Question N` headings in the original query file and `-- A01 | ...` style headings in the analytics file. The Python loaders use those markers to find queries. Preserve analytics filter markers as well.

For the final submission requirements, read [the Phase II assignment](documentation/601.415.pr2.pdf). It asks for code, data, outputs, and a separate report documenting accomplishments, setup, sources, limitations, and attribution. This walkthrough explains the implementation; it does not replace that report or certify tests that have not been performed.
