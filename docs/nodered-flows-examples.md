# Node-RED — Flows d'exemple

Trois flows à importer dans Node-RED (Menu ☰ → **Import** → coller le JSON → **Import**).
Après import, cliquer **Deploy** (bouton rouge, haut droite) pour activer.

> Chaque JSON contient le nœud de configuration du broker Mosquitto.
> Si vous importez plusieurs flows, le broker est créé une seule fois (même ID `broker_mosquitto`).

---

## Flow 1 — Irrigation automatique (Lyon / serre1 / zone1)

**Logique :** écoute l'humidité sol. Quand elle passe sous 35 % ET qu'il ne s'est pas écoulé
moins d'une heure depuis le dernier arrosage → pompe ON pendant 30 s → pompe OFF.

```
[mqtt in: sol/humidite]
        │
[function: seuil + cooldown 1h]   ← stocke lastWatered en contexte de nœud
        │ (passe si hum < 35 et cooldown ok)
[trigger: envoie "ON", attend 30s, envoie "OFF"]
        │
[mqtt out: cmd/pompe]
```

### JSON à importer

```json
[
  {
    "id": "tab_flow1",
    "type": "tab",
    "label": "Flow 1 — Irrigation Lyon Zone1",
    "disabled": false,
    "info": "Irrigation auto quand humidité sol < 35%, cooldown 1h"
  },
  {
    "id": "broker_mosquitto",
    "type": "mqtt-broker",
    "name": "Mosquitto Serre",
    "broker": "mosquitto",
    "port": "1883",
    "clientid": "nodered-serre",
    "autoConnect": true,
    "usetls": false,
    "protocolVersion": "4",
    "keepalive": "60",
    "cleansession": true,
    "birthTopic": "",
    "birthQos": "0",
    "birthRetain": "false",
    "birthPayload": "",
    "closeTopic": "",
    "closeQos": "0",
    "closeRetain": "false",
    "closePayload": "",
    "willTopic": "",
    "willQos": "0",
    "willRetain": "false",
    "willPayload": ""
  },
  {
    "id": "n1_mqtt_sol",
    "type": "mqtt in",
    "z": "tab_flow1",
    "name": "Humidité sol zone1",
    "topic": "serres/lyon/serre1/zone1/sol/humidite",
    "qos": "0",
    "datatype": "auto",
    "broker": "broker_mosquitto",
    "nl": false,
    "rap": false,
    "rh": 0,
    "inputs": 0,
    "x": 180,
    "y": 120,
    "wires": [["n1_fn_irrigation"]]
  },
  {
    "id": "n1_fn_irrigation",
    "type": "function",
    "z": "tab_flow1",
    "name": "Seuil 35% + cooldown 1h",
    "func": "const hum = parseFloat(msg.payload);\nconst lastWatered = context.get('lastWatered') || 0;\nconst ONE_HOUR_MS = 3600 * 1000;\n\nif (hum < 35 && (Date.now() - lastWatered) > ONE_HOUR_MS) {\n    context.set('lastWatered', Date.now());\n    node.warn('Irrigation déclenchée — humidité sol : ' + hum.toFixed(1) + '%');\n    return msg;\n}\nreturn null;",
    "outputs": 1,
    "noerr": 0,
    "initialize": "",
    "finalize": "",
    "libs": [],
    "x": 420,
    "y": 120,
    "wires": [["n1_trigger_pompe"]]
  },
  {
    "id": "n1_trigger_pompe",
    "type": "trigger",
    "z": "tab_flow1",
    "name": "ON → 30 s → OFF",
    "op1": "ON",
    "op2": "OFF",
    "op1type": "str",
    "op2type": "str",
    "duration": "30",
    "extend": false,
    "overrideDelay": false,
    "units": "s",
    "reset": "",
    "bytopic": "all",
    "topic": "topic",
    "outputs": 1,
    "x": 640,
    "y": 120,
    "wires": [["n1_mqtt_pompe"]]
  },
  {
    "id": "n1_mqtt_pompe",
    "type": "mqtt out",
    "z": "tab_flow1",
    "name": "cmd/pompe zone1",
    "topic": "serres/lyon/serre1/zone1/cmd/pompe",
    "qos": "0",
    "retain": "false",
    "broker": "broker_mosquitto",
    "x": 860,
    "y": 120,
    "wires": []
  }
]
```

