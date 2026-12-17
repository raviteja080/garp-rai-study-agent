FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt pyproject.toml README.md ./
COPY src ./src
COPY materials ./materials

RUN pip install --no-cache-dir -r requirements.txt && pip install --no-cache-dir --no-deps .

EXPOSE 8000
ENV HOST=0.0.0.0 PORT=8000
CMD ["python", "-m", "garp_rai_agent.web"]
