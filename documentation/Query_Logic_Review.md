# Independent query review

All file paths and commands below are relative to the project root unless marked historical.

Compared all 26 SELECT statements with the English questions in documentation/phase_I/Databases Project Part 1.docx, the current DDL, documentation/SQL_Changes.md, and Phase II submission requirements. These are static findings, not populated-database test results. No shared SQL files were changed.

| Q | Finding and recommended correction |
|---|---|
| 1 | Case-level incident/charge/victim joins can associate unrelated offenses and victims. Add explicit incident associations; normalize homicide classification rather than relying on text fragments. |
| 2 | Definite bug: ClaimID is unique, so HAVING COUNT(*) > 1 is impossible. Qualify by CaseID and PlaintiffID with multiple claims (or distinct causes of action), then return those plaintiffs’ claims. |
| 3 | VerdictDate is not necessarily final disposition; multiple incidents and verdicts weight averages incorrectly. Define the observation unit, map charges to incidents, select final outcomes, and use final disposition dates. Report non-null denominators for each interval. |
| 4 | Matches the cross-proceeding role interpretation; also includes people with different roles within just one case. Require multiple cases if intended. |
| 5 | Counts medical findings, not distinct injuries: repeat examinations can qualify. Model injury identity and count injuries; retain findings as support. |
| 6 | RelatedCases describes relationships between cases, not parties. Return party relationships from an appropriate relationship model; avoid multiplying claims by every related case. |
| 7 | Events × evidence × people creates combinations without asserting actual relationships. Return separate detail sets or explicitly label this grain. Homicide text filtering also needs normalized categories. |
| 8 | Multiple weapons are counted per incident, whereas the question asks per case. Count distinct weapons across case incidents. Examination/usage combinations may repeat weapon details. |
| 9 | Poisoning identification relies on free text; examiner conclusions are from laboratory exams, not necessarily the medical examiner’s final conclusion. Link final medical conclusions explicitly. |
| 10 | No physical-evidence filter; digital items also qualify. Define physical categories and filter if required. |
| 11 | Threshold is hard-coded to 24; integer hours miss gaps just over 24 hours. Compare seconds against a configurable threshold. Equal timestamps need a deterministic custody order; blank strings and absent custody histories need explicit policies. Initial collection should not automatically imply an unexplained transfer. |
| 12 | Returns experts, not cases, and includes testimony courts unrelated to examined investigations. Return case identifiers and define the intended testimony scope. DISTINCT counts protect against testimony join multiplication. |
| 13 | Does not require distinct witnesses; same-person contradictory statements qualify. Require different PersonID values and validate that the event belongs to the case investigation. |
| 14 | Unequal conclusion strings do not establish substantive disagreement. Record an explicit expert-conflict relationship or reviewed classification. |
| 15 | Broadly aligned; recording description is only a proxy for documented events. Structured event links would improve fidelity. |
| 16 | EvidenceUsage does not necessarily mean submitted evidence; multiple admissibility decisions repeat communications. Define submission status and select final decisions if intended. |
| 17 | Filters only selected motion text, potentially missing challenges represented by IntegrityConcern or ChallengeReason. Use explicit challenge classification and link the relevant ruling. |
| 18 | Broadly aligned; one row per challenged evidence item is intentional. RulingScope supports whole/partial outcomes. |
| 19 | All case hearings join every motion; unrelated hearings appear. Link hearings to motions, restrict to temporary/preliminary relief, and represent requested relief and judicial findings explicitly. |
| 20 | Broadly aligned if FinalDisposition records the original judgment and decision strings use consistent values. |
| 21 | Historical verdicts can create apparent mixed outcomes; select final verdict per charge. Sentence is defendant/case level and repeats across charges; label it accordingly. |
| 22 | Compares individual damage rows, not final case award totals. Aggregate requested/awarded amounts at the intended level, preserve categories separately, and define missing/zero requested amounts. |
| 23 | Same case does not imply same incident. No charge-to-incident link exists; pending status differences also qualify as differing dispositions. Require final outcomes on the same incident. Null evidence associations currently act as wildcards, and unrelated usage descriptions survive a failed evidence join. |
| 24 | Omits case identifiers and investigative agencies. Joint lab/examiner/reason counts are not independent lab and examiner totals. Define exclusion-event grain and provide separate summaries plus case detail; DISTINCT avoids counting repeat exams within a group. |
| 25 | No eyewitness filter, no requirement that evidence/testimony was presented, and no consistency classification. Join relevant eyewitness events and record reviewed consistent/contradictory conclusions. |
| 26 | Requires one evidence item in multiple cases, narrower than evidence from one investigation across proceedings. Appeals are attached without proving evidence use on appeal. Model proceeding-specific use, including appeals, and qualify at investigation level. |

# Running validation

Install `mysql-connector-python` and `pandas`. Set DB_HOST, DB_PORT, DB_USER, DB_PASSWORD (may be empty), and DB_NAME, then run `python3 scripts/validate_queries.py`. Use a SELECT-only account. MySQL 5.7 read-only transactions are used; no schema or data changes occur. Exit codes: 0 completed without failed assertions/execution errors, 1 error or failed assertion, 2 database configuration unavailable. Duplicate warnings alone do not fail a run. `--parse-only` checks query numbering without connecting.

Results go to results/query_outputs/query_01.csv through query_26.csv for successful executions, including headers for empty results. Failed/unrun queries have no result CSV. validation_summary.json records status, time, row counts, duplicate counts, errors, and assertions. `results/validation/query_validation_latest.md` is regenerated on each run; `documentation/Query_Validation.md` preserves the original run. Existing runner-owned CSVs are removed to prevent stale results appearing current. Load the database fully before validation; separate query transactions do not share a snapshot.

The generator’s manifest format was unavailable during implementation. Supported data/demonstration_cases.csv contract:

- Required columns: query_number, match_json, expected_count.
- match_json is a JSON object using exact output column names and values; JSON null matches SQL NULL. CSV-escape embedded quotes.
- expected_count is an exact nonnegative count, or `present`. Use 0 for a negative control. Use `{}` to assert total result count, including unexpected rows.
- Optional value_column, expected_value, tolerance assert a numeric aggregate on exactly one matching row (default absolute tolerance 0.000001).
- Multiple assertions per query are allowed. Nonmatching rows are not errors unless an exact overall count or suitable negative control is supplied. Queries without case identifiers need evidence/person/group-column selectors.
- Unsupported manifest columns or malformed assertions are reported as errors, never silently counted as passed. Adapt the manifest to this documented contract if the generator uses another layout.

Full-row duplicates are warnings because several projections omit detail IDs and legitimate child rows can look identical. Aggregate assertions require independently calculated expectations; the runner does not claim universal semantic correctness or infer expected outcomes from the query being tested. Phase II calls for actual output and documented limitations; unavailable database results must remain explicitly unrun.

## Correction status, 2026-12-22

Q2 now qualifies by case/plaintiff and distinct cause type. Q8 now qualifies weapons across all incidents of a case. Q13 now requires different witnesses; event-to-investigation validation remains open. These edits passed numbering/parser checks only; database execution is pending. The remaining static findings above are not resolved by these changes. See Query_Validation.md for actual verification status.
