# syntax=docker/dockerfile:1.7
# 파일명: was/Dockerfile
# 코드 내용: Python WAS 의존성을 빌드 단계에서 설치하고 비루트 런타임 이미지를 생성한다.

FROM python:3.12.14-slim-trixie AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /build

COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --prefix=/install -r requirements.txt


FROM builder AS test

ENV PYTHONPATH=/install/lib/python3.12/site-packages

WORKDIR /src

COPY app.py start.py ./
COPY tests ./tests

RUN python -m compileall -q app.py start.py tests \
    && python -m unittest discover -s tests -v \
    && groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --no-create-home \
       --home-dir /nonexistent --shell /usr/sbin/nologin appuser \
    && chown -R 10001:10001 /src

USER 10001:10001

CMD ["python", "-m", "unittest", "discover", "-s", "tests", "-v"]


FROM python:3.12.14-slim-trixie AS runtime

LABEL org.opencontainers.image.title="board-was" \
      org.opencontainers.image.description="3-tier 미니 게시판 Flask WAS" \
      org.opencontainers.image.version="1.1.0" \
      org.opencontainers.image.created="2026-08-21"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN groupadd --gid 10001 app \
    && useradd --uid 10001 --gid app --no-create-home \
       --home-dir /nonexistent --shell /usr/sbin/nologin appuser

WORKDIR /app

COPY --from=builder /install /usr/local
COPY --from=test --chown=10001:10001 /src/app.py /src/start.py ./

USER 10001:10001

EXPOSE 5000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/health', timeout=2)" || exit 1

CMD ["python", "start.py"]
