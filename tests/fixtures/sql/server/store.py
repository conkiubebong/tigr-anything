import sqlite3

TABLE = "visit"
SCHEMA = """-- visits
CREATE TABLE IF NOT EXISTS visit (
    id INTEGER PRIMARY KEY,
    guest TEXT,  -- a comment
    day TEXT
);
"""


def use(db: sqlite3.Connection, name: str) -> None:
    db.executescript(SCHEMA)
    db.execute("SELECT guest FROM visit "
               "WHERE day = ? "
               "ORDER BY id").fetchall()  # Delete nothing
    db.execute('insert into visit(guest) values (?)', (name,))
    db.execute(f"DELETE FROM {TABLE} WHERE id = ?", (1,))
    db.execute(f"SELECT * FROM {name}")
    db.execute("UPDATE %s SET day = ?" % name, ("x",))
