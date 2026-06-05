# Tester un firmware ESPHome dans Wokwi

## Wokwi, c'est quoi ?

Simulateur web ESP32 gratuit. Tu câbles des composants virtuels (DHT22, BH1750, potentiomètre…)
et tu charges un firmware `.bin`. L'ESP32 simulé se comporte comme le vrai :
WiFi fictif, MQTT réel si tu utilises le gateway, GPIO émulés.

Idéal pour valider la logique du YAML avant d'avoir le matériel physique.

---

## Étape 1 — Compiler le firmware dans ESPHome

1. Lancer le stack : `docker compose --profile firmware up -d` (depuis `dev/`)
2. Ouvrir **http://localhost:6052** → entrer `admin / Esphome2026!`
3. Cliquer sur `zone1-c-jean-lyon`
4. Cliquer **Install** → **Manual download** → **Modern format (.bin)**
5. Télécharger le fichier `zone1-c-jean-lyon.factory.bin`

> Si ESPHome affiche des erreurs de compilation, consulter les logs dans l'UI.
> Les erreurs les plus fréquentes : secret manquant, pin invalide pour le board choisi.

---

## Étape 2 — Créer le projet dans Wokwi

1. Aller sur **https://wokwi.com**
2. Créer un nouveau projet → choisir **ESP32**
3. Dans l'éditeur de schéma, ajouter les composants :

| Composant | Broche ESP32 | Simule |
|---|---|---|
| DHT22 | GPIO4 | Température + humidité air |
| BH1750 | SDA=GPIO21, SCL=GPIO22 | Luminosité |
| Potentiomètre | GPIO34 | Capteur sol capacitif (tension variable) |
| LED + résistance | GPIO5 | Relais pompe |
| LED + résistance | GPIO18 | Ventilation PWM |

4. Connecter les pins selon le tableau (drag & drop dans Wokwi)

---

## Étape 3 — Charger le firmware

Dans Wokwi, cliquer sur le bouton **"Upload firmware"** (icône disquette) ou
drag-and-drop le fichier `.factory.bin` sur la zone ESP32.

Démarrer la simulation → observer les logs dans le terminal série Wokwi.

---

## Étape 4 — Connecter Wokwi à ton Mosquitto local

Par défaut, Wokwi tourne dans le cloud et n'accède pas à ton réseau local.
Pour que l'ESP32 simulé se connecte à ton Mosquitto (`localhost:1883`), utiliser
le **Wokwi VS Code Extension** :

1. Installer l'extension **Wokwi** dans VS Code
2. Se connecter avec un compte Wokwi (gratuit)
3. Dans VS Code, ouvrir la palette de commandes → **Wokwi: Start Simulator**
4. L'extension crée un tunnel entre la simulation et ton réseau local
5. L'ESP32 simulé peut alors joindre `192.168.1.42:1883` (l'IP dans `secrets.yaml`)

Documentation officielle : https://docs.wokwi.com/vscode

---

## Vérifications attendues

Une fois la simulation démarrée et connectée :

- **Logs Wokwi** : `Connected to MQTT broker 192.168.1.42`
- **MQTT Explorer** (ou `mosquitto_sub`) : les topics se mettent à jour

```
serres/c-jean/lyon/serre1/zone1/status              → online
serres/c-jean/lyon/serre1/zone1/air/temperature     → 22.5
serres/c-jean/lyon/serre1/zone1/air/humidite        → 65.0
serres/c-jean/lyon/serre1/zone1/lumiere/lux         → 3400
serres/c-jean/lyon/serre1/zone1/sol/humidite        → 42.0
```

- **Test actuateur pompe** : publier `ON` sur `serres/c-jean/lyon/serre1/zone1/cmd/pompe`
  → la LED reliée à GPIO5 s'allume dans Wokwi

- **Test ventilation** : publier `75` sur `serres/c-jean/lyon/serre1/zone1/cmd/ventilation`
  → la LED reliée à GPIO18 s'allume à 75% de luminosité (PWM)

- **ThingsBoard** : si le stack `tb` est actif, les données arrivent via le bridge existant
  → http://localhost:9090 → vérifier les device telemetry

---

## Fallback — sans Wokwi

Si Wokwi pose problème (gateway non configuré, compte requis), le simulateur Python
existant publie sur les mêmes topics MQTT avec le même format :

```bash
# Depuis dev/
docker compose --profile sim up -d

# Observer les topics dans un autre terminal
mosquitto_sub -h localhost -t "serres/c-jean/#" -v
```

Le simulateur et le firmware ESPHome sont interchangeables côté broker :
les topics, payloads et la convention sont identiques.
Pour comparer, tu peux lancer les deux en parallèle sur des zones différentes.