### Adapter à une autre zone

Changer les deux champs `topic` :
- `mqtt in` → `serres/<site>/<serre>/<zone>/sol/humidite`
- `mqtt out` → `serres/<site>/<serre>/<zone>/cmd/pompe`

Changer les IDs `tab_flow1`, `n1_*` pour éviter les conflits si vous importez plusieurs zones.

---

## Flow 2 — Ventilation automatique selon température (Lyon / serre1 / zone1)

**Logique :** interpole la vitesse de ventilation entre 25 °C (0 %) et 32 °C (100 %).
Un rate-limit à 1 message par 30 s évite de saturer l'actionneur.

```
[mqtt in: air/temperature]
        │
[function: calcul % ventilation]
        │   0% si T < 25°C
        │   100% si T > 32°C
        │   interpolation linéaire entre
[delay: rate limit 1 msg / 30 s]
        │
[mqtt out: cmd/ventilation]
```

### JSON à importer

```json
[
  {
    "id": "tab_flow2",
    "type": "tab",
    "label": "Flow 2 — Ventilation Lyon Zone1",
    "disabled": false,
    "info": "Ventilation proportionnelle à la température (25-32°C)"
  },
  {
    "id": "n2_mqtt_temp",
    "type": "mqtt in",
    "z": "tab_flow2",
    "name": "Température air zone1",
    "topic": "serres/lyon/serre1/zone1/air/temperature",
    "qos": "0",
    "datatype": "auto",
    "broker": "broker_mosquitto",
    "nl": false,
    "rap": false,
    "rh": 0,
    "inputs": 0,
    "x": 180,
    "y": 120,
    "wires": [["n2_fn_ventilation"]]
  },
  {
    "id": "n2_fn_ventilation",
    "type": "function",
    "z": "tab_flow2",
    "name": "Calcul % ventilation",
    "func": "const temp = parseFloat(msg.payload);\nlet percent = 0;\n\nif (temp >= 32) {\n    percent = 100;\n} else if (temp > 25) {\n    percent = Math.round((temp - 25) / (32 - 25) * 100);\n}\n\nmsg.payload = String(percent);\nreturn msg;",
    "outputs": 1,
    "noerr": 0,
    "initialize": "",
    "finalize": "",
    "libs": [],
    "x": 400,
    "y": 120,
    "wires": [["n2_rate_limit"]]
  },
  {
    "id": "n2_rate_limit",
    "type": "delay",
    "z": "tab_flow2",
    "name": "Max 1 cmd / 30 s",
    "pauseType": "rate",
    "timeout": "5",
    "timeoutUnits": "seconds",
    "rate": "1",
    "nbRateUnits": "30",
    "rateUnits": "second",
    "randomFirst": "1",
    "randomLast": "5",
    "randomUnits": "seconds",
    "drop": true,
    "allowrate": false,
    "outputs": 1,
    "x": 620,
    "y": 120,
    "wires": [["n2_mqtt_vent"]]
  },
  {
    "id": "n2_mqtt_vent",
    "type": "mqtt out",
    "z": "tab_flow2",
    "name": "cmd/ventilation zone1",
    "topic": "serres/lyon/serre1/zone1/cmd/ventilation",
    "qos": "0",
    "retain": "false",
    "broker": "broker_mosquitto",
    "x": 840,
    "y": 120,
    "wires": []
  }
]
```

### Logique d'interpolation (détail)

| Température | Ventilation |
|---|---|
| ≤ 25 °C | 0 % (off) |
| 27 °C | 29 % |
| 29 °C | 57 % |
| 31 °C | 86 % |
| ≥ 32 °C | 100 % |

Modifier les constantes `25` et `32` dans le nœud function pour ajuster les seuils.

---

## Flow 3 — Alerte status offline

