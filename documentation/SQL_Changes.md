# SQL Changes

All file paths and commands below are relative to the project root unless marked historical.

## Substantive changes
- Preserved the original 36-table architecture and renamed reserved or ambiguous columns: `Role` became `ParticipantRole`, `Condition` became `WeaponCondition`, and the digital evidence timestamp became `EvidenceTimestamp`.
- Added missing fields for arrest dates and offense categories, final case dispositions, injury details and forensic support, evidence associations to charges and defendants, digital evidence integrity concerns, partial motion rulings, and appeal issues reviewed.
- Added explicit `NULL` or `NOT NULL` declarations for timestamp columns and corrected foreign-key creation order.
- Added composite foreign keys and uniqueness constraints so motions, charges, sentences, civil claims, evidence/scene links, and expert testimony remain within the correct case or incident.
- Added participant-role uniqueness for a person in the same role within one case and a trigger preventing a case from being related to itself.
- Updated the 26 queries for the renamed columns and the new arrest, disposition, injury, digital evidence, motion, appeal, and defendant/evidence fields. Question 3 now uses arrest timing and offense category, and Question 23 links evidence to the relevant defendant and charge.

## Testing
- Tested with MySQL 5.7.24 in an isolated temporary database.
- Executed the complete DDL: all 36 tables were created successfully.
- Executed the complete 26-query file with `--force`; no SQL errors were reported.
- Testing used an empty schema, so it verified SQL compatibility and structure rather than populated-result correctness.

## Limitations
- At the end of the schema-correction stage, sample values were inline and no test dataset had been loaded. The Phase II population work below supersedes that limitation.
- Logical correctness of returned rows still depends on appropriately populated data.
- Composite keys enforce the modeled case or incident relationships, but domain values such as participant roles and disposition names remain user-defined strings in this course-level design.

## Phase II formatting and population
- Consolidated attribute sample comments into one compact sample-record block above each table, including nullable attributes. Verified executable SQL is unchanged after removing comments/whitespace; all 36 table definitions, constraints and triggers are preserved.
- Added `scripts/acquire_sources.py`, saved public aggregate snapshots in `data/source_data/`, and calculated reproducible distribution inputs. Maryland CSV access returned HTTP 403; no Maryland percentages were invented.
- Added `scripts/generate_data.py`, `sql/Judicial_Proceedings_Data.sql`, `data/scenario_manifest.json`, and background distribution comparisons. The fixed-seed dataset contains 400 fictional cases and 8,646 rows.
- Loaded isolated MySQL 5.7.24 database `judicial_phase2`. All 36 tables are populated; 65 foreign keys, 22 semantic checks, constraint rejection tests, and an independent fresh rebuild passed. See `documentation/Data_Methodology.md` for commands, connection details, counts, sources, and limitations.
- Preserved `sql/Judicial_Proceedings_All_26_Queries.sql` byte-for-byte. All 26 statements execute; 25 return results. Q2's unique-ClaimID grouping makes its positive condition impossible. A multi-claim civil example is supplied for the integration agent; additional query interpretation limitations are documented in `documentation/Data_Methodology.md`.
