@echo off
cd /d "%~dp0"
docker-compose up -d mongo
docker-compose up -d redis prometheus jaeger otel-collector
docker-compose up -d auth-api products-api frontend
python "test\warmup_after_up.py"
if errorlevel 1 (
  echo Warmup finalizou com alertas. Verifique logs e o Jaeger.
) else (
  echo Ambiente pronto e aquecido para tracing.
)

