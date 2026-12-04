# Launch the MLflow UI against the *same absolute database* as train.py.
$ErrorActionPreference = "Stop"
$project = Split-Path -Parent $MyInvocation.MyCommand.Path
$db = Join-Path $project "mlflow.db"
if (-not (Test-Path -LiteralPath $db)) {
    Write-Error "No MLflow database at $db. Check the project folder."
    exit 1
}
$uri = "sqlite:///" + ($db -replace '\\', '/')
Write-Host "MLflow tracking database: $db"
Write-Host "Open http://127.0.0.1:5001 and switch to 'Model training' > Experiments"
python -m mlflow server --backend-store-uri $uri --host 127.0.0.1 --port 5001
