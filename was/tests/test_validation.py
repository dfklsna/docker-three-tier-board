"""Validate board post payload normalization without requiring a live database.

파일명: was/tests/test_validation.py
코드 내용: 게시글 필수값, 타입, 공백 제거 및 최대 길이 검증 단위 테스트
"""

import os
import unittest


os.environ.update(
    DB_HOST="board-db",
    DB_PORT="5432",
    DB_NAME="board",
    DB_USER="board_test_user",
    DB_PASSWORD_FILE="/etc/hostname",
)

from app import validate_post  # noqa: E402  (environment must be set first)


class ValidatePostTests(unittest.TestCase):
    def setUp(self):
        self.valid = {
            "author": "작성자",
            "title": "제목",
            "content": "게시글 내용",
        }

    def test_valid_payload_is_trimmed(self):
        post, errors = validate_post(
            {"author": " 작성자 ", "title": " 제목 ", "content": " 내용 "}
        )

        self.assertEqual(errors, [])
        self.assertEqual(
            post, {"author": "작성자", "title": "제목", "content": "내용"}
        )

    def test_payload_must_be_object(self):
        for payload in (None, [], "text", 123):
            with self.subTest(payload=payload):
                _, errors = validate_post(payload)
                self.assertTrue(errors)

    def test_each_field_rejects_missing_or_invalid_values(self):
        for field in self.valid:
            missing = dict(self.valid)
            missing.pop(field)
            _, errors = validate_post(missing)
            self.assertTrue(errors)

            for value in (None, "", "   ", 123, [], {}):
                with self.subTest(field=field, value=value):
                    _, errors = validate_post({**self.valid, field: value})
                    self.assertTrue(errors)

    def test_each_field_rejects_values_over_limit(self):
        limits = {"author": 40, "title": 120, "content": 2000}

        for field, limit in limits.items():
            with self.subTest(field=field):
                _, errors = validate_post({**self.valid, field: "x" * (limit + 1)})
                self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
