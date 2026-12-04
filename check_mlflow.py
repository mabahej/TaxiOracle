"""Inspect the exact SQLite database used by train.py, without modifying it."""
from pathlib import Path
import sqlite3

from src.config import PROJECT_ROOT

DB = PROJECT_ROOT / "mlflow.db"
print(f"Taxi Oracle MLflow database: {DB}")
if not DB.is_file():
    raise SystemExit(
        "No mlflow.db here. Check that you are using the TaxiOracle_Spark "
        "folder where train.py ran successfully."
    )

with sqlite3.connect(str(DB)) as conn:
    tables = {row[0] for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    if "experiments" not in tables:
        raise SystemExit("This SQLite file does not have MLflow experiment tables.")
    experiments = list(conn.execute("SELECT experiment_id, name FROM experiments ORDER BY name"))
    if not experiments:
        raise SystemExit("No experiments found. Verify which tracking URI training used.")
    print("\nExperiments and run counts:")
    for exp_id, name in experiments:
        n = conn.execute("SELECT COUNT(*) FROM runs WHERE experiment_id = ?", (exp_id,)).fetchone()[0] if "runs" in tables else 0
        print(f"  {name}: {n} run(s) [experiment_id={exp_id}]")

print("\nMatching MLflow backend URI:")
print("sqlite:///" + DB.as_posix())
print("\nUse a separate terminal to launch MLflow with this URI and open its Model training tab.")
