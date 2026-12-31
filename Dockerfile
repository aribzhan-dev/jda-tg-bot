FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt
COPY bot.py advice.py gemini_help.py settings.py storage.py survey.py local_db.py ./
COPY migrations ./migrations
USER 65534:65534
CMD ["python", "bot.py"]
