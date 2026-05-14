# ThingsBoard CE — Guide de démarrage

## Lancement

ThingsBoard est dans le profil Docker Compose `tb`. Il ne démarre pas avec un simple
`docker compose up` — il faut activer le profil explicitement.

```bash
# ThingsBoard seul (+ Mosquitto obligatoire)
docker compose --profile tb up -d

# Tout le stack : Mosquitto + ThingsBoard + 3 simulateurs
docker compose --profile sim --profile tb up -d

# Suivre les logs de ThingsBoard
docker compose logs -f thingsboard
```

Le service est prêt quand les logs se stabilisent et que l'UI répond sur port 9090.

> **Premier démarrage** : ThingsBoard crée son schéma PostgreSQL embarqué. Compter
> **1 à 2 minutes** avant que la page de login s'affiche. Les démarrages suivants sont
> beaucoup plus rapides (~20-30 s).

---

## Accès à l'interface

```
http://localhost:9090
```

---

## Identifiants par défaut

| Rôle | Email | Mot de passe |
|---|---|---|
| **System Administrator** | sysadmin@thingsboard.org | sysadmin |
| **Tenant Administrator** | tenant@thingsboard.org | tenant |

> Changer ces mots de passe au premier login (Settings → Change Password).
> Le compte *Tenant Administrator* est celui qu'on utilisera pour les devices et dashboards.

---

## Ports utilisés

| Port hôte | Port container | Protocole | Usage |
|---|---|---|---|
| **9090** | 9090 | HTTP | Interface web ThingsBoard |
| **1884** | 1883 | MQTT | Broker MQTT de ThingsBoard |
| **5683** | 5683 | UDP / CoAP | Protocole IoT alternatif (non utilisé pour l'instant) |

> Le port **1884** côté hôte évite le conflit avec Mosquitto qui occupe déjà le **1883**.
> À l'intérieur du réseau Docker (`serre-net`), chaque broker écoute sur son 1883
> standard — il n'y a pas de conflit car ils sont dans des containers distincts.

---

## Persistance des données

Les données survivent aux `docker compose down/up` grâce aux volumes :

| Dossier local | Contenu |
|---|---|
| `docker/thingsboard/data/` | Base PostgreSQL, configuration, règles |
| `docker/thingsboard/logs/` | Logs applicatifs ThingsBoard |

Ces dossiers sont exclus de git (`.gitignore`).

**Repartir de zéro** (supprime tous les devices, dashboards, règles) :
```bash
docker compose --profile tb down
Remove-Item -Recurse docker\thingsboard\data\*, docker\thingsboard\logs\*   # Windows
# rm -rf docker/thingsboard/data/* docker/thingsboard/logs/*                # Linux/macOS
docker compose --profile tb up -d
```

---

## Prochaine étape (étape 4)

Configurer la passerelle entre Mosquitto et ThingsBoard :
- Créer un *Gateway Device* dans ThingsBoard (Tenant Admin → Devices)
- Configurer l'intégration MQTT pour lire les topics `serres/#`
- Mapper `serres/<site>/<serre>/<zone>/...` vers des devices ThingsBoard
- Créer un premier dashboard de visualisation
