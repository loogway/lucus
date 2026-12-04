@echo off
rem Lance l'application Etudes dans le navigateur, sans fenetre de terminal.
cd /d "%~dp0plateforme"
python -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>nul
if errorlevel 1 (
  echo.
  echo  Il faut Python 3.11 ou plus recent : https://www.python.org/downloads/
  echo  Pendant l'installation, coche "Add python.exe to PATH", puis relance ce fichier.
  echo.
  pause
  exit /b 1
)
start "" pythonw "%~dp0plateforme\app.py"
