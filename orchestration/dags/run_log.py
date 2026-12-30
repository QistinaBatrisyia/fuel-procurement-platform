"""Record every task in a run log, and send an alert when one fails."""
import json
import os
from datetime import datetime, timezone
from urllib.request import Request, urlopen

import psycopg2


def save(context, status):
    """Add one row to ops.run_log in the warehouse."""
    task = context["ti"]
    ended_at = datetime.now(timezone.utc)
    error = context.get("exception")
    connection = psycopg2.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname="warehouse",
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )
    try:
        with connection, connection.cursor() as cur:
            # Wait in line, because three tasks can finish at the same time
            cur.execute("SELECT pg_advisory_xact_lock(20261231)")
            cur.execute("CREATE SCHEMA IF NOT EXISTS ops")
            cur.execute(
                "CREATE TABLE IF NOT EXISTS ops.run_log ("
                "run_id TEXT, task_id TEXT, status TEXT, attempt INTEGER, "
                "started_at TIMESTAMPTZ, ended_at TIMESTAMPTZ, "
                "seconds NUMERIC(10, 1), error TEXT)"
            )
            cur.execute(
                "INSERT INTO ops.run_log VALUES "
                "(%s, %s, %s, %s, %s, %s, %s, %s)",
                (task.run_id, task.task_id, status, task.try_number,
                 task.start_date, ended_at,
                 (ended_at - task.start_date).total_seconds(),
                 str(error)[:500] if error else None),
            )
    finally:
        connection.close()


def send_alert(text):
    """Send a Telegram message, if Telegram has been set up in .env."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        print("Alert not sent: Telegram is not set up")
        return
    request = Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps({"chat_id": chat_id, "text": text}).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        urlopen(request, timeout=15).close()
        print("Alert sent")
    except Exception as error:
        # Only the type, because the full error could show the token
        print(f"Alert not sent: {type(error).__name__}")


def on_success(context):
    save(context, "success")


def on_retry(context):
    save(context, "will retry")


def on_failure(context):
    """Runs only after the last retry has failed."""
    task = context["ti"]
    send_alert(
        "Fuel procurement pipeline FAILED\n"
        f"Task: {task.task_id}\n"
        f"Attempts: {task.try_number}\n"
        "Open Airflow, click the red task and read its log."
    )
    save(context, "failed")
