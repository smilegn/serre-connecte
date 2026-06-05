# Cloud VPS — Stack mutualisée

Déploiement unique sur le VPS. Sert tous les clients.

## Démarrage

```bash
cp .env.example .env
# Remplir .env avec les vrais secrets
docker compose up -d
```

## Services

| Service | Port | Description |
|---|---|---|
| Mosquitto | 8883 (TLS) | Broker MQTT cloud — ACL par customer |
| ThingsBoard | 9090 | App mobile customer + dashboards |
| bridge | — | Relay MQTT → ThingsBoard |
| collector | — | MQTT → InfluxDB |
| InfluxDB | 8086 | Historique long terme |
| Grafana | 3000 | Dashboard admin cross-customer |

## Ajouter un client

Voir la checklist bootstrapping dans `docs/architecture-cible.md` (section 6).
