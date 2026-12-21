FROM python:3.12-slim
WORKDIR /lab
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
RUN python run.py && python -m unittest discover -s tests -v
EXPOSE 8000
CMD ["python", "-m", "http.server", "8000"]
