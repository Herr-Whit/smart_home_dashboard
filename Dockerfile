# 1. Use a small, official Python base image
FROM python:3.11-slim

# 2. Prevent Python from writing .pyc files & enable unbuffered logs
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 3. Set working directory
WORKDIR /app

# 4. Install dependencies first (better layer caching)
COPY . .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Expose the port your app runs on
EXPOSE 8000

# 6. Run the web server
CMD ["python", "-m", "src.server.server"]
