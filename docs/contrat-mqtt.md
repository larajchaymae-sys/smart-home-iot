# Contrat MQTT

Sources : `wokwi/sketch.ino`, `simulateurs/chambre.py`, `nodered/flows-complet.json`, `mosquitto/mosquitto.conf`.

Préfixe de groupe : `tdia2-chaymae-oumayma`. Tous les topics commencent par `tdia2-chaymae-oumayma/maison/` (noté `maison/` ci-dessous).

## Mesures (capteurs vers la plateforme)

| Topic | Format | Retain | Émetteur |
|---|---|---|---|
| `maison/<piece>/temperature` | °C, 1 décimale (ex. `24.5`) | non | ESP32 (salon), `chambre.py` (chambre) |
| `maison/<piece>/humidite` | % entier | non | ESP32, `chambre.py` |
| `maison/<piece>/luminosite` | entier de 0 à 100 | non | ESP32, `chambre.py` |
| `maison/<piece>/presence` | `1` ou `0` | non | ESP32 (à chaque changement), `chambre.py` |

L'ESP32 publie les mesures du salon toutes les 2 s. Nom de pièce par défaut de `chambre.py` (option `--piece`) : `chambre`.

## Statut de l'ESP32

| Topic | Valeurs | Retain |
|---|---|---|
| `maison/salon/status` | `online` / `offline` | oui |

`online` est publié à la connexion et toutes les 2 s. `offline` est le testament MQTT déclaré à la connexion.

## Commandes et retours d'état (actionneurs)

| Commande (`set`) | Valeurs | Retour (`state`, retain) |
|---|---|---|
| `maison/salon/lampe1/set` | `ON` / `OFF` | `maison/salon/lampe1/state` : `ON` / `OFF` |
| `maison/chambre/lampe1/set` | `ON` / `OFF` | `maison/chambre/lampe1/state` : `ON` / `OFF` |
| `maison/salon/ventilateur/set` | `ON` / `OFF` | `maison/salon/ventilateur/state` : `ON` / `OFF` |
| `maison/salon/porte/set` | angle de 0 à 180 | `maison/salon/porte/state` : angle |
| `maison/salon/buzzer/set` | `ON` / `OFF` | `maison/salon/buzzer/state` : `ON` / `OFF` |

L'ESP32 accepte les commandes sans tenir compte de la casse (il met le message en majuscules). Il publie les états réels à la connexion et après chaque commande.

## Configuration (seuils réglables)

| Topic | Contenu | QoS | Retain | Valeur par défaut |
|---|---|---|---|---|
| `maison/config/seuil_temp` | nombre (°C) | 1 | oui | 28 |
| `maison/config/seuil_lum` | nombre (0 à 100) | 1 | oui | 30 |

Les valeurs par défaut sont celles utilisées par les scénarios tant qu'aucun seuil n'a été reçu.

## Alertes

| Topic | Contenu | QoS | Retain |
|---|---|---|---|
| `maison/alerte` | texte libre, ex. `ALERTE : présence détectée dans <piece> (mode absent actif)` | 1 | non |

Un message vide est ignoré par le stockage InfluxDB.

## Mode absent

| Topic | Valeurs | QoS | Retain |
|---|---|---|---|
| `maison/mode/absent/set` | `ON` / `OFF` (toute autre valeur est ignorée) | 1 | non |
| `maison/mode/absent/state` | `ON` / `OFF` | 1 | oui |

L'état est publié par Node-RED (nœuds « Valider ON/OFF » puis « mode/absent/state (retained) »).

## Règles des scénarios (Node-RED)

- Scénario 1, lumière automatique : `ON` sur `maison/salon/lampe1/set` si présence = 1 et luminosité < seuil ; `OFF` 30 s après la fin de présence.
- Scénario 2, ventilation : `ON` sur `maison/salon/ventilateur/set` si température > seuil ; `OFF` si température < seuil − 1.
- Scénario 3, mode absent : une présence (`1`, hors message retain) pendant le mode absent déclenche une alerte sur `maison/alerte`, avec un délai minimal de 30 s entre deux alertes. Le branchement exact de la commande du buzzer n'est pas vérifié dans cette lecture.

## Correspondance avec le pont

Les topics `+/+/set`, `config/+` et `alerte` sont transmis du Mosquitto local vers le broker public. Les topics de mesures, `+/+/state` et `+/status` font le chemin inverse. Détails dans `pont-mqtt.md`.