# Data methodology and population

All file paths and commands below are relative to the project root unless marked historical.

## Scope and deliverables

The project contains **400 wholly fictional cases**: 263 criminal and 137 civil, totaling **8646 rows in all 36 tables**. Cases 1–5 are demonstration/control scenarios; cases 6–400 are the 395 background cases (260 criminal, 135 civil). This allocation is a project design choice, not Baltimore's criminal/civil caseload ratio.

Three populations must remain separate:

1. **External statistics:** downloaded police aggregates and historical published BJS tables.
2. **Background simulation:** fictional cases drawn using selected external weights and explicitly assumed relationships.
3. **Demonstrations:** deliberately specified scenarios for SQL coverage, excluded from distribution comparisons.

No real participant names, actual case identifiers, street addresses, or individual police records were imported. People are named `Fictional PersonNNNNN`; case numbers begin `SYN-2024-` (a scenario-series identifier, not necessarily filing year). Courts and laboratories are fictional. Dates, allegations, testimony, findings, claims, outcomes, and relationships are invented. **These records cannot support empirical conclusions about Baltimore, demographic crime patterns, laboratory reliability, or judicial behavior.**

## Sources accessed and saved

Acquisition date: December 22, 2026 UTC; exact request timestamps/statuses are in `data/source_data/access_log.json`. `scripts/acquire_sources.py` retrieves and derives the inputs; `scripts/generate_data.py` runs entirely offline against the saved snapshot.

### Baltimore Police Department

