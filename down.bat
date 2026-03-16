@echo off
cd /d "%~dp0"
docker-compose down -v --rmi all --remove-orphans
for /f "tokens=1" %%i in ('docker volume ls -qf "name=request-tracing"') do docker volume rm -f %%i
for /f "tokens=1" %%i in ('docker network ls -qf "name=request-tracing"') do docker network rm %%i
