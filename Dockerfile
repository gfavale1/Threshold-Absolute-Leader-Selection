FROM python:3.13.5-slim
ENV PYTHONUNBUFFERED=1 PYTHONHASHSEED=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg
WORKDIR /artifact
COPY requirements.lock pyproject.toml README.md ./
RUN pip install --no-cache-dir -r requirements.lock
COPY . .
RUN pip install --no-deps --no-build-isolation -e .
CMD ["python", "-m", "pytest", "-q"]
