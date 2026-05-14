# Node-RED — Guide de démarrage

## Lancement

Node-RED est inclus dans le profil `tb`. Il démarre automatiquement avec :

```bash
docker compose --profile tb up -d
```

Suivre les logs :

```bash
docker compose logs -f nodered
```

## Accès à l'interface

```
http://localhost:1880
```

Node-RED est prêt en ~15-30 secondes. Aucun identifiant par défaut en mode local.

> **Sécurité en production** : sans authentification, Node-RED est accessible à quiconque
> peut joindre le port 1880. En local, ce n'est pas un problème. Pour exposer sur un réseau,
> activer l'authentification dans `settings.js` (voir section "Sécuriser Node-RED" ci-dessous).

---

## Connexion à Mosquitto depuis Node-RED

Dans un nœud **mqtt in** ou **mqtt out**, configurer le broker ainsi :

| Paramètre | Valeur Docker | Valeur locale (si NR hors Docker) |
|---|---|---|
| **Broker host** | `mosquitto` | `localhost` |
| **Port** | `1883` | `1883` |
| **Client ID** | `nodered-serre` | `nodered-serre` |
| **Authentification** | aucune | aucune |

> `mosquitto` est le nom du service Docker — résolu automatiquement sur le réseau `serre-net`.
> Depuis l'extérieur du réseau Docker, utiliser `localhost`.

---

## Installer des nœuds additionnels

Via l'UI Node-RED :

1. Menu (☰, haut droite) → **Manage palette**
2. Onglet **Install**
3. Rechercher et installer :

| Nœud | Usage |
|---|---|
| `node-red-dashboard` | Widgets UI (jauges, graphiques, boutons) intégrés dans NR |
| `node-red-node-email` | Envoi d'alertes par email |
| `node-red-contrib-telegrambot` | Alertes Telegram (recommandé pour mobile) |
| `node-red-contrib-influxdb` | Écriture directe dans InfluxDB (étape future) |

Les nœuds installés persistent dans `docker/nodered/data/` — ils survivent aux redémarrages.

---

## Persistance des flows

Tous les flows créés dans l'UI sont sauvegardés dans `docker/nodered/data/flows.json`.
Ce dossier est monté en volume : les flows survivent aux `docker compose down/up`.

> `docker/nodered/data/` est exclu de git (`.gitignore`).
> Pour versionner vos flows, les exporter manuellement :
> Menu → **Export** → **All flows** → copier dans `node-red/flows-backup.json`.

---

## Sécuriser Node-RED pour la production

En local, aucune action requise. Sur un réseau partagé ou exposé sur internet :

### 1. Activer l'authentification par mot de passe

Éditer `docker/nodered/data/settings.js` :

```javascript
adminAuth: {
    type: "credentials",
    users: [{
        username: "admin",
        password: "$2b$08$VOTRE_HASH_BCRYPT",  // généré avec node-red admin hash
        permissions: "*"
    }]
},
```

Générer le hash :
```bash
docker exec -it serre-nodered node-red admin hash-pw
```

### 2. HTTPS (TLS)

Placer les certificats dans `docker/nodered/data/` et configurer `https` dans `settings.js`.
Ou mettre un reverse proxy Nginx/Traefik devant le port 1880.

### 3. Restreindre le port

Dans `docker-compose.yml`, lier le port uniquement à localhost :
```yaml
ports:
  - "127.0.0.1:1880:1880"   # inaccessible depuis l'extérieur
```

---

## Flows disponibles

Les flows d'exemple sont décrits dans [nodered-flows-examples.md](nodered-flows-examples.md).
Ils s'importent directement depuis l'UI Node-RED (Menu → Import → coller le JSON).
