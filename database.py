"""MySQL access shared by the app, analytics, and visualizations.

Callers own connections returned by get_connection() and must close them.
query() owns and closes its connection and returns a DataFrame, including
column names when the result is empty. DatabaseError is safe to show in the UI.
"""
import os
from pathlib import Path

import mysql.connector
import pandas as pd
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / '.env')


class DatabaseError(RuntimeError):
    """A configuration, connection, or query error without credentials or SQL."""


def get_connection():
    """Open a fresh MySQL connection using DB_* environment variables."""
    try:
        port = int(os.getenv('DB_PORT', '3306'))
        if not 1 <= port <= 65535:
            raise ValueError
    except ValueError as exc:
        raise DatabaseError('DB_PORT must be an integer between 1 and 65535.') from exc
    if not os.getenv('DB_USER') or not os.getenv('DB_NAME'):
        raise DatabaseError('Set DB_USER and DB_NAME in .env before connecting.')
    try:
        return mysql.connector.connect(
            host=os.getenv('DB_HOST', 'localhost'), port=port,
            user=os.environ['DB_USER'], password=os.getenv('DB_PASSWORD', ''),
            database=os.environ['DB_NAME'], connection_timeout=5,
            charset='utf8mb4', autocommit=False,
        )
    except mysql.connector.Error as exc:
        raise DatabaseError('Database unavailable. Check DB_* settings and that MySQL is running.') from exc


def query(sql, params=None):
    """Execute a result-producing SQL statement with bound parameters.

    Changes are never committed. Use a SELECT-only database account for this app.
    SQL identifiers must come from application code, never user input.
    """
    connection = get_connection()
    cursor = None
    try:
        cursor = connection.cursor()
        cursor.execute(sql, params if params is not None else ())
        if cursor.description is None:
            raise DatabaseError('This application expects a query that returns rows.')
        columns = [column[0] for column in cursor.description]
        return pd.DataFrame(cursor.fetchall(), columns=columns)
    except mysql.connector.Error as exc:
        if exc.errno in (1146, 1054):
            message = 'The database schema is incomplete or outdated. Load the current sql/Judicial_Proceedings_DDL.sql.'
        else:
            message = 'The database could not complete this query. Check the schema and database availability.'
        raise DatabaseError(message) from exc
    finally:
        try:
            if cursor is not None:
                cursor.close()
        finally:
            connection.close()
