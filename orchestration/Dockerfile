FROM apache/airflow:3.4.1

# Our own packages live in their own space, so dbt and Airflow cannot clash
COPY requirements.txt /tmp/requirements.txt
RUN python -m venv /home/airflow/project-venv \
    && PIP_USER=false /home/airflow/project-venv/bin/pip install \
        --no-cache-dir -r /tmp/requirements.txt
