# Smart Home Dashboard (Mini-projet IoT & Cloud TDIA2)

Panneau domotique IoT qui réunit des capteurs et des actionneurs : surveillance de l'ambiance, commande à distance, automatisation et affichage de l'état réel des équipements. La plateforme fonctionne avec Docker Compose en local et communique avec un broker MQTT public HiveMQ pour l'intégration Wokwi. Les notifications Telegram utilisent un service externe.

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

Le préfixe MQTT utilisé par le groupe est : `tdia2-chaymae-oumayma`.

| Topic | Sens | Valeur |
|---|---|---|
| tdia2-chaymae-oumayma/maison/{salon,chambre}/{temperature,humidite,luminosite,presence} | capteur vers plateforme | nombre (présence : 0 ou 1) |
| tdia2-chaymae-oumayma/maison/salon/{lampe1,lampe2,ventilateur,porte,buzzer}/set | plateforme vers objet | ON, OFF (porte : angle 0 à 180) |
| tdia2-chaymae-oumayma/maison/.../state | objet vers plateforme | état réel après exécution |
| tdia2-chaymae-oumayma/maison/salon/status | objet vers plateforme | online ou offline |
| tdia2-chaymae-oumayma/maison/mode/absent/set et state | dashboard | ON, OFF |
| tdia2-chaymae-oumayma/maison/alerte | plateforme | texte de l'alerte |
| tdia2-chaymae-oumayma/maison/config/seuil_temp et seuil_lum | dashboard vers objets | nombre (retained) |

## Node-RED

Les flux sont dans `nodered/flows-complet.json` (onglets Flow 1, Sécurité, Stockage). Pour les restaurer : menu Import, choisir le fichier, puis configurer le nœud `InfluxDB local` avec le jeton InfluxDB. Ce jeton ne doit pas être stocké dans le dépôt.

- Réception des mesures : extraction de la pièce et de la mesure depuis le topic MQTT, puis validation des plages de valeurs.
- Dashboard 2.0 : pages Salon, Chambre et Réglages (jauges, interrupteurs, curseurs et historique), avec retour de l'état réel des actionneurs.
- Scénario 1 — Éclairage automatique : commande de l'éclairage selon la détection de présence, avec extinction après 30 secondes sans présence.
- Scénario 2 — Gestion de la température : activation du ventilateur lorsque la température dépasse 28 °C et arrêt avec une hystérésis d'un degré.
- Scénario 3 — Mode absent : lorsqu'une présence est détectée en mode absent, activation du buzzer, publication d'une alerte et notification. Le buzzer s'arrête automatiquement après 10 secondes. Un bouton Acquitter permet de confirmer l'alerte. Une temporisation de 30 secondes évite les répétitions rapprochées.
- Détection d'anomalies : analyse des mesures avec un score Z (z-score), 30 mesures de référence et un seuil k = 3. Le système utilise une phase initiale d'apprentissage de 15 mesures, un délai anti-répétition de 30 secondes par pièce et un réapprentissage après 20 secondes d'anomalie continue.
- Notifications Telegram : envoi de messages lors des détections d'intrusion et d'anomalies. Les identifiants Telegram sont configurés dans .env et ne doivent jamais être publiés.
- Stockage : un seul nœud d'écriture InfluxDB ; les noms des mesures sont définis dans le code des fonctions (capteurs, états et alertes).

Limite du détecteur : pendant sa phase de réapprentissage, qui nécessite environ 30 secondes de mesures, une nouvelle anomalie peut ne pas être détectée.

## Simulateur Python

Le script `simulateurs/chambre.py` permet de simuler les mesures d'une chambre et de les publier sur le broker MQTT. Il propose plusieurs scénarios :

- `normal` : fonctionnement habituel.
- `chaleur` : augmentation de la température.
- `presence` : simulation de présence.
- `nuit` : simulation d'une situation nocturne.
- `anomalie` : génération de mesures anormales.

Les options permettent notamment de choisir le broker, le port, le préfixe MQTT, la pièce, l'intervalle de publication, la durée d'un pic et une graine aléatoire. Pour afficher toutes les options :

`python simulateurs/chambre.py --help`
## Grafana

La source de données InfluxDB et le tableau de bord Smart Home sont déclarés dans `grafana/provisioning/` : ils se recréent tout seuls au démarrage. Le tableau de bord contient 7 panneaux : température, humidité, luminosité, présence, états ON/OFF, angle de la porte et liste des alertes.

Règle d'alerte (créée dans l'interface, dossier Smart Home, groupe smarthome, évaluation toutes les minutes) : Temperature trop haute, déclenchée quand la dernière température sur 5 minutes dépasse 28 degrés.

## Tests rapides

Les commandes ci-dessous se lancent depuis le dossier du projet. Elles utilisent le préfixe MQTT du groupe.

    docker compose exec mosquitto mosquitto_pub -h localhost -t "tdia2-chaymae-oumayma/maison/salon/temperature" -m "26.4"
    docker compose exec mosquitto mosquitto_pub -h localhost -t "tdia2-chaymae-oumayma/maison/salon/lampe1/state" -m "ON"
    docker compose exec mosquitto mosquitto_pub -h localhost -t "tdia2-chaymae-oumayma/maison/alerte" -m "Presence detectee en mode absent : salon"

Ensuite, ouvrir le tableau de bord Grafana : les valeurs apparaissent dans les panneaux correspondants.

## Sécurité

- Le fichier `.env` contient les paramètres sensibles (jeton InfluxDB et identifiants Telegram) : il ne doit jamais être versionné.
- Le fichier `.env.example` fournit uniquement des valeurs d'exemple, sans secret réel.
- Mosquitto local autorise les connexions anonymes : cette configuration est réservée au développement et aux tests.
- Le broker HiveMQ public utilisé pour la communication avec Wokwi ne fournit pas ici de chiffrement TLS ni d'authentification propre au projet. Le préfixe de topic identifie le groupe, mais ne constitue pas une protection suffisante.
- Ne jamais publier de mot de passe, de jeton ou d'information personnelle dans les topics MQTT.
- Les notifications Telegram nécessitent une connexion Internet et dépendent du service Telegram.

## Répartition du travail

- Objets connectés et automatisation : circuit Wokwi, ESP32, capteurs, actionneurs, simulateur Python, communication MQTT et scénarios automatiques.
- Plateforme IoT et Cloud : Docker Compose, Mosquitto, Node-RED, Dashboard 2.0, InfluxDB et Grafana.
- Fonctionnalités complémentaires : détection statistique des anomalies et notifications Telegram.
