# Query validation

All file paths and commands below are relative to the project root unless marked historical.

Run: 2026-12-22T21:35:23.976238+00:00

Parsed all 26 numbered SELECT queries.
Missing DB environment variables: host, port, user, password, database
Manifest unavailable; semantic assertions not run.

Times include execution and fetching; exclude connection and CSV writing. Duplicate counts are repeated full rows, warnings rather than proof of an error. Each query uses a separate read-only transaction; run after loading finishes for stable comparisons.

| Query | Execution | Seconds | Rows | Duplicate rows |
|---|---|---|---|---|
| 1 | NOT RUN | — | — | — |
| 2 | NOT RUN | — | — | — |
| 3 | NOT RUN | — | — | — |
| 4 | NOT RUN | — | — | — |
| 5 | NOT RUN | — | — | — |
| 6 | NOT RUN | — | — | — |
| 7 | NOT RUN | — | — | — |
| 8 | NOT RUN | — | — | — |
| 9 | NOT RUN | — | — | — |
| 10 | NOT RUN | — | — | — |
| 11 | NOT RUN | — | — | — |
| 12 | NOT RUN | — | — | — |
| 13 | NOT RUN | — | — | — |
| 14 | NOT RUN | — | — | — |
| 15 | NOT RUN | — | — | — |
| 16 | NOT RUN | — | — | — |
| 17 | NOT RUN | — | — | — |
| 18 | NOT RUN | — | — | — |
| 19 | NOT RUN | — | — | — |
| 20 | NOT RUN | — | — | — |
| 21 | NOT RUN | — | — | — |
| 22 | NOT RUN | — | — | — |
| 23 | NOT RUN | — | — | — |
| 24 | NOT RUN | — | — | — |
| 25 | NOT RUN | — | — | — |
| 26 | NOT RUN | — | — | — |

Semantic correctness is not established by execution success. Manifest assertions detect missing expected records, qualifying negative controls, wrong cardinalities and supplied aggregate expectations. They do not establish completeness outside the manifest. See documentation/Query_Logic_Review.md for the independent English-question review and manifest usage.

## Partial technical review, 2026-12-22

Read the Phase II assignment PDF and all original English questions from the Phase I DOCX. Corrected Q2 to qualify multiple distinct causes per case/plaintiff, Q8 to count weapons across the case incidents, and Q13 to require different witnesses. The scenario manifest now reflects the Q2 correction. All 26 query numbers passed the parser; Python compilation passed for the four application modules and scripts. These checks do not validate SQL execution or semantic results.

The local MySQL connection attempt failed (missing /tmp/mysql.sock); no .env is supplied. Populated query execution, negative controls, dataset integrity verification, fresh initialization, analytics verification, and Streamlit interaction testing remain unverified in this review. Existing result exports predate these corrections and must not be treated as current. Other findings in Query_Logic_Review.md remain open, including missing schema associations that cannot safely be inferred.

Demonstration candidates from the manifest, pending live verification: case 1 (disputed evidence and mixed verdicts), case 2 (multiple civil causes and shared evidence), case 3 (poisoning), with cases 4 and 5 as negative controls. No new analytical result is certified.
