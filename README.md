# Docker 기반 3-Tier 게시판

Nginx, Flask/Gunicorn, PostgreSQL을 Docker Compose로 분리한 CRUD 게시판 프로젝트입니다. 네트워크 격리, 상태 기반 서비스 의존성, Docker Secret, 최소 권한, 읽기 전용 파일 시스템, 자원 제한을 적용해 3-Tier 컨테이너 아키텍처를 구현했습니다.

## 프로젝트 개요

애플리케이션 자체는 작고 단순하게 유지해 컨테이너 구조와 서비스 간 통신 흐름을 쉽게 확인할 수 있도록 구성했습니다. 브라우저 UI와 REST API를 통해 게시글을 생성·조회·수정·삭제할 수 있으며, 데이터베이스는 Compose 내부 네트워크에서만 접근할 수 있습니다.

## 아키텍처

```text
브라우저
  │  :8080
  ▼
board-web — Nginx
  │  /api/
  ▼
board-was — Flask / Gunicorn
  │
  ▼
board-db — PostgreSQL
```

## 기술 스택

- Nginx 1.31.4 Alpine
- Flask 3.1.2, Gunicorn 23
- PostgreSQL 17.11 Alpine
- Docker, Docker Compose
- Python, HTML, 브라우저 JavaScript

## 컨테이너 구성

| 서비스 | 역할 | 호스트 공개 포트 | 연결 네트워크 |
| --- | --- | --- | --- |
| `board-web` | 정적 UI 제공, 리버스 프록시, Web 상태 확인 | `8080`만 공개 | `frontend`, `application` |
| `board-was` | REST API, 입력값 검증, 트랜잭션 처리 | 없음 | `application`, `database` |
| `board-db` | PostgreSQL 데이터 영속화 | 없음 | `database` |
| `board-test` | 격리된 유효성 검증 테스트 | 없음 | 네트워크 미사용, 선택적 `test` 프로필 |

WAS 이미지는 `builder → test → runtime` 멀티 스테이지로 구성했습니다. Web 이미지는 정적 파일 준비 단계와 Nginx 실행 단계를 분리하고, DB 이미지는 불필요한 권한 전환 도구를 제거한 파일 시스템을 런타임 단계에 복사합니다. WAS 빌드는 BuildKit의 pip 캐시 마운트도 사용합니다. 모든 베이스 이미지 태그는 패치 버전까지 고정했으며 `latest` 태그는 사용하지 않습니다.

## 보안과 최소 권한

| 보안 항목 | 적용 내용 |
| --- | --- |
| 비루트 실행 | 모든 런타임·테스트 서비스를 명시적인 비루트 사용자로 실행 |
| 읽기 전용 파일 시스템 | 모든 서비스에 `read_only: true` 적용 |
| 쓰기 가능 경로 제한 | DB named volume과 필요한 경로에만 `tmpfs` 사용 |
| Linux capability | `cap_drop: [ALL]` 적용 |
| 권한 상승 방지 | `no-new-privileges:true` 적용 |
| DB 비밀번호 | `/run/secrets/db_password`에 마운트되는 Docker Compose Secret 사용 |
| 자원 제어 | CPU, 메모리, PID 제한 적용 |

API는 `DB_PASSWORD_FILE` 환경 변수를 필수로 요구하고 Secret 파일을 직접 읽습니다. 소스 코드에는 기본 DB 비밀번호가 포함되어 있지 않습니다.

## 상태 확인과 서비스 의존성

- PostgreSQL: `pg_isready`
- WAS: `GET /api/health`
- Web: `GET /health`

`board-was`는 DB가 정상 상태가 될 때까지 기다리고, `board-web`은 WAS가 정상 상태가 된 뒤 시작합니다. 서비스 시작 순서와 각 상태 확인 엔드포인트를 분리해 구성했습니다.

## 네트워크 격리

```text
frontend:    board-web
application: board-web ↔ board-was  (내부 네트워크)
database:    board-was ↔ board-db   (내부 네트워크)
```

Web 서비스는 DB 네트워크에 참여하지 않으며 DB는 호스트 포트를 공개하지 않습니다. WAS만 애플리케이션 네트워크와 데이터베이스 네트워크를 연결합니다.

## 자원 제한

Compose에서 런타임 서비스별 CPU, 메모리, PID 제한을 적용합니다. 값은 비밀 정보가 아닌 `.env` 환경 변수로 조정할 수 있으며, 기본값은 로컬 실행에 맞춰 비교적 보수적으로 설정했습니다.

## 주요 기능과 API

- `GET /api/health`: API 상태 확인
- `GET /api/posts`: 게시글 목록 조회
- `GET /api/posts/<id>`: 게시글 단건 조회
- `POST /api/posts`: 게시글 생성
- `PUT /api/posts/<id>`: 게시글 수정
- `DELETE /api/posts/<id>`: 게시글 삭제
- 입력값 공백 정리와 최대 길이 검증
- commit, rollback, 연결 종료를 포함한 트랜잭션 컨텍스트 관리

## 프로젝트 구조

