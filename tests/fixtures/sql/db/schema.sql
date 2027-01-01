-- invented library schema
CREATE TABLE IF NOT EXISTS author (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    rating NUMERIC(4, 2) DEFAULT 0
);
CREATE TABLE book (
    author_id INTEGER NOT NULL,
    title TEXT NOT NULL,
    PRIMARY KEY (author_id, title),
    FOREIGN KEY (author_id) REFERENCES author (id) ON DELETE CASCADE
);
CREATE UNIQUE INDEX IF NOT EXISTS book_title ON book (title COLLATE NOCASE);
CREATE VIEW book_view AS SELECT name FROM author;
ALTER TABLE book ADD COLUMN pages INTEGER;
