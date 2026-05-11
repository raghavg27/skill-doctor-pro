FROM python:3.11-slim

WORKDIR /app
COPY pyproject.toml .
COPY skill_doctor/ ./skill_doctor/

RUN pip install --no-cache-dir -e ".[dev]"

ENV PYTHONUNBUFFERED=1

ENTRYPOINT ["dr", "ci"]
CMD ["--path", "/github/workspace/${SKILL_DOCTOR_PATH:-skills/}", \
     "--min-score", "${SKILL_DOCTOR_MIN_SCORE:-70}", \
     "--target", "${SKILL_DOCTOR_TARGET:-claude}"]
