"""Run with python3 scripts/validate_queries.py; install mysql-connector-python pandas.

Manifest CSV columns: query_number,match_json,expected_count,tolerance.
match_json is a JSON object of result column/value pairs; {} matches all rows.
expected_count is an exact count (0 = negative control), or 'present'.
Optional value_column,expected_value assert a numeric aggregate on one matched row.
NULL is represented by JSON null. Unlisted rows are not assumed incorrect.
"""
import argparse
import json
import os
from pathlib import Path
import re
import time
from datetime import datetime, timezone

import pandas as pd
import mysql.connector
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parents[1]
load_dotenv(BASE / ".env")


def parse_queries(path):
    parts = re.split(r'^\s*--\s*Question\s+(\d+)\s*$', path.read_text(), flags=re.M)
    queries = [(int(parts[i]), parts[i + 1].strip()) for i in range(1, len(parts), 2)]
    if [n for n, _ in queries] != list(range(1, 27)):
        raise ValueError('Expected exactly Question 1 through Question 26 in order')
    if any(not sql.upper().startswith('SELECT') for _, sql in queries):
        raise ValueError('Only SELECT queries are supported')
    return queries


def check_manifest(frame, rows):
    checks = []
    for index, row in rows.iterrows():
        try:
            match = json.loads(row['match_json'])
            if not isinstance(match, dict):
                raise ValueError('match_json must be an object')
            selected = frame
            for column, value in match.items():
                selected = selected[selected[column].isna() if value is None else
                                    selected[column].astype(str).eq(str(value))]
            expected = row['expected_count']
            ok = len(selected) > 0 if expected == 'present' else len(selected) == int(expected)
            detail = f'matched {len(selected)}, expected {expected}'
            if row.get('value_column', ''):
                tolerance = float(row.get('tolerance', '') or 0.000001)
                ok = ok and len(selected) == 1 and abs(float(selected.iloc[0][row['value_column']]) - float(row['expected_value'])) <= tolerance
                detail += '; aggregate value checked'
            checks.append(f"manifest row {index + 2}: {'PASS' if ok else 'FAIL'} ({detail})")
        except (ValueError, KeyError, TypeError, OverflowError) as exc:
            checks.append(f'manifest row {index + 2}: ERROR {exc}')
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--queries', type=Path, default=BASE / 'sql/Judicial_Proceedings_All_26_Queries.sql')
    parser.add_argument('--manifest', type=Path, default=BASE / 'data/demonstration_cases.csv')
    parser.add_argument('--output-dir', type=Path, default=BASE / 'results/query_outputs')
    parser.add_argument('--report', type=Path, default=BASE / 'results/validation/query_validation_latest.md')
    parser.add_argument('--parse-only', action='store_true')
    args = parser.parse_args()
    queries = parse_queries(args.queries)
    manifest = pd.DataFrame()
    notes = []
    failed = False
    if args.manifest.exists():
        try:
            manifest = pd.read_csv(args.manifest, dtype=str, keep_default_na=False)
            required = {'query_number', 'match_json', 'expected_count'}
            if not required <= set(manifest):
                raise ValueError('required columns: ' + ', '.join(sorted(required)))
            manifest['query_number'] = manifest['query_number'].astype(int)
            if not manifest['query_number'].between(1, 26).all():
                raise ValueError('query_number must be 1–26')
            notes.append(f'Manifest loaded: {len(manifest)} assertions.')
        except Exception as exc:
            notes.append(f'Manifest ERROR: {exc}')
            manifest = pd.DataFrame()
            failed = True
    else:
        notes.append('Manifest unavailable; semantic assertions not run.')
    config = {key: os.environ.get(env) for key, env in [('host', 'DB_HOST'), ('port', 'DB_PORT'), ('user', 'DB_USER'), ('password', 'DB_PASSWORD'), ('database', 'DB_NAME')]}
    missing = [key for key, value in config.items() if value is None]
    unavailable = 'Parse-only mode' if args.parse_only else ('Missing DB environment variables: ' + ', '.join(missing) if missing else '')
    results = []
    for number, sql in queries:
        connection = None
        cursor = None
        record = {'query': number, 'status': 'NOT RUN', 'seconds': None, 'rows': None, 'duplicates': None, 'checks': [], 'error': ''}
        target = args.output_dir / f'query_{number:02d}.csv'
        if target.exists():
            target.unlink()  # Do not leave stale output from a previous run.
        if not unavailable:
            started = None
            try:
                connection = mysql.connector.connect(**config, connection_timeout=10)
                connection.start_transaction(readonly=True)
                cursor = connection.cursor()
                started = time.perf_counter()
                cursor.execute(sql)
                data = cursor.fetchall()
                record['seconds'] = time.perf_counter() - started
                frame = pd.DataFrame(data, columns=cursor.column_names)
                record.update(status='SUCCESS', rows=len(frame), duplicates=int(frame.duplicated().sum()))
                args.output_dir.mkdir(parents=True, exist_ok=True)
                frame.to_csv(target, index=False)
                if not manifest.empty:
                    record['checks'] = check_manifest(frame, manifest[manifest.query_number == number])
                if any('FAIL' in item or 'ERROR' in item for item in record['checks']):
                    failed = True
            except Exception as exc:
                record.update(status='ERROR', error=str(exc).replace(config.get('password') or '\0', '[REDACTED]'))
                if started is not None:
                    record['seconds'] = time.perf_counter() - started
                failed = True
            finally:
                if cursor is not None:
                    cursor.close()
                if connection is not None:
                    connection.close()
        results.append(record)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / 'validation_summary.json').write_text(json.dumps(results, indent=2))
    lines = ['# Query validation', '', f'Run: {datetime.now(timezone.utc).isoformat()}', '', 'Parsed all 26 numbered SELECT queries.', unavailable, *notes, '', 'Times include execution and fetching; exclude connection and CSV writing. Duplicate counts are repeated full rows, warnings rather than proof of an error. Each query uses a separate read-only transaction; run after loading finishes for stable comparisons.', '', '| Query | Execution | Seconds | Rows | Duplicate rows |', '|---|---|---|---|---|']
    for r in results:
        lines.append(f"| {r['query']} | {r['status']} | {r['seconds'] if r['seconds'] is not None else '—'} | {r['rows'] if r['rows'] is not None else '—'} | {r['duplicates'] if r['duplicates'] is not None else '—'} |")
    for r in results:
        for detail in ([r['error']] if r['error'] else []) + r['checks']:
            lines.append(f"\nQ{r['query']}: {detail}")
    lines += ['', 'Semantic correctness is not established by execution success. Manifest assertions detect missing expected records, qualifying negative controls, wrong cardinalities and supplied aggregate expectations. They do not establish completeness outside the manifest. See documentation/Query_Logic_Review.md (paths relative to the project root) for the independent English-question review and manifest usage.']
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text('\n'.join(lines) + '\n')
    print(f'Wrote {args.report}')
    return 1 if failed else (2 if unavailable and not args.parse_only else 0)


if __name__ == '__main__':
    raise SystemExit(main())