- [Open-data page](https://www.baltimorepolice.org/crime-stats/open-data): downloaded as `data/source_data/bpd_open_data.html`. The page warns of reporting-system transition issues beginning in 2021.
- [Group A API layer](https://services1.arcgis.com/UWYHeuuJISiGmgXx/ArcGIS/rest/services/NIBRS_GroupA_Crime_Data/FeatureServer/0): metadata saved in `data/source_data/bpd_metadata.json`.
- Calendar window: `CrimeDateTime >= 2024-01-01` and `< 2025-01-01`. This is a complete historical calendar window preceding the documented January 2025 reporting change; it is **not a guarantee of complete reporting**.
- The server aggregates `COUNT(RowID)` by `Description, New_District`. The 223 groups sum to **58,066 records**; an independent count-only request agrees. Both full request URLs and responses are saved in `data/source_data/bpd_2024_counts.json` and `data/source_data/bpd_2024_total.json`. The aggregate response did not indicate truncation.
- This denominator is API **records**, not deduplicated incidents, victims, defendants, or court cases. Victim-related fields exist in the source, and report identifiers can recur. Neither unique incident counts nor victim-level rates are inferred. `Total_Incidents` is not summed.
- Cleaning trims labels and maps missing/blank categories to `Unknown`; all categories remain eligible. Sampling uses the **joint** offense/district counts, preserving their association. No personal fields or exact locations are requested. Generated scene locations contain only a source district and fictional site identifier.
- The police distribution supplies a scenario mix, not a claim about the distribution of prosecuted offenses. There is no modeled probability that a report leads to an arrest or prosecution.

### Maryland Judiciary

The [dashboard notes](https://www.mdcourts.gov/dashboard/about) were readable through the browsing tool. Direct Python requests to the notes page and its [Circuit Court filings/dispositions CSV](https://www.mdcourts.gov/sites/default/files/import/dashboard/files/CC_FD_ByCaseType.csv) returned **HTTP 403**, including a JavaScript/browser challenge. The failed response is retained in `data/source_data/maryland_circuit_download.txt`; no challenge was bypassed.

The notes distinguish court categories and caution that certain district-court disposition totals exclude dismissals, while some traffic figures count incidents. **No Maryland numeric distribution was extracted or used.** Baltimore-specific case mix, civil settlement rates, court assignment, and claim-level outcomes therefore remain simulation assumptions. No percentages are attributed to this dashboard.

### Bureau of Justice Statistics

Both requested pages were accessed and saved: [SCPS collection](https://bjs.ojp.gov/data-collection/state-court-processing-statistics-scps-and-national-pretrial-reporting-program-nprp) and [Case Processing](https://bjs.ojp.gov/topics/courts/case-processing).

The [2009 felony-defendant report](https://bjs.ojp.gov/content/pub/pdf/fdluc09.pdf) and its [CSV tables](https://bjs.ojp.gov/content/pub/sheets/fdluc09.zip) are saved as `data/source_data/fdluc09.pdf` and `data/source_data/fdluc09.zip`. Tables 20 and 21 are additionally extracted to individual CSVs; the acquisition script parses their `All offenses` rows using CP1252 encoding.

- **SCPS 2009:** sampled felony defendants in large urban counties, not Baltimore police records or all court cases. Table 20 gives arrest-to-adjudication cumulative percentages of 5%, 21%, 45%, 67%, and 85% at one week, one month, three months, six months, and one year. Differences produce weights **5, 16, 24, 22, 18**, with **15** beyond the observation window. The report's all-offense median is 111 days; no claim is made that uniform-bin simulation reproduces that median.
- **Table 21:** among adjudicated defendants, the published rounded outcome weights used are **66 convicted, 25 dismissed, 1 acquitted, 9 other** (diversion/deferred adjudication). They total 101 because of rounding; the generator normalizes by 101. Pending cases are excluded from this outcome draw. Each background criminal case has one defendant/charge, allowing a transparent defendant-to-scenario mapping, but transfer to the mixed synthetic offense population is an explicit modeling assumption.
- **CJSSC 2005:** the Case Processing page's published FAQ gives **61% tort, 33% contract, 6% real property** among completed general civil trials nationally. These weights apply only to background civil cases marked `Judgment`, which stand for trial-adjudicated cases here. They are not applied as an empirical distribution of all civil filings or individual claims. Within a case, multiple claims are generated conditionally from its selected family.

`data/source_data/distributions.json` saves all calculated weights, labels, and extraction notes. The CJSSC figures are a manual transcription of the saved page's published table-like FAQ, not a fabricated distribution.

## Generator and assumptions

Run `python3 scripts/generate_data.py` using Python 3.11 or later. It uses only the standard library, fixed seed **4152026**, the DDL column order, and the saved distributions. No LLM or network call occurs during generation. Regeneration overwrites only its four generated artifacts: data SQL, scenario manifest, generation summary, and comparison CSV. It does not change the DDL or query file. Byte-identical regeneration was checked; hashes are in `results/validation/reproducibility_checks.json`. A changed source snapshot or generator changes the output.

A case is built around a common incident, participants, and timeline. Each criminal case has a linked incident, charge and defendant; evidence inherits the incident/scene. Statements refer to that incident's event, examinations to its evidence, expert testimony to the actual examiner/exam pair, and evidence use to a charge/defendant in the same case. Civil claims reference plaintiff/defendant participant IDs. Related criminal/civil proceedings share one explicitly linked incident and exhibit.

Assumptions, not external findings:

- Incident dates fall in 2024; arrest occurs 1–20 days later and filing/charging the next day. BJS timing bins use uniform integer days 3–7, 8–30, 31–90, 91–180, and 181–365. The first bin omits days 0–2 to permit the simulated sequence. The 15% censored reference mass becomes unresolved scenarios; it is **not an estimated current Baltimore pending-case rate**. Timing and disposition are sampled independently, without offense-specific causal interpretation.
- Among simulated convictions, 96% are labeled `Guilty plea` as a scenario assumption. `Verdicts` stores both trial verdicts and explicitly labeled guilty-plea adjudications because the shared schema has no separate plea table. Dismissals and diversion do not receive verdict rows; unresolved cases have no final disposition date. Sentencing follows conviction by ten days. `Closed` records adjudication of the merits; sentencing can occur afterward. Appeal filing follows disposition by 25 days, decisions by 180 days; some appeals can remain pending.
- Background civil status weights are 45 settled, 15 dismissed, 20 open, and 20 judgment. Non-judgment claim families are equally likely by assumption. Families map to negligence/intentional tort, breach of contract/warranty, or trespass/nuisance. About 15% receive a second claim. These are illustrative causes, not verified statutory mappings; charge `Statute` remains NULL rather than inventing legal citations.
- Civil amounts requested range from 5,000 to 100,000 per damages row. Judgment awards are 20–85% of requests, dismissal awards are zero, and pending/settled court awards are NULL. A settlement is not represented as a judicial damages award. The control case has equal requested/awarded amounts.
- The court-allocation rule reserves serious-category criminal scenarios for the fictional circuit court; selected lower-level categories can use either trial court. Civil scenarios with aggregate requested amounts above 30,000 use the circuit court; lower amounts use the district court. This is a simplified scenario allocation, not a jurisdictional/legal determination. Appeals use the separate appellate court.
- The background evidence-count distribution is 0/1/2/4 exhibits with weights 30/40/23/7. Types are documents, message exports, or surveillance. Some exhibits receive review examinations; some proceedings have continuances and extra hearings, others lack a hearing record. Missing records mean undocumented in this sample, not necessarily that no real-world hearing would be required.
- Evidence custody is normally two signed same-day transfers. Only the demonstration weapon has a three-day gap, missing sender, and missing signature. Custody irregularity is intentional, not a broken foreign key. Conflicting testimony and disputed authenticity do not assert scientific truth.
- Demographics, professional staffing, all narrative content, injury details, forensic findings, sentence lengths, monetary amounts, appeal outcomes, and their relationships are invented. No race field or demographic crime correlation is synthesized. Some professional identities are reused across cases; case-specific parties remain fictional.

## Background/source comparison

`results/background_comparison.csv` includes every offense and district marginal, criminal disposition and timing categories, and civil-trial families, with source weights, background denominators and percentage-point differences. All 395 background cases are also identified in `data/generation_summary.json`. Demonstrations are excluded. Differences are expected with small random samples; these comparisons assess the generator's use of weights, not empirical validity.

| Variable/category | Reference weight share | Background share | Background count |
| --- | ---: | ---: | ---: |
| offense / AGG. ASSAULT | 9.35% | 12.69% | 33/260 |
| offense / AUTO THEFT | 10.51% | 6.54% | 17/260 |
| offense / COMMON ASSAULT | 17.19% | 19.23% | 50/260 |
| offense / LARCENY | 9.97% | 11.92% | 31/260 |
| offense / VANDALISM | 14.80% | 13.08% | 34/260 |
| closed_criminal_outcome / Convicted | 65.35% | 66.07% | 148/224 |
| closed_criminal_outcome / Dismissed | 24.75% | 23.21% | 52/224 |
| closed_criminal_outcome / Diversion | 8.91% | 9.38% | 21/224 |
| closed_criminal_outcome / Not guilty | 0.99% | 1.34% | 3/224 |
| civil_judgment_family / Contract | 33.00% | 30.00% | 6/20 |
| civil_judgment_family / Real property | 6.00% | 10.00% | 2/20 |
| civil_judgment_family / Tort | 61.00% | 60.00% | 12/20 |

For police comparisons the reference denominator is 58,066 records and the generated denominator is 260 scenario incidents. For criminal outcomes it is the published normalized adjudicated-defendant weights versus only completed background cases. For civil families it is completed national trials versus synthetic judgment cases. These are modeling comparisons across explicitly different populations.

## Demonstration manifest and query handoff

`data/scenario_manifest.json` contains case IDs, query numbers, expected outcomes, shared evidence IDs and relevant person IDs. Case numbers for IDs 1–5 are `SYN-2024-00001` through `SYN-2024-00005`.

| Case | Scenario | Query coverage |
| --- | --- | --- |
| 1 | Homicide; two scenes/weapons/injuries; witness and expert disagreement; custody gap; digital exclusion; mixed verdicts; co-defendant dismissal; appeal | 1, 3–5, 7–8, 10–18, 20–21, 23–26 |
| 2 | Related civil case; two plaintiffs/defendants, three claims, injunction, reduced awards, reused exhibit and appeal | 2 (blocked), 4, 6, 19–20, 22, 26 |
| 3 | Suspected poisoning, biological sample, toxicology and medical finding; shared examiner | 9, 12 |
| 4 | Ordinary dismissed criminal case with no forensic exhibits or special complications | Negative controls listed in manifest |
| 5 | Single-claim civil judgment; requested equals awarded; no motion or appeal | Negative controls for 2, 6, 19, 20, 22, 26 |

All 26 English questions in the Phase I DOCX and their SQL were read. All SQL statements executed without error on the populated database; 25 returned results. `results/validation/query_smoke_counts.json` and a few bounded sample rows in `results/validation/query_smoke_samples.tsv` record the smoke test. This is **not the independent semantic query-validation runner** assigned to the next agent.

Integration issues (query file deliberately unchanged):

- **Q2 is impossible as written:** it groups by unique `ClaimID` and requires count > 1. Case 2 contains two causes for one plaintiff and three total claims, but the current query correctly returns zero under its own predicate. The intended grouping needs review during integration.
- Q3 measures charge-to-**verdict** time, omitting dismissed/diverted cases with no verdict and not using `Cases.DispositionDate`. Do not label it the duration of all final dispositions.
- Q4 also finds shared counsel serving different roles across proceedings; not every result represents a fact witness becoming a party.
- Q12 returns examiner aggregates, not individual case rows; Q10/Q11 return evidence/custody rows. Q24 associates exclusions with examiners but cannot establish responsibility for an exclusion.
- Q19 joins all case hearings rather than a specific motion hearing. No direct motion-hearing key exists.
- Q21 displays a defendant-level sentence alongside each charge, including an acquitted charge; the sentence belongs to the convicted defendant, not that acquitted count.
- Q25 retrieves ballistic findings and statements but does not classify agreement or contradiction. Q26 attaches appeals to original proceedings rather than modeling appeals as new `Cases` rows.

## Row counts

Counts below match the loaded database and `results/validation/population_verification.json`.

| Table | Rows |
| --- | ---: |
| Courts | 3 |
| Cases | 400 |
| People | 978 |
| CaseParticipants | 2299 |
| Incidents | 263 |
| CaseIncidents | 264 |
| CrimeScenes | 264 |
| SceneIndividuals | 264 |
| IncidentEvents | 264 |
| Evidence | 280 |
| Weapons | 2 |
| BiologicalEvidence | 2 |
| Laboratories | 2 |
| ForensicExaminations | 300 |
| ToxicologyResults | 1 |
| MedicalFindings | 3 |
| ChainOfCustody | 560 |
| WitnessStatements | 169 |
| StatementConflicts | 1 |
| ExpertTestimony | 24 |
| DigitalEvidence | 186 |
| Communications | 95 |
| SurveillanceFootage | 91 |
| FootageIndividuals | 91 |
| Hearings | 365 |
| Motions | 30 |
| MotionEvidence | 1 |
| EvidenceAdmissibility | 281 |
| Charges | 265 |
| EvidenceUsage | 281 |
| Verdicts | 154 |
| Sentences | 150 |
| CivilClaims | 155 |
| Damages | 155 |
| Appeals | 2 |
| RelatedCases | 1 |

## Initialization on another computer

Use a MySQL server compatible with the supplied 5.7 schema, and the MySQL command-line client on PATH. Python 3.11+ is needed only for regeneration and population verification. Source refresh additionally requires `requests` (`python3 -m pip install requests`); **refresh is optional** and changes the historical snapshot.

From this project's directory, configure a local login path (the password is entered interactively and never placed in project files):

```sh
mysql_config_editor set --login-path=judicial_project --host=localhost --user=YOUR_MYSQL_USER --password
# The supplied dataset is ready to import; regeneration is optional.
mysql --login-path=judicial_project -e "CREATE DATABASE judicial_proceedings CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
mysql --login-path=judicial_project judicial_proceedings < sql/Judicial_Proceedings_DDL.sql
mysql --login-path=judicial_project judicial_proceedings < sql/Judicial_Proceedings_Data.sql
python3 scripts/verify_population.py --login-path=judicial_project --database=judicial_proceedings
mysql --login-path=judicial_project judicial_proceedings < sql/Judicial_Proceedings_All_26_Queries.sql
```

The account needs permission to create the project database, its tables/triggers, and insert/read rows. Use a **new, empty database**: the files intentionally do not drop tables or databases. If `judicial_proceedings` already exists, choose a new project-only database name consistently in the commands and pass `--database=NEW_NAME` to the verifier. Do not continue after a failed DDL/data import; do not use `--force` to load data. SQL is inserted in foreign-key-safe order inside a transaction; foreign-key and uniqueness checks are enabled. No server-wide settings are changed.

To refresh sources rather than reuse the submitted snapshot:

```sh
python3 scripts/acquire_sources.py
python3 scripts/generate_data.py
```

`python3 scripts/acquire_sources.py --derive-only` recomputes weights from saved source files. Recreate a fresh database after changing generated SQL. Do not run the INSERT file twice against the same populated database.

## Historical local database and verification

- Tested platform: macOS 26.6.2, Apple silicon (`Darwin arm64`); existing conda-forge MySQL **5.7.24 x86_64**, Python 3.11.
- Database: `judicial_phase2`; Unix socket: `/tmp/judicial-phase2.sock`; local account: `root`; no TCP listener (`--skip-networking`). This isolated test instance was initialized without a password and its socket is restricted to the current OS user (mode 600). It does not use or modify an existing MySQL instance.
- Runtime data directory: `/tmp/judicial-phase2-mysql` (mode 700); server log: `/tmp/judicial-phase2.log`; PID file: `/tmp/judicial-phase2.pid`. These are runtime files, not submission artifacts. Temporary directories may disappear after reboot; the SQL files are the durable copy.
- Connect: `mysql --no-defaults --socket=/tmp/judicial-phase2.sock --user=root judicial_phase2`.
- Verify: `python3 scripts/verify_population.py --socket=/tmp/judicial-phase2.sock --user=root --database=judicial_phase2`.
- Stop only this instance: `mysqladmin --no-defaults --socket=/tmp/judicial-phase2.sock --user=root shutdown`.

These connection details describe the historical verification run, not a required setup. For a new installation, use the portable initialization commands in `README.md`.

Verification passed: 36 nonempty InnoDB tables; 65 foreign-key constraints checked against stored rows; both triggers present; 22 semantic checks with zero violations; invalid foreign keys, duplicate participant roles, and self-relations on INSERT/UPDATE rejected in rolled-back tests. A second fresh database was built from the submitted DDL/INSERT files and all 36 table checksums matched (`results/validation/rebuild_verification.json`); that verification-only database was then removed. `results/validation/reproducibility_checks.json` records byte-identical regeneration.

DDL formatting changed comments only. Removing comments/whitespace from before and after produced identical SQL; every column retains a sample value in its table's compact comment. The original query file SHA-256 remains `678ac08593aaecd000c1015cd5a2c08b5b53eb7d64d08c6107df8222a0ec1f34`.

## Limitations and remaining work

The dataset is a relational demonstration, not a validated justice-system simulator. The police snapshot may contain reporting gaps or revised classifications; its record counts cannot be equated with victim or incident counts. Historical national defendant/trial statistics are imperfect analogies for contemporary Baltimore. Source-specific periods are intentionally not merged into one purported empirical cohort. Rare background categories can be absent in a 260-case sample; trial-family comparisons have a particularly small denominator.

Many specialized records occur mainly in the demonstration cases. Statistical relationships among offenses, demographic attributes, evidence, verdicts, and sentences are not fitted. Some schema fields are intentionally NULL where no defensible simulated value is needed. Domain strings and semantic links not enforced by SQL are checked by the population verifier, but this does not prove legal or scientific validity. Applications, independent query validation, advanced analytics, and the final Phase II PDF/interface/screenshots remain separate integration work.
