FROM python:3.12-slim

LABEL org.opencontainers.image.title="Lashary FBMarketSuite"
LABEL org.opencontainers.image.description="Open-source Marketplace automation sidecar & CLI by LASHARY SOFTWARES (Abdul Mueed Lashary)"
LABEL org.opencontainers.image.source="https://github.com/abdulmueedlashary-svg/Lashary_FBMarketSuite"
LABEL org.opencontainers.image.licenses="MIT"

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY src/ ./src/

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir .

ENV APP_ENV=DEVELOPMENT

ENTRYPOINT ["fbmarketsuite"]
