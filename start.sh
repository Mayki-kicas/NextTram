#!/bin/bash
# Script de démarrage automatique pour Raspberry Pi

# Attendre que le réseau soit disponible
sleep 10

# Aller dans le répertoire du projet
cd /home/pi/NextTram

# Activer l'environnement virtuel si nécessaire
# source venv/bin/activate

# Lancer le serveur Flask
python3 app.py &

# Attendre que le serveur démarre
sleep 5

# Ouvrir Chromium en mode kiosk (plein écran)
DISPLAY=:0 chromium-browser \
    --kiosk \
    --noerrdialogs \
    --disable-infobars \
    --no-first-run \
    --fast \
    --fast-start \
    --disable-translate \
    --disable-features=TranslateUI \
    --disk-cache-dir=/dev/null \
    --password-store=basic \
    http://localhost:5000
