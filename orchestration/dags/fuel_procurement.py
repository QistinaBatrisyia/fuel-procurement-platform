"""Load all sources, then build and test the warehouse with dbt."""
from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG

from run_log import on_failure, on_retry, on_success

PROJECT = "/opt/project"
BIN = "/home/airflow/project-venv/bin"

with DAG(
    dag_id="fuel_procurement",
    description="Load all sources, then build and test the warehouse",
    schedule="0 7 * * *",  # every day at 7 am, Malaysian time
    start_date=pendulum.datetime(2026, 12, 1, tz="Asia/Kuala_Lumpur"),
    catchup=False,  # do not run all the days we missed
    max_active_runs=1,  # never two runs at the same time
    default_args={
        "retries": 2,
        "retry_delay": timedelta(minutes=1),
        "execution_timeout": timedelta(minutes=15),
        "on_success_callback": on_success,
        "on_retry_callback": on_retry,
        "on_failure_callback": on_failure,
    },
) as dag:
    load_source_db = BashOperator(
        task_id="load_source_db",
        bash_command=f"{BIN}/python ingestion/load_source_db.py",
        cwd=PROJECT,
    )
    load_excel = BashOperator(
        task_id="load_excel",
        bash_command=f"{BIN}/python ingestion/load_excel.py",
        cwd=PROJECT,
    )
    load_fuel_prices = BashOperator(
        task_id="load_fuel_prices",
        bash_command=f"{BIN}/python ingestion/load_fuel_api.py",
        cwd=PROJECT,
    )
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=(
            f"{BIN}/dbt build --project-dir transform "
            "--profiles-dir transform --target-path /tmp/dbt/target "
            "--log-path /tmp/dbt/logs"
        ),
        cwd=PROJECT,
        retries=0,  # a failed data test will not fix itself by waiting
    )

    # The three loads can run side by side. dbt waits for all of them.
    [load_source_db, load_excel, load_fuel_prices] >> dbt_build
