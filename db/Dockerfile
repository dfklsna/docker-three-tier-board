# 파일명: db/Dockerfile
# 코드 내용: PostgreSQL 이미지를 비루트 전용으로 최소화하고 불필요한 권한 전환 도구를 제거한다.

FROM postgres:17.11-alpine3.24 AS sanitized

# gosu는 root에서 postgres로 권한을 낮출 때만 필요하다.
# 이 이미지는 처음부터 PostgreSQL UID/GID 70으로 실행하므로 공격 표면에서 제거한다.
RUN rm -f /usr/local/bin/gosu


# 제거된 바이너리가 하위 이미지 레이어에도 남지 않도록 정리된 파일시스템만 복사한다.
FROM scratch AS runtime

LABEL org.opencontainers.image.title="board-db" \
      org.opencontainers.image.description="3-tier 미니 게시판 PostgreSQL DB" \
      org.opencontainers.image.version="1.1.0" \
      org.opencontainers.image.created="2026-08-21"

ENV PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
    LANG=en_US.utf8 \
    PG_MAJOR=17 \
    PG_VERSION=17.11 \
    PGDATA=/var/lib/postgresql/data

COPY --from=sanitized / /

USER 70:70

EXPOSE 5432
VOLUME ["/var/lib/postgresql/data"]

HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=10 \
    CMD pg_isready -U "$POSTGRES_USER" -d "$POSTGRES_DB" || exit 1

ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["postgres"]
STOPSIGNAL SIGINT