```text
.
├── compose.yml                 # 공통 서비스·이미지·네트워크·볼륨
├── compose.override.yml        # 로컬 설정, 보안·자원 제한, test 프로필
├── db/
│   └── Dockerfile              # PostgreSQL 런타임 이미지
├── was/
│   ├── app.py                  # Flask API와 DB 처리
│   ├── start.py                # DB 초기화 후 Gunicorn 실행
│   ├── requirements.txt
│   └── tests/                  # 입력값 검증 테스트
├── web/
│   ├── nginx.conf              # 정적 파일, API 프록시, 상태 확인
│   └── index.html              # 게시판 UI
└── secrets/
    └── README.md               # 로컬 DB Secret 생성 안내
```

## 빠른 시작

### 1. 환경 설정과 DB Secret 생성

Linux, macOS, Git Bash 기준 명령입니다.

```bash
cp .env.example .env
mkdir -p secrets
printf '%s' 'your-local-password' > secrets/db_password.txt
chmod 600 secrets/db_password.txt
```

Windows PowerShell에서는 다음과 같이 생성할 수 있습니다.

```powershell
Copy-Item .env.example .env
New-Item -ItemType Directory -Force secrets | Out-Null
[System.IO.File]::WriteAllText("secrets/db_password.txt", "your-local-password")
```

### 2. 설정 검증과 컨테이너 실행

```bash
docker compose config --quiet
docker compose up -d --build
```

### 3. 접속과 상태 확인

브라우저에서 `http://localhost:8080`에 접속합니다. `.env`에서 `WEB_PORT`를 바꿨다면 해당 포트를 사용합니다.

```bash
curl --fail http://localhost:8080/health
curl --fail http://localhost:8080/api/health
docker compose ps
```

### 4. 종료

```bash
docker compose down
```

DB 데이터 볼륨까지 삭제하려는 경우에만 `docker compose down -v`를 사용하세요. 로컬 `.env`와 `secrets/db_password.txt`는 Git에서 제외됩니다. 실제 비밀번호를 저장소에 커밋하지 마세요.

## 테스트와 검증

호스트의 Python 패키지에 의존하지 않고 Docker의 `test` 프로필에서 테스트를 실행합니다.

```bash
docker compose --profile test build board-test
docker compose --profile test run --rm --no-deps board-test
```

테스트 컨테이너는 비루트·읽기 전용으로 실행되며 네트워크를 사용하지 않습니다. 자세한 재검증 기록은 [DOCKER_VALIDATION.md](DOCKER_VALIDATION.md)에서 확인할 수 있습니다.

| 검증 항목 | 현재 로컬 검증 결과 (2026-08-28) |
| --- | --- |
| Docker test 프로필 | 통과 — 유효성 검증 테스트 4개 |
| Compose 빌드와 시작 | 통과 — DB, WAS, Web 모두 정상 상태 |
| HTTP 상태 확인 | 통과 — Web과 API 모두 200 응답 |
| CRUD 스모크 테스트 | 통과 — 생성, 조회, 수정, 삭제, 삭제 후 조회 확인 |
| 런타임 격리 | 확인 — 네트워크, 비루트, 읽기 전용 FS, capability, 자원 제한, Secret 마운트 |
| Docker Scout | 발견된 취약점이 남아 있음 — 상세 내용은 검증 문서 참고 |

## 보안 스캔

Docker Scout 결과는 이미지와 검사 시점에 따라 달라집니다. 검증 문서는 과거 결과와 현재 재검증 결과를 구분해 기록하며, 이미지에 취약점이 없다고 주장하지 않습니다.

## 멀티 아키텍처 빌드

이미지를 레지스트리에 push하지 않고 `linux/amd64`, `linux/arm64`용 런타임 빌드를 검증할 수 있습니다.

```bash
docker buildx build --platform linux/amd64,linux/arm64 --target runtime --output=type=cacheonly ./db
docker buildx build --platform linux/amd64,linux/arm64 --target runtime --output=type=cacheonly ./was
docker buildx build --platform linux/amd64,linux/arm64 --target runtime --output=type=cacheonly ./web
```

Apple Silicon에서 로컬 런타임 검증은 arm64 컨테이너를 확인합니다. amd64 빌드 성공만으로 amd64 환경의 런타임 동작까지 검증되는 것은 아닙니다.

## 현재 한계

- 고가용성이나 운영 환경 배포를 위한 구성이 아닌 소규모 게시판 예제입니다.
- 현재 자동화 테스트는 요청 데이터 검증에 집중되어 있어 API·Compose 통합 테스트 범위가 제한적입니다.
- 베이스 이미지가 변경되면 런타임 이미지의 취약점 상태를 다시 검사해야 합니다.
- 전체 Compose 검증에는 Docker를 실행할 수 있는 환경이 필요합니다.

## 핵심 학습 내용

- 외부 포트를 공개하기 전에 서비스 역할과 네트워크를 분리하는 방법
- 시작 준비 상태, Secret 전달, 파일 시스템 쓰기, 권한, 자원 제한을 컨테이너 설계에 포함하는 방법
- Compose 설정 확인뿐 아니라 실제 애플리케이션 동작과 런타임 상태를 함께 검증하는 방법
