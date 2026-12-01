FROM alpine:3.20
RUN apk add --no-cache restic postgresql16-client tzdata
COPY entrypoint.sh backup.sh restore-test.sh /
RUN chmod +x /entrypoint.sh /backup.sh /restore-test.sh
ENTRYPOINT ["/entrypoint.sh"]
