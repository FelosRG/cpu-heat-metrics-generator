FROM python:3.14-slim

WORKDIR / script
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY cpu.py .
COPY generate_cpus.py .
COPY run.py .

CMD ["python","-u", "run.py"]