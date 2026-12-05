import os

import psycopg
from flask import Flask, jsonify, request
from psycopg.rows import dict_row

app = Flask(__name__)


def connect_db():
    return psycopg.connect(
        host=os.environ["DB_HOST"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        connect_timeout=3,
        row_factory=dict_row,
    )


@app.errorhandler(psycopg.OperationalError)
def database_unavailable(error):
    app.logger.error("Database operation failed: %s", type(error).__name__)
    return jsonify(error="database unavailable"), 503


@app.get("/health")
def health():
    with connect_db() as conn:
        conn.execute("SELECT 1").fetchone()
    return jsonify(status="ok")


@app.post("/books")
def create_book():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error="expected a JSON object"), 400

    fields = ("title", "author", "category")
    if any(
        not isinstance(data.get(field), str) or not data[field].strip()
        for field in fields
    ):
        return jsonify(error="title, author and category are required"), 400

    title, author, category = (data[field].strip() for field in fields)
    year = data.get("publication_year")
    if type(year) is not int or not 1 <= year <= 9999:
        return jsonify(error="publication_year must be an integer from 1 to 9999"), 400

    with connect_db() as conn:
        author_row = conn.execute(
            """
            INSERT INTO authors (name) VALUES (%s)
            ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """,
            (author,),
        ).fetchone()
        category_row = conn.execute(
            """
            INSERT INTO categories (name) VALUES (%s)
            ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """,
            (category,),
        ).fetchone()
        book = conn.execute(
            """
            INSERT INTO books (title, publication_year, author_id, category_id)
            VALUES (%s, %s, %s, %s)
            RETURNING id, title, publication_year
            """,
            (title, year, author_row["id"], category_row["id"]),
        ).fetchone()

    return jsonify(**book, author=author, category=category), 201


@app.get("/books")
def list_books():
    search = request.args.get("q", "").strip()
    author = request.args.get("author", "").strip()
    category = request.args.get("category", "").strip()

    with connect_db() as conn:
        books = conn.execute(
            """
            SELECT b.id, b.title, b.publication_year,
                   a.name AS author, c.name AS category
            FROM books AS b
            JOIN authors AS a ON a.id = b.author_id
            JOIN categories AS c ON c.id = b.category_id
            WHERE position(lower(%s) IN lower(b.title)) > 0
              AND (%s = '' OR lower(a.name) = lower(%s))
              AND (%s = '' OR lower(c.name) = lower(%s))
            ORDER BY b.id
            """,
            (search, author, author, category, category),
        ).fetchall()

    return jsonify(books)
