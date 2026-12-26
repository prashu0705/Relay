FROM python:3.13-slim
WORKDIR /app
COPY *.py brands.json index.html ./
RUN mkdir /data && chown 65534 /data
USER 65534
ENV HOST=0.0.0.0 PORT=8080 DB=/data/rescue.db PYTHONUNBUFFERED=1
EXPOSE 8080
CMD ["python","app.py"]
