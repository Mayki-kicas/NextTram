# NextTram - Affichage des horaires de tram

Interface web pour afficher les prochains passages du tram à Saint-Jean-de-Védas Centre, optimisée pour Raspberry Pi avec écran 7".

## 🚀 Fonctionnalités

- ✅ Affichage des prochains trams vers Notre-Dame de Sablassou
- ✅ Rafraîchissement automatique toutes les 30 secondes
- ✅ Interface stylée optimisée pour écran tactile 7"
- ✅ Temps réel via GTFS-RT de TAM Montpellier
- ✅ Alertes visuelles pour les trams imminents
- ✅ Mode kiosk pour Raspberry Pi

## 📦 Installation

### Sur votre ordinateur (test)

```bash
# Installer Flask
pip3 install flask requests gtfs-realtime-bindings

# Lancer le serveur
python3 app.py

# Ouvrir dans le navigateur
# http://localhost:5000
```

### Sur Raspberry Pi

```bash
# 1. Copier les fichiers sur le Pi
scp -r NextTram/ pi@raspberrypi.local:/home/pi/

# 2. Se connecter au Pi
ssh pi@raspberrypi.local

# 3. Installer les dépendances
cd /home/pi/NextTram
sudo apt-get update
sudo apt-get install -y python3-pip chromium-browser
pip3 install flask requests gtfs-realtime-bindings

# 4. Rendre le script exécutable
chmod +x start.sh

# 5. Configurer le démarrage automatique
mkdir -p ~/.config/lxsession/LXDE-pi
nano ~/.config/lxsession/LXDE-pi/autostart

# Ajouter cette ligne :
@/home/pi/NextTram/start.sh

# 6. Redémarrer
sudo reboot
```

## 🎨 Personnalisation

### Changer la fréquence de rafraîchissement

Dans `templates/index.html`, ligne 235 :
```javascript
const REFRESH_INTERVAL = 30000; // 30 secondes (30000ms)
```

### Modifier le nombre de trams affichés

Dans `app.py`, ligne 118 :
```python
return unique_trams[:10]  # Afficher 10 trams
```

### Changer les couleurs

Dans `templates/index.html`, modifier le gradient de fond (ligne 21) :
```css
background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
```

## 🔧 Désactiver l'économiseur d'écran (Raspberry Pi)

```bash
# Éditer la config LXDE
nano ~/.config/lxsession/LXDE-pi/autostart

# Ajouter ces lignes :
@xset s off
@xset -dpms
@xset s noblank
```

## 📱 Accès réseau local

Une fois lancé sur le Raspberry Pi, l'interface est accessible depuis n'importe quel appareil sur le même réseau :

```
http://[IP-DU-RASPBERRY-PI]:5000
```

Pour trouver l'IP :
```bash
hostname -I
```

## 🛠️ Scripts disponibles

- `tram_sjv.py` - Version ligne de commande
- `app.py` - Serveur web Flask
- `start.sh` - Script de démarrage automatique pour Raspberry Pi

## 📊 Architecture

```
NextTram/
├── app.py                 # Serveur Flask + API
├── tram_sjv.py           # Script CLI
├── start.sh              # Démarrage auto Raspberry Pi
├── templates/
│   └── index.html        # Interface web
└── README.md
```

## 🔄 API Endpoints

### GET `/`
Interface web principale

### GET `/api/trams`
Retourne les horaires en JSON
```json
{
  "success": true,
  "trams": [
    {
      "arrival": "17:28",
      "minutes": 12,
      "route": "2",
      "destination": "ND DE SABLASSOU"
    }
  ],
  "updated_at": "17:16:23"
}
```

## 📝 Notes

- Les données sont fournies par TAM Montpellier (GTFS-RT)
- Cache intelligent pour réduire les requêtes réseau
- Optimisé pour écran 800x480 (7 pouces)
- Compatible avec tous les navigateurs modernes
