FROM python:3.11-slim
WORKDIR /app
RUN pip install flask boto3
COPY . .
CMD ["python", "main.py"]