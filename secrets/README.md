# DB secret 디렉터리

- 파일명: `secrets/README.md`
- 코드 내용: 로컬 DB 비밀번호 secret 생성 방법 안내

실행 전에 프로젝트 루트에서 아래 명령으로 Git에 포함되지 않는 비밀번호 파일을
생성합니다.

```bash
umask 077
openssl rand -base64 32 > secrets/db_password.txt
```

비밀번호를 `.env`, `compose.yml`, 애플리케이션 코드에 직접 작성하지 않습니다.
