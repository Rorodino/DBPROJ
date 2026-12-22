# Query validation

Run: 2026-12-22T22:02:24.074516+00:00

Parsed all 26 numbered SELECT queries.

Manifest unavailable; semantic assertions not run.

Times include execution and fetching; exclude connection and CSV writing. Duplicate counts are repeated full rows, warnings rather than proof of an error. Each query uses a separate read-only transaction; run after loading finishes for stable comparisons.

| Query | Execution | Seconds | Rows | Duplicate rows |
|---|---|---|---|---|
| 1 | SUCCESS | 0.001067083008820191 | 3 | 0 |
| 2 | SUCCESS | 0.0004964160034433007 | 0 | 0 |
| 3 | SUCCESS | 0.011804791982285678 | 20 | 0 |
| 4 | SUCCESS | 0.0032188339973799884 | 402 | 0 |
| 5 | SUCCESS | 0.0002887920127250254 | 2 | 0 |
| 6 | SUCCESS | 0.000500208989251405 | 3 | 0 |
| 7 | SUCCESS | 0.000635291013168171 | 5 | 0 |
| 8 | SUCCESS | 0.0003060830058529973 | 3 | 0 |
| 9 | SUCCESS | 0.00019545797840692103 | 1 | 0 |
| 10 | SUCCESS | 0.0007008330139797181 | 40 | 0 |
| 11 | SUCCESS | 0.004026042006444186 | 1 | 0 |
| 12 | SUCCESS | 0.04784895799821243 | 1 | 0 |
| 13 | SUCCESS | 0.000262417015619576 | 1 | 0 |
| 14 | SUCCESS | 0.000213916995562613 | 1 | 0 |
| 15 | SUCCESS | 0.0009902080055326223 | 91 | 0 |
| 16 | SUCCESS | 0.0009684580145403743 | 95 | 14 |
| 17 | SUCCESS | 0.00021220798953436315 | 1 | 0 |
| 18 | SUCCESS | 0.00014424999244511127 | 1 | 0 |
| 19 | SUCCESS | 0.00015650002751499414 | 1 | 0 |
| 20 | SUCCESS | 0.00020095898071303964 | 2 | 0 |
| 21 | SUCCESS | 0.0008684580097906291 | 2 | 0 |
| 22 | SUCCESS | 0.0005037499940954149 | 49 | 0 |
| 23 | SUCCESS | 0.0009542499901726842 | 7 | 0 |
| 24 | SUCCESS | 0.0005088750040158629 | 1 | 0 |
| 25 | SUCCESS | 0.00034637501812539995 | 6 | 0 |
| 26 | SUCCESS | 0.00027641700580716133 | 2 | 0 |

Semantic correctness is not established by execution success. Manifest assertions detect missing expected records, qualifying negative controls, wrong cardinalities and supplied aggregate expectations. They do not establish completeness outside the manifest. See documentation/Query_Logic_Review.md (paths relative to the project root) for the independent English-question review and manifest usage.
