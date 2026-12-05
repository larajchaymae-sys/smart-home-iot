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
| `maison/alerte` | texte libre, ex. `ALERTE : présence détectée dans <piece> (mode absent actif)` ou `ANOMALIE : température inhabituelle dans <piece> (<valeur> °C, moyenne <moyenne> °C)` | 1 | non |

Un message vide est ignoré par le stockage InfluxDB.

Dans InfluxDB, ces alertes sont enregistrées dans la mesure `alertes` (champs `message` et `valeur`) avec l'étiquette `type` : `anomalie` pour les messages `ANOMALIE : ...` et `intrusion` pour les messages `ALERTE : ...` du mode absent (comportement observé).

## Mode absent

| Topic | Valeurs | QoS | Retain |
|---|---|---|---|
| `maison/mode/absent/set` | `ON` / `OFF` (toute autre valeur est ignorée) | 1 | non |
| `maison/mode/absent/state` | `ON` / `OFF` | 1 | oui |

L'état est publié par Node-RED (nœuds « Valider ON/OFF » puis « mode/absent/state (retained) »).

## Règles des scénarios (Node-RED)

- Scénario 1, lumière automatique : `ON` sur `maison/salon/lampe1/set` si présence = 1 et luminosité < seuil ; `OFF` 30 s après la fin de présence.
- Scénario 2, ventilation : `ON` sur `maison/salon/ventilateur/set` si température > seuil ; `OFF` si température < seuil − 1.
- Scénario 3, mode absent : une présence (`1`, hors message retain) pendant le mode absent déclenche une alerte sur `maison/alerte`, avec un délai minimal de 30 s entre deux alertes. Quand l'intrusion est détectée (fonction « Détecter intrusion », alimentée par la présence de toutes les pièces et par l'état du mode absent), Node-RED envoie une commande sur `maison/salon/buzzer/set`, publie le message sur `maison/alerte` et affiche une notification dans le dashboard. Un nœud « Arrêt buzzer après 10 s » est relié à `maison/salon/buzzer/set` et coupe le buzzer au bout de 10 s ; le bouton « Acquitter » du dashboard agit aussi sur le buzzer et sur ce minuteur.

## Détection d'anomalies de température (Node-RED)

Un détecteur écoute `maison/+/temperature` (toutes les pièces, messages retain ignorés) et garde un état par pièce. Il calcule la moyenne et l'écart-type des 30 dernières mesures. Une mesure est anormale si son écart à la moyenne dépasse 3 écarts-types (plancher de l'écart-type : 0,2 °C). Il n'alerte pas pendant l'apprentissage (15 mesures après un démarrage) et au plus une fois toutes les 30 s par pièce. Une mesure anormale n'est pas ajoutée à la fenêtre de référence.

Recalibrage : si la température reste anormale pendant 20 s, la valeur courante devient la nouvelle référence et le détecteur ré-apprend pendant 15 mesures. Un saut durable donne donc une seule alerte, puis le silence. Limite : pendant ce ré-apprentissage (environ 30 s à 2 s d'intervalle), une nouvelle anomalie n'est pas détectée.

Le détecteur est indépendant du seuil du scénario 2.

## Alertes Telegram

Les messages publiés sur `maison/alerte` sont aussi envoyés sur Telegram. Le jeton du bot et l'identifiant de discussion viennent des variables d'environnement `TELEGRAM_BOT_TOKEN` et `TELEGRAM_CHAT_ID` (fichier `.env`, jamais commité). Une panne de Telegram ou d'Internet n'empêche pas le dashboard, les scénarios ni le stockage de fonctionner.

## Correspondance avec le pont

Les topics `+/+/set`, `config/+` et `alerte` sont transmis du Mosquitto local vers le broker public. Les topics de mesures, `+/+/state` et `+/status` font le chemin inverse. Détails dans `pont-mqtt.md`.

`maison/alerte` est transmis au broker public : les alertes (intrusion et anomalie) y transitent donc aussi, en clair.