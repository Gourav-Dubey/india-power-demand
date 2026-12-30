# Usage: source airflow_env.sh
export PROJECT_DIR=$HOME/india-power-demand
export PYTHONPATH=$PROJECT_DIR
export WAREHOUSE_DSN=postgresql://power:power@localhost:5434/power

export AIRFLOW_HOME=$HOME/airflow
export AIRFLOW__CORE__DAGS_FOLDER=$PROJECT_DIR/dags
export AIRFLOW__CORE__LOAD_EXAMPLES=False
# keep memory use low on a small laptop
export AIRFLOW__CORE__PARALLELISM=2
export AIRFLOW__API__WORKERS=1
export AIRFLOW__DAG_PROCESSOR__PARSING_PROCESSES=1

export PATH=$HOME/airflow-venv/bin:$PATH