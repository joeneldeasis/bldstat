# Linux build and comparison environment: Blood, Clang, musl, and the original tools.
# Build it with scripts/linux-image.sh, which supplies the `archive` context.
FROM ubuntu:24.04
RUN apt-get update \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
        ca-certificates clang-18 lld-18 coreutils curl file git jq libc6-dev man-db musl-dev musl-tools \
        procps python3 sysstat vnstat \
    && rm -rf /var/lib/apt/lists/* \
    && ln -s /usr/bin/clang-18 /usr/local/bin/clang
COPY install-blood.sh blood.sha256 /tmp/blood/
RUN --mount=type=bind,from=archive,target=/archive \
    BLOOD_ARCHIVE="$(echo /archive/blood-*-linux-*.tar.gz)" /tmp/blood/install-blood.sh /opt/blood
ENV PATH="/opt/blood:${PATH}"
WORKDIR /src
