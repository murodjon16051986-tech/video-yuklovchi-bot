FROM python:3.13-slim
# ffmpeg: merging video+audio, MP3, song clips. deno: required by yt-dlp for YouTube.
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=denoland/deno:bin /deno /usr/local/bin/deno
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -U -r requirements.txt
COPY . .
CMD ["python", "main.py"]
