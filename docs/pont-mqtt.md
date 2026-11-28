# Pont MQTT (Mosquitto local <-> broker public HiveMQ)

Source : `mosquitto/mosquitto.conf`.

## Connexion

| Paramètre | Valeur |
|---|---|
| Nom de la connexion | `pont-public` |
| Broker distant | `broker.hivemq.com:1883` |
| Identifiant client du pont | `tdia2-chaymae-oumayma-bridge` |
| Version du protocole | MQTT 3.1.1 (`mqttv311`) |
| `cleansession` | `true` |
| `try_private` | `false` |
| `notifications` | `false` |

Préfixe de groupe : `tdia2-chaymae-oumayma`. Tous les topics ci-dessous commencent par `tdia2-chaymae-oumayma/maison/`.

## Topics entrants (broker public -> Mosquitto local), QoS 0

| Motif | Rôle |
|---|---|
| `+/temperature` | mesure de température |
| `+/humidite` | mesure d'humidité |
| `+/luminosite` | mesure de luminosité |
| `+/presence` | détection de présence |
| `+/+/state` | retour d'état des actionneurs |
| `+/status` | statut en ligne / hors ligne |

## Topics sortants (Mosquitto local -> broker public), QoS 0

| Motif | Rôle |
|---|---|
| `+/+/set` | commandes vers les actionneurs |
| `config/+` | seuils réglables |
| `alerte` | alertes |