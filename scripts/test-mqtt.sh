#!/usr/bin/env bash
# Affiche en temps réel tous les messages MQTT publiés sur serres/#.
# Prérequis : container serre-mosquitto en cours d'exécution.

echo "Écoute sur serres/# — Ctrl+C pour arrêter"
docker exec -it serre-mosquitto mosquitto_sub -h localhost -t "serres/#" -v
