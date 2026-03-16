@echo off
cd /d "%~dp0"

echo ============================================================
echo  Unit tests - auth-api
echo ============================================================
cd auth-api
pip install -r requirements.txt -r requirements-test.txt -q
pytest tests/ -v --tb=short
set AUTH_EXIT=%ERRORLEVEL%
cd ..

echo.
echo ============================================================
echo  Unit tests - products-api
echo ============================================================
cd products-api
pip install -r requirements.txt -r requirements-test.txt -q
pytest tests/ -v --tb=short
set PRODUCTS_EXIT=%ERRORLEVEL%
cd ..

echo.
echo ============================================================
echo  Integration tests (requires Docker - run up.bat first)
echo ============================================================
cd test
pip install -r requirements.txt -q
pytest test_seed_data.py test_auth_api_login.py test_products_api.py -v --tb=short
set INTEGRATION_EXIT=%ERRORLEVEL%
cd ..

echo.
echo ============================================================
echo  Results
echo ============================================================
if %AUTH_EXIT%==0 (echo  auth-api unit tests:      PASSED) else (echo  auth-api unit tests:      FAILED)
if %PRODUCTS_EXIT%==0 (echo  products-api unit tests:  PASSED) else (echo  products-api unit tests:  FAILED)
if %INTEGRATION_EXIT%==0 (echo  integration tests:        PASSED) else (echo  integration tests:        FAILED)

if %AUTH_EXIT%==0 if %PRODUCTS_EXIT%==0 if %INTEGRATION_EXIT%==0 (
    echo.
    echo  All tests passed.
    exit /b 0
) else (
    echo.
    echo  One or more test suites failed.
    exit /b 1
)