**Logique :** détecte quand un ESP32 (ou simulateur) se déconnecte. Le topic
`serres/+/+/+/status` capture tous les appareils de tous les sites avec le wildcard `+`.

```
[mqtt in: serres/+/+/+/status]
        │
[switch: payload === "offline"]
        │
[debug: affiche dans le panneau Debug]
        │
[TODO: ajouter email / Telegram ici]
```

### JSON à importer

```json
[
  {
    "id": "tab_flow3",
    "type": "tab",
    "label": "Flow 3 — Alerte Status Offline",
    "disabled": false,
    "info": "Détecte les déconnexions d'appareils via le LWT MQTT"
  },
  {
    "id": "n3_mqtt_status",
    "type": "mqtt in",
    "z": "tab_flow3",
    "name": "Status tous appareils",
    "topic": "serres/+/+/+/status",
    "qos": "1",
    "datatype": "auto",
    "broker": "broker_mosquitto",
    "nl": false,
    "rap": true,
    "rh": 0,
    "inputs": 0,
    "x": 180,
    "y": 120,
    "wires": [["n3_switch_offline"]]
  },
  {
    "id": "n3_switch_offline",
    "type": "switch",
    "z": "tab_flow3",
    "name": "Filtrer offline",
    "property": "payload",
    "propertyType": "msg",
    "rules": [
      {
        "t": "eq",
        "v": "offline",
        "vt": "str"
      }
    ],
    "checkall": "true",
    "repair": false,
    "outputs": 1,
    "x": 400,
    "y": 120,
    "wires": [["n3_fn_format", "n3_debug"]]
  },
  {
    "id": "n3_fn_format",
    "type": "function",
    "z": "tab_flow3",
    "name": "Formater alerte",
    "func": "const topic = msg.topic;\nconst parts = topic.split('/');\n// serres/<site>/<serre>/<zone>/status\nconst site  = parts[1] || '?';\nconst serre = parts[2] || '?';\nconst zone  = parts[3] || '?';\n\nmsg.payload = `ALERTE : appareil offline — ${site}/${serre}/${zone}`;\nmsg.topic = 'alert';\nreturn msg;",
    "outputs": 1,
    "noerr": 0,
    "initialize": "",
    "finalize": "",
    "libs": [],
    "x": 620,
    "y": 80,
    "wires": [[]]
  },
  {
    "id": "n3_debug",
    "type": "debug",
    "z": "tab_flow3",
    "name": "Console Node-RED",
    "active": true,
    "tosidebar": true,
    "console": false,
    "tostatus": true,
    "complete": "payload",
    "targetType": "msg",
    "statusVal": "payload",
    "statusType": "auto",
    "x": 620,
    "y": 160,
    "wires": []
  }
]
```

### Étendre avec des notifications

Connecter la sortie de `n3_fn_format` à :
- Un nœud **email** (package `node-red-node-email`) avec sujet et corps définis
- Un nœud **Telegram sender** (package `node-red-contrib-telegrambot`)

---

## Tester les flows

### Vérifier Flow 1 (irrigation)

Publier manuellement une humidité sol basse :

```bash
# Force l'humidité à 20% pour déclencher l'irrigation
docker exec serre-mosquitto mosquitto_pub \
  -h localhost -t "serres/lyon/serre1/zone1/sol/humidite" -m "20.0"

# Observer la commande publiée par Node-RED
docker exec serre-mosquitto mosquitto_sub \
  -h localhost -t "serres/lyon/serre1/zone1/cmd/pompe" -v
# Attendu : ...cmd/pompe ON  puis (30s plus tard) ...cmd/pompe OFF
```

### Vérifier Flow 3 (status offline)

Publier un status offline simulé :

```bash
docker exec serre-mosquitto mosquitto_pub \
  -h localhost -t "serres/test/serre-test/zone-test/status" -m "offline"
# Le panneau Debug Node-RED doit afficher "offline"
```

### Panneau Debug Node-RED

Dans l'UI Node-RED (haut droite, icône insecte 🐛), tous les nœuds `debug`
actifs s'affichent ici en temps réel. Pratique pour tracer les messages.
