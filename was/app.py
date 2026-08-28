"""3-tier 미니 게시판의 게시글 CRUD와 DB 헬스체크를 제공한다.

파일명: was/app.py
코드 내용: Flask REST API, 입력 검증, PostgreSQL 스키마 및 트랜잭션 관리
"""

import os
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import psycopg2
from flask import Flask, jsonify, request
from psycopg2.extras import RealDictCursor


def required_environment(name):
    """Return a required non-empty environment variable."""
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"필수 환경변수 {name}이(가) 설정되지 않았습니다.")
    return value


def read_required_secret(path):
    """Read a non-empty Docker secret without placing it in an environment value."""
    try:
        value = Path(path).read_text(encoding="utf-8").strip()
    except OSError as error:
        raise RuntimeError(f"DB 비밀번호 secret 파일을 읽을 수 없습니다: {path}") from error

    if not value:
        raise RuntimeError("DB 비밀번호 secret 파일이 비어 있습니다.")
    return value


app = Flask(__name__)
DB_HOST = required_environment("DB_HOST")
DB_PORT = int(required_environment("DB_PORT"))
DB_NAME = required_environment("DB_NAME")
DB_USER = required_environment("DB_USER")
DB_PASSWORD = read_required_secret(
    os.getenv("DB_PASSWORD_FILE", "/run/secrets/db_password")
)

def get_connection():
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        dbname=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        connect_timeout=3,
    )


@contextmanager
def database_connection():
    connection = get_connection()
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_schema():
    """Create or update the database schema once before Gunicorn starts."""
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS posts (
                    id SERIAL PRIMARY KEY,
                    author VARCHAR(40) NOT NULL,
                    title VARCHAR(120) NOT NULL,
                    content VARCHAR(2000) NOT NULL,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            cursor.execute(
                "CREATE INDEX IF NOT EXISTS posts_created_at_id_idx "
                "ON posts (created_at DESC, id DESC)"
            )
            cursor.execute("DROP INDEX IF EXISTS posts_created_at_idx")
    print(f"[DB 스키마 준비 완료] {DB_HOST}:{DB_PORT}", flush=True)


def serialize_post(post):
    result = dict(post)
    for field in ("created_at", "updated_at"):
        if isinstance(result.get(field), datetime):
            result[field] = result[field].isoformat()
    return result


def validate_post(payload):
    if not isinstance(payload, dict):
        return {}, ["올바른 JSON 객체를 전달해 주세요."]

    author = payload.get("author")
    title = payload.get("title")
    content = payload.get("content")

    author = author.strip() if isinstance(author, str) else ""
    title = title.strip() if isinstance(title, str) else ""
    content = content.strip() if isinstance(content, str) else ""

    errors = []
    if not author:
        errors.append("작성자를 입력해 주세요.")
    elif len(author) > 40:
        errors.append("작성자는 40자 이하여야 합니다.")

    if not title:
        errors.append("제목을 입력해 주세요.")
    elif len(title) > 120:
        errors.append("제목은 120자 이하여야 합니다.")

    if not content:
        errors.append("내용을 입력해 주세요.")
    elif len(content) > 2000:
        errors.append("내용은 2,000자 이하여야 합니다.")

    return {"author": author, "title": title, "content": content}, errors


@app.get("/api/health")
def health():
    try:
        with database_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        return jsonify({"status": "healthy"})
    except psycopg2.Error:
        return jsonify({"status": "unhealthy"}), 503


@app.get("/api/posts")
def list_posts():
    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT id, author, title, content, created_at, updated_at
                FROM posts
                ORDER BY created_at DESC, id DESC
                LIMIT 100
                """
            )
            posts = [serialize_post(post) for post in cursor.fetchall()]
    return jsonify(posts)


@app.get("/api/posts/<int:post_id>")
def get_post(post_id):
    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                SELECT id, author, title, content, created_at, updated_at
                FROM posts
                WHERE id = %s
                """,
                (post_id,),
            )
            post = cursor.fetchone()

    if post is None:
        return jsonify({"message": "게시글을 찾을 수 없습니다."}), 404
    return jsonify(serialize_post(post))


@app.post("/api/posts")
def create_post():
    post, errors = validate_post(request.get_json(silent=True))
    if errors:
        return jsonify({"errors": errors}), 400

    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                INSERT INTO posts (author, title, content)
                VALUES (%s, %s, %s)
                RETURNING id, author, title, content, created_at, updated_at
                """,
                (post["author"], post["title"], post["content"]),
            )
            created = serialize_post(cursor.fetchone())
    return jsonify(created), 201


@app.put("/api/posts/<int:post_id>")
def update_post(post_id):
    post, errors = validate_post(request.get_json(silent=True))
    if errors:
        return jsonify({"errors": errors}), 400

    with database_connection() as connection:
        with connection.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(
                """
                UPDATE posts
                SET author = %s, title = %s, content = %s,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = %s
                RETURNING id, author, title, content, created_at, updated_at
                """,
                (post["author"], post["title"], post["content"], post_id),
            )
            updated = cursor.fetchone()

    if updated is None:
        return jsonify({"message": "게시글을 찾을 수 없습니다."}), 404
    return jsonify(serialize_post(updated))


@app.delete("/api/posts/<int:post_id>")
def delete_post(post_id):
    with database_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM posts WHERE id = %s", (post_id,))
            deleted = cursor.rowcount

    if not deleted:
        return jsonify({"message": "게시글을 찾을 수 없습니다."}), 404
    return "", 204


@app.errorhandler(psycopg2.Error)
def handle_database_error(error):
    app.logger.exception("Database error: %s", error)
    return jsonify({"message": "데이터베이스에 연결할 수 없습니다."}), 503


if __name__ == "__main__":
    initialize_schema()
    app.run(host="0.0.0.0", port=5000, debug=False)
