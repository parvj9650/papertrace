"""The database, where everything is saved.

On a laptop it is one file. Online it is a Postgres database, because free hosting deletes files at every restart.
The same SQL works on both.
"""
import logging
import sqlite3
import threading
from contextlib import contextmanager

from app.config import BACKEND, setting

FILE = BACKEND / "data" / "papertrace.db"
log = logging.getLogger("papertrace")

TABLES = """
CREATE TABLE IF NOT EXISTS papers (
    id TEXT PRIMARY KEY, paper TEXT NOT NULL, pdf BYTES, owner TEXT);
CREATE TABLE IF NOT EXISTS questions (
    paper_id TEXT, kind TEXT, item_id TEXT, id TEXT, question TEXT NOT NULL, added DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (paper_id, kind, item_id, id));

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY, login TEXT NOT NULL UNIQUE, name TEXT NOT NULL, password TEXT NOT NULL, email TEXT, google_id TEXT);
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users ON DELETE CASCADE, ends DOUBLE PRECISION NOT NULL);

CREATE TABLE IF NOT EXISTS saved (
    user_id TEXT REFERENCES users ON DELETE CASCADE, paper_id TEXT, title TEXT NOT NULL, opened TEXT NOT NULL,
    PRIMARY KEY (user_id, paper_id));
CREATE TABLE IF NOT EXISTS quizzes (
    user_id TEXT, paper_id TEXT, date TEXT, answers TEXT NOT NULL,
    PRIMARY KEY (user_id, paper_id, date), FOREIGN KEY (user_id, paper_id) REFERENCES saved ON DELETE CASCADE);
CREATE TABLE IF NOT EXISTS seen (
    user_id TEXT, paper_id TEXT, question_id TEXT, at DOUBLE PRECISION NOT NULL,
    PRIMARY KEY (user_id, paper_id, question_id), FOREIGN KEY (user_id, paper_id) REFERENCES saved ON DELETE CASCADE)
"""

pools: dict = {}  # open connections to the online database, ready to be used again
ready: set[str] = set()  # databases that have their tables
pool_lock, table_lock = threading.Lock(), threading.Lock()


class DatabaseProblem(Exception):
    """The message is shown to the student."""


@contextmanager
def work():
    """Gives a function that runs SQL. Everything inside one "with" is saved together, or not at all."""
    address = setting("DATABASE_URL")
    problems = (sqlite3.OperationalError,)
    if address:
        import psycopg  # only needed online
        problems = (psycopg.OperationalError,)

    try:
        make_tables(address)
        with connect(address) as connection:
            def run(sql: str, *values) -> list[tuple]:
                cursor = connection.execute(sql if address else sql.replace("%s", "?"), values)
                return cursor.fetchall() if cursor.description else []
            yield run
    except problems as problem:
        log.exception("The database did not answer")
        raise DatabaseProblem("PaperTrace can't reach its saved papers right now. Please try again in a moment.") from problem


def make_tables(address: str) -> None:
    """Only the first time. It is saved on its own, so that an error later can't undo it."""
    place = address or str(FILE)
    if place in ready and (address or FILE.exists()):
        return
    with table_lock, connect(address) as connection:
        for table in TABLES.split(";"):
            connection.execute(table.replace("BYTES", "BYTEA" if address else "BLOB"))
        there = [column[0] for column in connection.execute("SELECT * FROM users LIMIT 0").description]
        for column in ("email", "google_id"):
            if column not in there:  # the first version had only names
                connection.execute(f"ALTER TABLE users ADD COLUMN {column} TEXT")
            connection.execute(f"CREATE UNIQUE INDEX IF NOT EXISTS one_{column} ON users ({column})")
        ready.add(place)


def connect(address: str):
    return online(address) if address else on_this_computer()


@contextmanager
def on_this_computer():
    connection = sqlite3.connect(FILE, timeout=10)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:  # saves at the end, or undoes everything after an error
            yield connection
    finally:
        connection.close()


def online(address: str):
    with pool_lock:
        if address not in pools:
            from psycopg_pool import ConnectionPool
            # A free database sleeps when nobody uses it. So each connection is checked first, and replaced if it was cut.
            pools[address] = ConnectionPool(address, min_size=0, max_size=5, timeout=20, check=ConnectionPool.check_connection,
                                            kwargs={"prepare_threshold": None}, open=True)
    return pools[address].connection()


def places(rows: list[tuple]) -> str:
    """The (%s, %s), (%s, %s) part of an INSERT with many rows."""
    return ", ".join("(" + ", ".join(["%s"] * len(row)) + ")" for row in rows)
