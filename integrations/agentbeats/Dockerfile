FROM python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3 AS runtime
WORKDIR /grader
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN python -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: --require-hashes --no-deps -r requirements.txt \
    && python -m pip check

FROM runtime AS judge
LABEL org.opencontainers.image.title="Workgrade · Changing instructions" \
      org.opencontainers.image.version="1.0.0" \
      org.opencontainers.image.source="https://github.com/WorkgradeAI/workgrade-benchmarks" \
      org.opencontainers.image.url="https://workgrade.org/research/" \
      org.opencontainers.image.vendor="Utlyze"
COPY judge.py scoring.py prompts.jsonl LICENSE NOTICE.md ./
USER 65532:65532
EXPOSE 9009
CMD ["python", "judge.py", "--host", "0.0.0.0"]
