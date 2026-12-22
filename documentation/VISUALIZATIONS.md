# Visualization integration

All file paths and commands below are relative to the project root unless marked historical.

`visualizations.py` exports `render_evidence_board(case_id)`, `render_trial_posture(case_id)`, and `render_case_timeline(case_id)`. Call each within a Streamlit tab or container after selecting an integer CaseID. Widgets have distinct view/case keys; render each view once per page.

Dependencies: pandas, Streamlit, NetworkX, PyVis, Plotly. Install missing packages with `python -m pip install streamlit networkx pyvis plotly pandas`. All dependencies are listed in `requirements.txt`. Graph JavaScript is embedded locally by PyVis.

The module imports `query` from `database`; it expects MySQL-style `%s` bound parameters and a DataFrame preserving schema column names. It does not write to the database. SQL identifiers come exclusively from the schema metadata. Records are loaded afresh on each render (subject to database.query's own caching).

Graphs include stored foreign-key links and junction records. Inspect any record using the selector; its details and adjustable relationship neighborhood appear above the graph. Category filters, hover details, zoom, and pan are available. People and case participants remain separate because their keys and relationships differ. Evidence subtypes remain distinct records. Related cases appear only through recorded associations; their independent proceedings are not recursively fetched.

Trial posture retains all recorded parties, charges, claims, damages, and outcomes, including multiple defendants. Roles and free-text statuses are displayed verbatim. Missing outcomes are explicitly unknown/pending rather than asserted completed. There is no modeled counsel-to-client association. Timeline points have no inferred duration; missing dates are listed separately. Coincident points can overlap; the accompanying chronological table retains every event.

Validation: Python syntax compilation passed. This environment initially lacked Streamlit and PyVis; a populated database was not yet available at implementation time. Live rendering and populated-data verification remain integration checks once the dataset and database configuration are ready.
