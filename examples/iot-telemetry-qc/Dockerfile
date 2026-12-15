FROM python:3.12-slim
WORKDIR /app
COPY . /app
RUN useradd -u 10001 -m appuser && chown -R appuser:appuser /app
USER 10001
ENV PORT=8400
EXPOSE 8400
CMD ["python", "app.py"]
