# Bulk TikTok, Instagram Reels, YouTube & Facebook video ad creative breakdown CLI.
# Extracts hooks, scripts, transcripts, pacing metrics, and scene-by-scene storyboards (CSV, Markdown, JSON).
FROM python:3.12-slim

RUN useradd -m -u 1000 user && mkdir /work && chown user /work
COPY dist/*.whl /tmp/
RUN pip install --no-cache-dir /tmp/*.whl && rm /tmp/*.whl

USER user
WORKDIR /work
ENTRYPOINT ["video-ad-breakdown"]
CMD ["--help"]
