# 파일명: web/Dockerfile
# 코드 내용: 정적 Web 자산을 별도 단계에서 준비하고 비루트 Nginx 이미지를 생성한다.

# syntax=docker/dockerfile:1.7
FROM alpine:3.24.1 AS content

WORKDIR /site
COPY index.html .


FROM nginx:1.31.4-alpine3.24 AS runtime

LABEL org.opencontainers.image.title="board-web" \
      org.opencontainers.image.description="3-tier 미니 게시판 Nginx Web" \
      org.opencontainers.image.version="1.1.0" \
      org.opencontainers.image.created="2026-08-21"

RUN rm -f /etc/nginx/conf.d/default.conf

COPY nginx.conf /etc/nginx/nginx.conf
COPY --from=content /site/index.html /usr/share/nginx/html/index.html

# 1024보다 큰 8080 포트를 사용하므로 추가 capability 없이 실행할 수 있다.
USER 101:101

EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=5 \
    CMD wget -q -O - http://127.0.0.1:8080/health || exit 1

# 기본 entrypoint의 설정 파일 수정 작업을 생략해 read-only 루트 파일시스템과 호환한다.
ENTRYPOINT []
CMD ["nginx", "-g", "daemon off;"]
