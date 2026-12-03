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
python simulateurs\chambre.py --broker localhost --interval 5
```

Options : `--broker`, `--port`, `--prefix` (défaut `tdia2-chaymae-oumayma`), `--piece`, `--interval`,   `--scenario`,`--stable` .

| Scénario | Effet |
|---|---|
| `normal` | valeurs réalistes qui varient lentement |
| `chaleur` | température d'environ 35 °C |
| `presence` | présence = 1 en continu |
| `nuit` | luminosité à 5 |
| `anomalie` | température stable (21 °C) pendant `--stable` secondes (défaut 300), puis un pic de +8 °C pendant 6 s, puis retour à la normale |
Arrêt : Ctrl+C. Le script se connecte directement au Mosquitto local : il fonctionne sans Wokwi.
## Scénario anomalie

Sert à tester la détection d'anomalies de température.

python simulateurs\chambre.py --scenario anomalie
python simulateurs\chambre.py --scenario anomalie --stable 20   (test rapide)

- Phase 1 : température à 21 °C avec un très léger bruit (graine fixe, donc reproductible), pendant 5 minutes.
- Phase 2 : pic de +8 °C (environ 29 °C) pendant 6 s, puis retour à 21 °C.
- Le script affiche l'heure exacte du pic (`>>> PIC a HH:MM:SS`), pour mesurer le délai de détection.
- Le pic dépasse 28 °C : il peut déclencher l'alerte Grafana, c'est normal.
- Humidité, luminosité et présence restent comme dans le scénario `normal`.