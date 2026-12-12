@echo off
chcp 65001 >nul
rem Lance le Vocabulaire dans Google Chrome (double-clic depuis l'Explorateur Windows).
rem Un petit serveur local (http://localhost) permet à Chrome de retenir l'accès au micro et les réglages.

cd /d "%~dp0"
set PORT=8766
set URL=http://localhost:%PORT%/vocabulaire.html

where py >nul 2>nul
if %errorlevel%==0 (
  start "Serveur Vocabulaire - fermer pour arreter" /min py serveur.py %PORT%
  goto open
)
where python >nul 2>nul
if %errorlevel%==0 (
  start "Serveur Vocabulaire - fermer pour arreter" /min python serveur.py %PORT%
  goto open
)
echo Python introuvable : ouverture directe du fichier (le micro sera redemande a chaque fois).
set URL=%~dp0vocabulaire.html

:open
timeout /t 2 /nobreak >nul
start "" chrome "%URL%"
if errorlevel 1 start "" "%URL%"
