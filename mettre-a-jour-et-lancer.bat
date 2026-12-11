@echo off
REM ======================================================================
REM  Calendrier citoyen : mise à jour des données puis lancement du site.
REM
REM  Double-cliquez sur ce fichier. Il va :
REM    1. télécharger les dernières données de l'Assemblée nationale, du Sénat et de l'Élysée ;
REM    2. les transformer pour le site ;
REM    3. démarrer un petit serveur local et ouvrir le site dans le navigateur.
REM
REM  Pour arrêter le site : fermez cette fenêtre.
REM ======================================================================

REM Affichage correct des accents dans la fenêtre.
chcp 65001 >nul
set PYTHONIOENCODING=utf-8

REM On se place dans le dossier du projet (celui de ce fichier).
cd /d "%~dp0"

echo.
echo === 1/3 Téléchargement des données (Assemblée nationale, Sénat, Élysée) ===
python scripts\recuperer_donnees.py
if errorlevel 1 (
    echo.
    echo [Attention] Le téléchargement a échoué : on continue avec les données précédentes.
)

echo.
echo === 2/3 Transformation des données pour le site ===
python scripts\transformer_donnees.py
if errorlevel 1 (
    echo.
    echo [Attention] La transformation a échoué : on continue avec les données précédentes.
)

REM Sans aucune donnée, le site ne peut rien afficher : on s'arrête.
if not exist "site\donnees\meta.json" (
    echo.
    echo [Erreur] Aucune donnée disponible. Vérifiez votre connexion internet et réessayez.
    pause
    exit /b 1
)

echo.
echo === 3/3 Lancement du site ===
echo Le site va s'ouvrir dans votre navigateur : http://localhost:8000
echo Pour arrêter le site, fermez cette fenêtre.
echo.

REM Ouvre le navigateur 2 secondes plus tard, le temps que le serveur démarre.
start "" /b cmd /c "timeout /t 2 /nobreak >nul & start "" http://localhost:8000"

REM Démarre le serveur (il tourne tant que la fenêtre reste ouverte).
python -m http.server 8000 --directory site
if errorlevel 1 (
    echo.
    echo [Erreur] Le serveur n'a pas pu démarrer. Le site est peut-être déjà ouvert
    echo dans une autre fenêtre : essayez http://localhost:8000 dans votre navigateur.
    pause
)
