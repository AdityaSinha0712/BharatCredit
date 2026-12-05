FROM python:3.11-slim

# Verified Debian Bookworm WeasyPrint + Pango/HarfBuzz + Noto font packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 \
    libffi-dev libjpeg-dev libopenjp2-7-dev fontconfig fonts-noto-core \
    && rm -rf /var/lib/apt/lists/*

# Bundle Google NotoSansKannada-Regular.ttf & Bold.ttf directly inside container
COPY backend/assets/fonts /usr/share/fonts/truetype/noto-kannada
RUN fc-cache -fv

WORKDIR /app

# Use requirements.txt during active dev; build with --build-arg REQ_FILE=requirements.lock at T4.1 Freeze
ARG REQ_FILE=requirements.txt
COPY ${REQ_FILE} ./requirements_install.txt
RUN pip install --no-cache-dir -r requirements_install.txt

COPY backend/ ./backend/
COPY frontend/ ./frontend/
COPY data/ ./data/
COPY citations/ ./citations/
COPY lyzr/sample_traces/ ./lyzr/sample_traces/

EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
