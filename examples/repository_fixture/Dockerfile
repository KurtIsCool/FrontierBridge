# Development image. Record the resolved base digest before research-grade runs.
ARG PYTHON_IMAGE=python:3.11-slim
FROM ${PYTHON_IMAGE}
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
COPY target/ /opt/frontierbridge/target/
COPY verifier/ /opt/frontierbridge/verifier/
COPY verifier/verify /opt/frontierbridge/verify
RUN chmod 0555 /opt/frontierbridge/verify && chmod -R a-w /opt/frontierbridge/target /opt/frontierbridge/verifier
USER 65532:65532
ENTRYPOINT ["/opt/frontierbridge/verify"]
