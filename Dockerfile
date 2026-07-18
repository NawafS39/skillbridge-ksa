FROM python:3.11-slim

WORKDIR /app

COPY . .

# Editable install so the running package resolves paths relative to /app
# (a plain install would point skillbridge.config at site-packages instead).
RUN pip install --no-cache-dir -e .

# Bake the sample DB at build time so the container works offline.
RUN python scripts/generate_sample_data.py && python scripts/run_pipeline.py

EXPOSE 8501

CMD ["streamlit", "run", "dashboard/app.py", "--server.address=0.0.0.0"]
