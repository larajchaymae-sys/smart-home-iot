# Simulateur de la chambre

Script Python qui simule les capteurs de la pièce « chambre » (partie A3 du mini-projet).
Il publie, en texte simple et sans unité, toutes les 2 s (présence : à chaque changement et toutes les 30 s) :

- `PREFIXE/maison/chambre/temperature` (°C)
- `PREFIXE/maison/chambre/humidite` (%)
- `PREFIXE/maison/chambre/luminosite` (0 à 100)
- `PREFIXE/maison/chambre/presence` (0 ou 1)

La lampe de la chambre est gérée par l'ESP32 (Wokwi) : ce script ne touche pas à `lampe1`.

## Prérequis

- Python 3 et `pip install "paho-mqtt>=2.0"`
- Le Mosquitto local démarré (`docker compose up -d`)

## Utilisation

```powershell
python simulateurs\chambre.py
python simulateurs\chambre.py --scenario chaleur
python simulateurs\chambre.py --scenario anomalie --stable 300 --pic 8
python simulateurs\chambre.py --broker localhost --interval 5
```

Options : `--broker`, `--port`, `--prefix` (défaut `tdia2-chaymae-oumayma`), `--piece`, `--interval`, `--scenario`. Options du scénario `anomalie` : `--stable` (durée de la phase stable en secondes, défaut 300), `--pic` (amplitude en °C, défaut 8), `--duree-pic` (durée du pic en secondes, défaut 6), `--graine` (graine du bruit, défaut 42).

| Scénario | Effet |
|---|---|
| `normal` | valeurs réalistes qui varient lentement |
| `chaleur` | température d'environ 35 °C |
| `presence` | présence = 1 en continu |
| `nuit` | luminosité à 5 |
| `anomalie` | température stable puis un pic unique (voir ci-dessous) |

Arrêt : Ctrl+C. Le script se connecte directement au Mosquitto local : il fonctionne sans Wokwi.

## Scénario anomalie

Il sert à tester la détection d'anomalies de température sans toucher au circuit Wokwi.

- Phase stable : température à 21 °C avec un bruit de ±0,1 °C, pendant `--stable` secondes (défaut 300, soit 5 minutes).
- Pic unique : +`--pic` °C (défaut 8) pendant `--duree-pic` secondes (défaut 6, soit 3 mesures avec l'intervalle par défaut), puis retour à 21 °C.
- Humidité, luminosité et présence : calculées comme dans le scénario `normal`.
- La console affiche `>>> DEBUT DU PIC` avec l'heure exacte du début, en heure locale et en UTC (InfluxDB stocke en UTC), puis `>>> FIN DU PIC`. Cette heure sert à mesurer le délai de détection.

Exemple (phase stable raccourcie à 30 s pour un essai rapide) :

```powershell
python simulateurs\chambre.py --scenario anomalie --stable 30
```

Limites :

- La graine (`--graine`, défaut 42) fixe le bruit de température : deux lancements donnent les mêmes températures. L'humidité et la luminosité dépendent de l'horloge et varient d'un lancement à l'autre.
- Le pic est déclenché par le nombre de mesures (nombre × intervalle), pas par l'horloge : si l'envoi prend du retard, il arrive un peu après `--stable` secondes.
- Les mesures sont publiées sur le Mosquitto local : elles sont stockées dans InfluxDB et visibles dans Grafana, y compris le pic.
