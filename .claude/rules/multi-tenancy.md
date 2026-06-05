# Rule : Multi-tenancy — Isolation customer

## Principe

L'isolation entre customers est non négociable.
`c-jean` ne doit jamais pouvoir lire, écrire, ni déclencher quoi que
ce soit qui appartient à `c-acme`, et vice-versa.

## Checklist à appliquer sur chaque nouvelle feature

- [ ] Le topic MQTT inclut-il le `customer` en premier segment ?
- [ ] La requête InfluxDB filtre-t-elle sur le tag `customer` ?
- [ ] Le device ThingsBoard est-il assigné au bon Customer ?
- [ ] Le flow Node-RED est-il scopé à un seul customer/site ?
- [ ] Le log ne contient-il pas de données d'un autre customer par erreur ?

## MQTT

Chaque customer a son propre espace de topics.
ACL Mosquitto en production :

```
# ACL pour c-jean
topic readwrite serres/c-jean/#

# ACL pour c-acme
topic readwrite serres/c-acme/#
```

Ne jamais utiliser `topic readwrite serres/#` pour un compte customer.

## InfluxDB

Chaque point écrit doit porter le tag `customer`.

```python
# ✓ Correct — tag customer systématique
Point("telemetry")
    .tag("customer", customer)
    .tag("site", site)
    .tag("serre", serre)
    .tag("zone", zone)
    .field(mesure, value)
```

Toute requête Flux doit filtrer sur `customer` avant d'agréger :

```flux
// ✓ Correct
from(bucket: "telemetry")
  |> range(start: -1h)
  |> filter(fn: (r) => r.customer == "c-jean")
  |> filter(fn: (r) => r._measurement == "telemetry")
```

## ThingsBoard

- Devices créés sous le Customer correspondant — jamais sous Tenant Admin directement
- Dashboard customer partagé uniquement avec le bon Customer ThingsBoard
- L'accès admin (Tenant Admin) est réservé à Lansana — jamais donné aux customers

## Test de non-régression multi-tenant

À chaque feature touchant les données, tester avec **au moins 2 customers actifs**
simultanément (simulateurs `c-jean` + `c-acme` dans le profil `sim`).

Vérifier que les données de `c-jean` n'apparaissent pas dans la vue `c-acme`
et inversement.

## Question systématique avant de coder

> "Et si 100 customers envoient des données simultanément ?
> Est-ce que ma feature filtre correctement, ou mélange-t-elle tout ?"
