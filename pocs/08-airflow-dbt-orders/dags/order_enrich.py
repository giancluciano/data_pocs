from datetime import datetime, timedelta, timezone                                                               

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

with DAG(
    dag_id="order_enrich",
    schedule="*/15 * * * *",
    start_date=datetime(2026, 12, 1, tzinfo=timezone.utc),
    catchup=False,
    max_active_runs=1,
    default_args={"execution_timeout": timedelta(minutes=10), "retries": 1, "retry_delay": timedelta(minutes=2)}
) as dag:
    dbt_run = BashOperator(task_id="dbt_run", bash_command="dbt run")
    dbt_test = BashOperator(task_id="dbt_test", bash_command="dbt test")
    dbt_run >> dbt_test