FROM apache/airflow:3.4.0

# dbt-core is pinned: dbt-postgres allows pre-releases, so pip would pick a dbt-core beta.
# dbt gets its own virtualenv so its pinned dependencies never fight Airflow's.
# Only the `dbt` command is put on PATH (not the venv's python).
USER root
RUN python -m venv /opt/dbt-venv \
 && /opt/dbt-venv/bin/pip install --no-cache-dir "dbt-postgres==1.11.0" "dbt-core==1.12.8" \
 && ln -s /opt/dbt-venv/bin/dbt /usr/local/bin/dbt
USER airflow
