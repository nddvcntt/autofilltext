FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py staging/
COPY templates staging/templates/
COPY static staging/static/
RUN chmod -R a+rX /srv/staging
USER 65534:65534
EXPOSE 8100
CMD ["uvicorn","staging.app:create_app","--factory","--host","0.0.0.0","--port","8100","--no-access-log","--no-server-header"]
