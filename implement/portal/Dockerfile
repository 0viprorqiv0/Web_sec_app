FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir -r requirements.txt -c requirements.lock && pip check && useradd -u 10001 portal
COPY app.py .
COPY campus campus
COPY templates templates
COPY static static
COPY start.sh .
CMD ["sh", "start.sh"]
