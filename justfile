set windows-shell := ["cmd.exe", "/D", "/C"]

python := env_var_or_default("PYTHON", "python")
release := "v1-initial-20261117-r3"

default:
    @just --list

# Restore and verify the approved model.
restore:
    {{python}} tools/model.py restore

# Start CPU serving.
up project="dice-model" port="23000":
    {{python}} tools/model.py run --project "{{project}}" --port "{{port}}"

cpu project="dice-model" port="23000":
    {{python}} tools/model.py run --project "{{project}}" --port "{{port}}"

# Start NVIDIA/CUDA serving.
cuda project="dice-model" port="23000":
    {{python}} tools/model.py run --cuda --project "{{project}}" --port "{{port}}"

# Check HTTP readiness.
health port="23000":
    curl --include --fail --silent --show-error --max-time 10 "http://127.0.0.1:{{port}}/readyz"

# Submit an image; use image/jpeg for JPEG files.
recognize image port="23000" mime="image/png":
    curl --silent --show-error --include --max-time 45 -X POST "http://127.0.0.1:{{port}}/v1/recognize" -H "Content-Type: {{mime}}" --data-binary "@{{image}}"

status project="dice-model":
    docker compose --project-name "{{project}}" --project-directory . --env-file "runtime/portable/{{project}}/releases/{{release}}.env" -f "releases/{{release}}/deploy/v1/compose.yaml" ps --all

logs project="dice-model":
    docker compose --project-name "{{project}}" --project-directory . --env-file "runtime/portable/{{project}}/releases/{{release}}.env" -f "releases/{{release}}/deploy/v1/compose.yaml" logs --tail 100 api

# Stop services while preserving volumes.
stop project="dice-model":
    docker compose --project-name "{{project}}" --project-directory . --env-file "runtime/portable/{{project}}/releases/{{release}}.env" -f "releases/{{release}}/deploy/v1/compose.yaml" stop

model-info:
    {{python}} -m json.tool "models/{{release}}/manifest.json"

# Reproducible HTTP load; output is a new directory under runtime/load.
load manifest requests="10" seed="42" concurrency="1" port="24000":
    {{python}} tools/load.py --manifest "{{manifest}}" --requests {{requests}} --seed {{seed}} --concurrency {{concurrency}} --base-url "http://127.0.0.1:{{port}}"

# Current instrumentation over approved model artifacts, CPU by default.
observe project="dice-observability" port="25000":
    {{python}} tools/observe.py run --project "{{project}}" --port "{{port}}"

observe-status project="dice-observability":
    {{python}} tools/observe.py status --project "{{project}}"

observe-logs project="dice-observability":
    {{python}} tools/observe.py logs --project "{{project}}"

observe-stop project="dice-observability":
    {{python}} tools/observe.py stop --project "{{project}}"

# Final monitoring delivery: isolated preparation, offline analysis and dashboard.
monitoring-prepare:
    uv run --project analysis --locked python tools/monitoring.py prepare --config config/monitoring-final.json

monitoring-verify:
    {{python}} tools/collection.py verify --directory docs/evidence/monitoring-final/stage3
    {{python}} tools/analyze.py verify --collection docs/evidence/monitoring-final/stage3 --directory docs/evidence/monitoring-final/stage4

monitoring-load dataset output port="25000":
    {{python}} tools/load.py --manifest "data/monitoring/final-v1/{{dataset}}-load.json" --selection all --dataset-id "{{dataset}}" --output "{{output}}" --requests 100 --seed 42 --concurrency 1 --warmup 1 --timeout 45 --expected-device cpu --base-url "http://127.0.0.1:{{port}}"

monitoring-capture runs output:
    {{python}} tools/collection.py capture --runs "{{runs}}" --logs logs/recognition/dice-observability --output "{{output}}"

monitoring-analyze output:
    {{python}} tools/analyze.py run --collection docs/evidence/monitoring-final/stage3 --output "{{output}}"

monitoring-figures output report date:
    uv run --project analysis --locked python tools/figures.py run --collection docs/evidence/monitoring-final/stage3 --analysis docs/evidence/monitoring-final/stage4 --output "{{output}}" --report "{{report}}" --report-date "{{date}}"

monitoring-dashboard port="8501":
    uv run --project dashboard --locked python -m streamlit run dashboard/monitoring.py --server.address 127.0.0.1 --server.port {{port}} --browser.gatherUsageStats false
