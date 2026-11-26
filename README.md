# Smart Home Dashboard (Mini-projet IoT & Cloud TDIA2)

Panneau domotique qui réunit des capteurs et des actionneurs d'une maison : surveillance de l'ambiance, commande des équipements à distance, trois scénarios automatiques et affichage de l'état réel des actionneurs. Tout fonctionne en local avec Docker Compose, sans cloud payant.

## Architecture

```mermaid
flowchart LR
    ESP[ESP32 simule - Wokwi] --> BP[Broker public]
    BP -- pont MQTT --> MQ[Mosquitto local]
    PY[Simulateur Python] --> MQ
    MQ <--> NR[Node-RED]
    NR --> DASH[Dashboard 2.0]
    NR --> DB[(InfluxDB)]
    DB --> GR[Grafana]
```

## Prérequis

- Docker Desktop (moteur démarré) et Git
- 8 Go de RAM

## Démarrage rapide

1. Cloner le dépôt puis, dans le dossier du projet, copier `.env.example` en `.env` et choisir ses propres mots de passe et son jeton InfluxDB (le fichier `.env` ne doit jamais être commité).
2. Lancer la pile : `docker compose up -d`
3. Vérifier : `docker compose ps` (4 services en état Up).

## Services et adresses

| Service | Adresse | Rôle |
|---|---|---|
| Mosquitto | localhost:1883 | broker MQTT |
| Node-RED | http://localhost:1880 | logique, scénarios, stockage |
| Dashboard 2.0 | http://localhost:1880/dashboard | panneau de commande par pièce |
| InfluxDB | http://localhost:8086 | base de séries temporelles (bucket smarthome) |
| Grafana | http://localhost:3000 | historique, alertes (dossier Smart Home) |

## Contrat MQTT

Le préfixe unique du groupe est noté PREFIXE dans ce document (à remplacer par le préfixe réel).

| Topic | Sens | Valeur |
|---|---|---|
| PREFIXE/maison/{salon,chambre}/{temperature,humidite,luminosite,presence} | capteur vers plateforme | nombre (présence : 0 ou 1) |
| PREFIXE/maison/salon/{lampe1,lampe2,ventilateur,porte,buzzer}/set | plateforme vers objet | ON, OFF (porte : angle 0 à 180) |
| PREFIXE/maison/.../state | objet vers plateforme | état réel après exécution |
| PREFIXE/maison/salon/status | objet vers plateforme | online ou offline |
| PREFIXE/maison/mode/absent/set et state | dashboard | ON, OFF |
| PREFIXE/maison/alerte | plateforme | texte de l'alerte |
| PREFIXE/maison/config/seuil_temp et seuil_lum | dashboard vers objets | nombre (retained) |

## Node-RED

Les flux sont dans `nodered/flows-complet.json` (onglets Flow 1, Sécurité, Stockage). Pour les restaurer sur une nouvelle installation : menu, Import, choisir le fichier, puis ouvrir le nœud de configuration `InfluxDB local` et y saisir le jeton (il n'est pas stocké dans le dépôt).

- Réception des mesures : extraction de la pièce et de la mesure depuis le topic, validation des plages.
- Dashboard 2.0 : pages Salon, Chambre et Réglages (jauges, interrupteurs, curseurs, historique), avec retour d'état réel.
- Scénario 3 (mode absent) : présence détectée alors que le mode absent est actif, alors buzzer, message sur le topic alerte et notification, arrêt automatique du buzzer après 10 s, bouton Acquitter, anti-répétition de 30 s.
- Stockage : un seul nœud d'écriture InfluxDB ; le nom de la mesure est fixé dans le code des fonctions (capteurs, etats, alertes).

## Grafana

La source de données InfluxDB et le tableau de bord Smart Home sont déclarés dans `grafana/provisioning/` : ils se recréent tout seuls au démarrage. Le tableau de bord contient 7 panneaux : température, humidité, luminosité, présence, états ON/OFF, angle de la porte et liste des alertes.

Règle d'alerte (créée dans l'interface, dossier Smart Home, groupe smarthome, évaluation toutes les minutes) : Temperature trop haute, déclenchée quand la dernière température sur 5 minutes dépasse 28 degrés.

## Tests rapides

Les commandes ci-dessous se lancent depuis le dossier du projet ; remplacer PREFIXE par le préfixe réel.

    docker compose exec mosquitto mosquitto_pub -h localhost -t "PREFIXE/maison/salon/temperature" -m "26.4"
    docker compose exec mosquitto mosquitto_pub -h localhost -t "PREFIXE/maison/salon/lampe1/state" -m "ON"
    docker compose exec mosquitto mosquitto_pub -h localhost -t "PREFIXE/maison/alerte" -m "Presence detectee en mode absent : salon"

Ensuite, ouvrir le tableau de bord Grafana : les valeurs apparaissent dans les panneaux correspondants.

## Sécurité

- Le fichier `.env` et le jeton InfluxDB ne sont jamais versionnés.
- Mosquitto autorise les connexions anonymes en local (développement uniquement).
- Aucune donnée sensible ne doit transiter par le broker public utilisé par Wokwi ; le préfixe de topic est unique au groupe.

## Répartition du travail

- Personne B (plateforme et tableau de bord) : Docker Compose, Node-RED, Dashboard 2.0, scénario 3, InfluxDB, Grafana.
- Personne A (objets et automatisation) : circuit Wokwi, firmware ESP32, simulateur Python de la chambre, pont Mosquitto vers le broker public, scénarios 1 et 2. Cette partie est à compléter par la Personne A.
