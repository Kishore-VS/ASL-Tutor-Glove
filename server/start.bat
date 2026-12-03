@echo off
echo =========================================
echo  Uno Q Sensor Dashboard — Quick Start
echo =========================================
echo.

REM Install dependencies if not already installed
pip install -r requirements.txt --quiet

echo Starting server...
echo Open your browser at:  http://localhost:5000
echo Press Ctrl+C to stop.
echo.
python app.py
pause
