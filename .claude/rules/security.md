# Rule : Sécurité

## Secrets et credentials

Ne jamais mettre un secret en clair dans le code, un fichier versionné,
ou un message de log.

```python
# ✗ Interdit
INFLUX_TOKEN = "my-super-secret-token"
TB_DEVICE_TOKEN = "AbCdEf123456"

# ✓ Correct
INFLUX_TOKEN = os.environ["INFLUX_TOKEN"]
```

**Emplacements autorisés pour les secrets :**
- Variables d'environnement (`.env` local, non commité)
- `bridge/config/devices.yaml` — tokens ThingsBoard (dans `.gitignore`)
- `firmware/secrets.yaml` — credentials ESPHome (dans `.gitignore`)

**Toujours commiter** le fichier `.example` correspondant comme template :
`devices.yaml.example`, `secrets.yaml.example`, `.env.example`.

## .gitignore

Vérifier systématiquement avant un commit qu'aucun fichier sensible n'est
stagiaire :

```bash
git status          # vérifier ce qui est listé
git diff --staged   # relire le diff complet
```

Fichiers qui doivent toujours être dans `.gitignore` :
`*.env`, `.env`, `devices.yaml`, `secrets.yaml`, `*.key`, `*.pem`, `ca.crt`

## Logs

Ne jamais logger un secret, token, ou mot de passe — même partiellement.

```python
# ✗ Interdit
log.debug("Connexion avec token=%s", device_token)

# ✓ Correct
log.debug("Connexion avec token=***%s", device_token[-4:])
```

## Validation des inputs MQTT

Tout payload reçu via MQTT est une entrée externe — valider avant utilisation.

```python
# ✓ Toujours faire
def parse_payload(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError:
        log.warning("Payload invalide ignoré : %r", raw)
        return None
    if not -50.0 <= value <= 100.0:   # plage physique réaliste pour T°
        log.warning("Valeur hors plage ignorée : %.2f", value)
        return None
    return value
```

## Code dynamique

Interdit dans ce projet :

```python
# ✗ Absolument interdit
eval(user_input)
exec(received_payload)
subprocess.run(cmd, shell=True)   # shell=True avec données externes
```

## Transport

- Edge → Cloud : MQTT **TLS** sur port 8883 obligatoire en production
- API ThingsBoard : HTTPS uniquement (`https://`, pas `http://`)
- ESP32 → Edge : MQTT plaintext accepté sur le LAN privé du site (WiFi local)

## Authentification MQTT en production

- Broker Cloud : `allow_anonymous false` + password file + ACL par customer
- Broker Edge : `allow_anonymous true` acceptable sur WiFi privé LAN uniquement
- Pas de credentials MQTT réutilisés entre sites ou entre customers
