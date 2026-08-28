"""Initialize the database schema and replace this process with Gunicorn.

파일명: was/start.py
코드 내용: WAS 시작 전에 DB 스키마를 준비하고 Gunicorn을 PID 1 프로세스로 실행
"""

import os

from app import initialize_schema


GUNICORN_COMMAND = [
    "gunicorn",
    "--bind",
    "0.0.0.0:5000",
    "--workers",
    "2",
    "--threads",
    "4",
    "--timeout",
    "30",
    "app:app",
]


def main():
    """Prepare the schema, then hand PID 1 and signal handling to Gunicorn."""
    initialize_schema()
    os.execvp(GUNICORN_COMMAND[0], GUNICORN_COMMAND)


if __name__ == "__main__":
    main()
