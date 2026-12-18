# AjaxOS server image - for Azure App Service, Azure Container Apps, or any Docker host.
# ELI5: a sealed box with Python and AjaxOS inside. IT runs the box; nobody installs Python.
#   docker build -t ajaxos .
#   docker run -p 8000:8000 -e AJAXOS_SECRET_KEY=change-me ajaxos
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    AJAXOS_HOST=0.0.0.0 AJAXOS_PORT=8000 AJAXOS_DATABASE_URL=sqlite:////data/ajaxos.db
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ajaxos ./ajaxos
RUN useradd --create-home --uid 1000 ajaxos && mkdir -p /data && chown ajaxos /data
USER ajaxos
EXPOSE 8000
CMD ["python", "-m", "ajaxos", "--no-browser"]
