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

## Configuration multi-customer (Étape 6)

### Contexte

L'architecture multi-customer permet à chaque agriculteur de voir uniquement
ses propres serres dans l'app mobile ThingsBoard. Le Tenant Admin voit tout.

> **Migration depuis la version précédente** : si des devices existent avec l'ancienne
> convention (sans customer dans le nom, ex : `zone1-lyon`), supprimez-les TOUS avant
> de continuer — Devices → sélectionner → icône Delete → Confirmer.

---

### a) Créer les Customers

1. Connecté en **Tenant Administrator** → menu **Customers** → bouton **+** (bas-droit)
2. Pour **c-jean** :
   - **Title** : `c-jean`  ← doit correspondre EXACTEMENT à `CUSTOMER=c-jean` dans Docker
   - **Description** : "Jean Dupont — Agriculteur Lyon" (optionnel)
   - **Add**
3. Répéter avec **Title** : `c-acme`

> Le Title est l'identifiant technique — il sera comparé mot pour mot avec la variable
> d'environnement `CUSTOMER` du simulateur et le segment `<customer>` des topics MQTT.

---

### b) Créer les Devices (nouvelle convention de nommage)

Format recommandé : `<zone>-<customer>-<site>` — identifie d'un coup d'œil le customer
et le site depuis la vue admin.

Pour chaque device :
1. **Tenant Admin** → **Devices** → bouton **+**
2. Renseigner le **Name** (voir tableau)
3. **Device profile** : `default` → **Add**
4. Sur la fiche du device → onglet **Credentials** → **Copy access token**
   (garder dans un bloc-notes, nécessaire pour `devices.yaml`)

| Device Name | Customer cible |
|---|---|
| `zone1-c-jean-lyon` | c-jean |
| `zone-tomates-c-jean-lyon` | c-jean |
| `zone1-c-acme-marseille` | c-acme |

---

### c) Assigner les Devices aux Customers

1. **Devices** → cliquer sur le device
2. Icône **Manage customer** (silhouette avec +, barre du haut)
3. Sélectionner le customer dans la liste → **Assign**

| Device | Assigner à |
|---|---|
| `zone1-c-jean-lyon` | c-jean |
| `zone-tomates-c-jean-lyon` | c-jean |
| `zone1-c-acme-marseille` | c-acme |

> Une fois assigné, un device est **visible uniquement par son customer** dans l'app mobile.
> Le Tenant Admin les voit tous dans sa vue globale.

---

### d) Créer les Utilisateurs Customer

Les Customer Users se connectent à l'app mobile et ne voient que leurs serres.

**Pour c-jean :**
1. **Customers** → cliquer sur `c-jean`
2. Onglet **Members** → bouton **+**
3. **Email** : `jean@example.com` (remplacer par le vrai email) | **Authority** : Customer User
4. **Add** → sur la ligne du user → icône clé → **Reset password** → définir le mot de passe

**Pour c-acme :**

Répéter dans **Customers → c-acme** avec `admin@acme.com`.

---

### e) Mettre à jour bridge/config/devices.yaml

Copier `bridge/config/devices.yaml.example` en `bridge/config/devices.yaml` et
remplacer les `REMPLACER_PAR_TOKEN_REEL` par les tokens copiés à l'étape b).

Voir la procédure complète pas à pas : [`scripts/setup-customers.md`](../scripts/setup-customers.md).
