# Stop on error
$ErrorActionPreference = "Stop"

# Go to repo root
Set-Location "C:\Users\Hareesh\Desktop\Data_set_gen\neurova-data-factory"

# Activate virtual environment
.\.venv\Scripts\Activate.ps1

# Ensure Python can see src/
$env:PYTHONPATH = "src"

# Run nightly jobs
python -m neurova_factory.cli auto-micro
python -m neurova_factory.cli micro-run
python -m neurova_factory.cli micro-bench
