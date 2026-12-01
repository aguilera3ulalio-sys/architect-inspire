# Container image for the API. The same image will be deployed to Azure Container Apps
# later, so "works on my machine" also means "works in production".

# slim = Debian with only the essentials, a much smaller image than the full Python one.
FROM python:3.12-slim

# All following commands run inside /app in the container.
WORKDIR /app

# Copy the project definition and source code, then install the app and its
# dependencies. --no-cache-dir keeps pip's download cache out of the image.
COPY pyproject.toml ./
COPY app ./app
RUN pip install --no-cache-dir .

# Document the port uvicorn listens on (docker-compose maps it to the host).
EXPOSE 8000

# 0.0.0.0 makes uvicorn listen on all interfaces; with the default 127.0.0.1 it
# would only be reachable from inside the container itself.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
