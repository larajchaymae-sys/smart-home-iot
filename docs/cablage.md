# Câblage (simulation Wokwi, ESP32 DevKit C v4)

Sources : `wokwi/diagram.json` et `wokwi/sketch.ino`.

## Capteurs

| Composant | Broche ESP32 | Alimentation |
|---|---|---|
| DHT22 (`dht1`), température et humidité | GPIO 25 (SDA) | 5V |
| Capteur PIR (`pir1`), présence | GPIO 27 (OUT) | 3V3 |
| Photorésistance (`ldr1`), luminosité | GPIO 34 (AO) | 3V3 |

La lecture analogique du LDR (0 à 4095) est convertie en pourcentage de 0 à 100 dans le sketch (`LDR_INVERSE = false`).

## Actionneurs

| Rôle | Composant | Broche ESP32 | Détail |
|---|---|---|---|
| Lampe du salon | `led2` (jaune) | GPIO 26 | anode via la résistance `r2`, cathode à GND |
| Lampe de la chambre | `led1` (magenta) | GPIO 33 | anode via la résistance `r1`, cathode à GND |
| Ventilateur | `relay1` (module relais) | GPIO 14 (IN) | alimenté en 3V3 |
| Voyant du relais | `led3` (bleue) | via le relais | 3V3 -> COM, NO -> résistance `r3` -> LED -> GND |
| Porte | `servo1` | GPIO 13 (PWM) | alimenté en 5V |
| Alarme | `bz1` (buzzer) | GPIO 12 | l'autre borne à GND |

Remarque : dans le diagramme, `led2` est la lampe du salon et `led1` celle de la chambre (l'ordre des numéros est inversé par rapport aux pièces).

## Autres liaisons

- Moniteur série : `esp:TX` -> `$serialMonitor:RX` et `esp:RX` -> `$serialMonitor:TX`.
- Toutes les masses sont sur `esp:GND.1`.