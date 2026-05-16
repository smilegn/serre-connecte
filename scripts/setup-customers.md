# Procédure de Configuration Multi-Customer ThingsBoard

Procédure manuelle à suivre après la migration vers l'architecture multi-customer.
Connexion requise : **Tenant Administrator** (`tenant@thingsboard.org`).

---

## Étape 0 — Supprimer les anciens devices (si migration depuis la version précédente)

Si des devices existent avec l'ancienne convention (sans customer dans le nom) :

1. ThingsBoard → **Devices** (menu gauche)
2. Cocher tous les anciens devices → icône **Delete** → Confirmer

---

## Étape 1 — Créer les Customers

### Customer c-jean

1. ThingsBoard → **Customers** → bouton **+** (coin bas-droit)
2. Champs :
   - **Title** : `c-jean`  ← doit correspondre EXACTEMENT à la variable `CUSTOMER` du simulateur
   - **Description** : "Jean Dupont — Agriculteur Lyon" (optionnel)
3. **Add**

### Customer c-acme

Répéter avec **Title** : `c-acme`

> Le Title est l'identifiant technique utilisé dans les topics MQTT.
> Il est différent du nom affiché — vous pouvez mettre un nom complet dans Description.

---

## Étape 2 — Créer les Devices

### Device "zone1-c-jean-lyon"

1. ThingsBoard → **Devices** → bouton **+**
2. **Name** : `zone1-c-jean-lyon`
3. **Device profile** : `default`
4. **Add**
5. Sur la fiche du device → onglet **Credentials**
6. **Copy access token** → coller dans un fichier temporaire (vous en aurez besoin à l'étape 5)

### Device "zone-tomates-c-jean-lyon"

Répéter : **Name** = `zone-tomates-c-jean-lyon`, copier son token.

### Device "zone1-c-acme-marseille"

Répéter : **Name** = `zone1-c-acme-marseille`, copier son token.

> Format recommandé pour les noms de devices : `<zone>-<customer>-<site>`
> Ce format permet de retrouver d'un coup d'œil le customer et le site depuis l'admin.

---

## Étape 3 — Assigner les Devices aux Customers

### Assigner zone1-c-jean-lyon à c-jean

1. ThingsBoard → **Devices** → cliquer sur `zone1-c-jean-lyon`
2. Icône **Manage customer** (silhouette avec +, en haut de la fiche)
3. Sélectionner `c-jean` dans la liste → **Assign**

### Assigner zone-tomates-c-jean-lyon à c-jean

Répéter pour `zone-tomates-c-jean-lyon` → `c-jean`.

### Assigner zone1-c-acme-marseille à c-acme

Répéter pour `zone1-c-acme-marseille` → `c-acme`.

> Une fois assigné, un device est **visible uniquement par son customer**.
> Le Tenant Admin les voit tous. Les Customer Users ne voient que les leurs.

---

## Étape 4 — Créer les Utilisateurs Customer

### Utilisateur pour c-jean

1. ThingsBoard → **Customers** → cliquer sur `c-jean`
2. Onglet **Members** (ou **Users** selon la version) → bouton **+**
3. **Email** : `jean@example.com` (remplacer par le vrai email)
4. **First name** / **Last name** : optionnel
5. **Add**
6. Sur la ligne du user → icône clé → **Reset password** → définir le mot de passe

### Utilisateur pour c-acme

Répéter dans **Customers → c-acme** avec `admin@acme.com`.

---

## Étape 5 — Mettre à jour bridge/config/devices.yaml

Éditer le fichier avec la nouvelle structure et les tokens copiés à l'étape 2 :

```yaml
# NE PAS VERSIONNER — contient des tokens secrets

devices:
  - customer: c-jean
    site: lyon
    serre: serre1
    zone: zone1
    tb_device_name: "zone1-c-jean-lyon"
    tb_token: "TOKEN_COPIE_ETAPE_2_DEVICE_1"

  - customer: c-jean
    site: lyon
    serre: serre1
    zone: zone-tomates
    tb_device_name: "zone-tomates-c-jean-lyon"
    tb_token: "TOKEN_COPIE_ETAPE_2_DEVICE_2"

  - customer: c-acme
    site: marseille
    serre: tunnel-nord
    zone: zone1
    tb_device_name: "zone1-c-acme-marseille"
    tb_token: "TOKEN_COPIE_ETAPE_2_DEVICE_3"
```

---

## Étape 6 — Redémarrer les services

```bash
# Reconstruire les images (simulateur et bridge ont changé)
docker compose --profile tb --profile sim up -d --build

# Vérifier le bridge : doit afficher "TB connecté : [c-jean] zone1-c-jean-lyon"
docker compose logs -f bridge

# Vérifier un simulateur : doit afficher "customer=c-jean" dans les logs
docker compose logs -f simulator-c-jean-zone1
```

---

## Étape 7 — Tester la séparation des données

### Test 1 : données visibles en tant que Tenant Admin

1. Login : `tenant@thingsboard.org`
2. **Devices** → 3 devices avec des données récentes dans **Latest telemetry**
3. Vérifier que le bridge log affiche les 3 customers dans les lignes "→ TB"

### Test 2 : isolation customer (login Jean)

1. **Se déconnecter**
2. Login : `jean@example.com` / mot de passe défini à l'étape 4
3. **Devices** → doit afficher UNIQUEMENT `zone1-c-jean-lyon` et `zone-tomates-c-jean-lyon`
4. `zone1-c-acme-marseille` **NE DOIT PAS apparaître**

### Test 3 : app mobile ThingsBoard

1. Installer **ThingsBoard IoT Dashboard** (Android : Google Play / iOS : App Store)
2. Lors de la connexion :
   - **Server** : `http://<IP_LAN_DE_VOTRE_PC>:9090`
     (trouver l'IP : `ipconfig` sur Windows, chercher l'IPv4 de l'adaptateur Wi-Fi)
   - **Username** : `jean@example.com`
   - **Password** : mot de passe défini à l'étape 4
3. Jean voit uniquement ses 2 zones

---

## Étape 8 — Mettre à jour les flows Node-RED

> Les flows Node-RED créés à l'étape 5 utilisent les anciens topics (sans customer).
> Vous devez les modifier manuellement dans l'UI Node-RED (http://localhost:1880).

Pour chaque topic dans les flows, ajouter le customer :

| Ancien topic | Nouveau topic |
|---|---|
| `serres/lyon/serre1/zone1/sol/humidite` | `serres/c-jean/lyon/serre1/zone1/sol/humidite` |
| `serres/lyon/serre1/zone1/air/temperature` | `serres/c-jean/lyon/serre1/zone1/air/temperature` |
| `serres/lyon/serre1/zone1/cmd/pompe` | `serres/c-jean/lyon/serre1/zone1/cmd/pompe` |
| `serres/+/+/+/status` | `serres/+/+/+/+/status` (un `+` de plus pour le customer) |

Après modification → **Deploy** pour appliquer.
