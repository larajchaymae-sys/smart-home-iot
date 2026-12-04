#!/usr/bin/env python3
"""Simulateur de la piece "chambre" (partie A3 du mini-projet Smart Home Dashboard).

Publie toutes les N secondes : temperature, humidite, luminosite (0 a 100) et presence (0/1)
sur <prefixe>/maison/chambre/... , en texte simple, sans unite.
La lampe de la chambre est geree par l'ESP32 (Wokwi) : ce script ne touche pas a lampe1.

Exemples :
  python simulateurs/chambre.py
  python simulateurs/chambre.py --scenario chaleur
  python simulateurs/chambre.py --scenario anomalie
  python simulateurs/chambre.py --scenario anomalie --stable 20
  python simulateurs/chambre.py --broker localhost --interval 5
  python simulateurs/chambre.py --user simulateur --password MDP2
"""
import argparse
import math
import os
import random
import sys
import threading
import time
from datetime import datetime

import paho.mqtt.client as mqtt

PIC_HAUSSE = 8.0   # degres ajoutes pendant le pic (scenario anomalie)
PIC_DUREE = 6.0    # duree du pic en secondes (scenario anomalie)


def lire_arguments():
    p = argparse.ArgumentParser(description="Simulateur de la chambre (MQTT)")
    p.add_argument("--broker", default="localhost", help="adresse du broker (defaut : localhost)")
    p.add_argument("--port", type=int, default=1883, help="port MQTT (defaut : 1883)")
    p.add_argument("--user", default=os.environ.get("MQTT_USER"),
                   help="utilisateur MQTT (sinon variable MQTT_USER ; vide = connexion anonyme)")
    p.add_argument("--password", default=os.environ.get("MQTT_PASSWORD"),
                   help="mot de passe MQTT (sinon variable MQTT_PASSWORD)")
    p.add_argument("--prefix", default="tdia2-chaymae-oumayma", help="prefixe de groupe des topics")
    p.add_argument("--piece", default="chambre", help="nom de la piece (defaut : chambre)")
    p.add_argument("--interval", type=float, default=2.0, help="secondes entre deux mesures (defaut : 2)")
    p.add_argument(
        "--scenario",
        choices=["normal", "chaleur", "presence", "nuit", "anomalie"],
        default="normal",
        help="chaleur : 35 C ; presence : presence=1 en continu ; nuit : luminosite 5 ; "
             "anomalie : temperature stable puis un pic bref",
    )
    p.add_argument("--stable", type=float, default=300.0,
                   help="anomalie : duree de la phase stable en secondes (defaut : 300)")
    return p.parse_args()


def main():
    a = lire_arguments()
    base = f"{a.prefix}/maison/{a.piece}"
    connecte = threading.Event()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"{a.prefix}-{a.piece}-sim")
    client.reconnect_delay_set(min_delay=1, max_delay=30)
    if a.user:
        client.username_pw_set(a.user, a.password)

    def on_connect(c, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            print(f"Connexion refusee : {reason_code}")
        else:
            print(f"Connecte a {a.broker}:{a.port}")
            connecte.set()

    def on_disconnect(c, userdata, flags, reason_code, properties):
        connecte.clear()
        print("Deconnecte du broker, nouvelle tentative automatique...")

    client.on_connect = on_connect
    client.on_disconnect = on_disconnect

    try:
        client.connect(a.broker, a.port, keepalive=60)
    except OSError as e:
        print(f"Impossible de joindre {a.broker}:{a.port} ({e}). Le Mosquitto local est-il demarre ?")
        return 1
    client.loop_start()
    if not connecte.wait(timeout=10):
        print("Pas de connexion apres 10 s (broker arrete, ou identifiants refuses), arret.")
        client.loop_stop()
        return 1

    print(f"Topics : {base}/temperature, humidite, luminosite, presence (scenario : {a.scenario})")
    if a.scenario == "anomalie":
        print(f"Phase stable de {a.stable:.0f} s, puis pic de +{PIC_HAUSSE:.0f} C pendant {PIC_DUREE:.0f} s.")
    print("Ctrl+C pour arreter.")

    t0 = time.time()
    presence = 0
    derniere_pub_presence = 0.0
    rng = random.Random(42)   # bruit reproductible pour le scenario anomalie
    heure_pic = None
    fin_pic_annoncee = False
    try:
        while True:
            t = time.time() - t0
            temperature = 21 + 2 * math.sin(t / 300) + random.uniform(-0.2, 0.2)
            humidite = 48 + 6 * math.sin(t / 420 + 1) + random.uniform(-0.5, 0.5)
            luminosite = 50 + 45 * math.sin(2 * math.pi * t / 600) + random.uniform(-2, 2)

            if a.scenario == "chaleur":
                temperature = 35 + random.uniform(-0.2, 0.2)
            if a.scenario == "nuit":
                luminosite = 5

            if a.scenario == "anomalie":
                temperature = 21 + rng.uniform(-0.05, 0.05)
                if a.stable <= t < a.stable + PIC_DUREE:
                    temperature += PIC_HAUSSE
                    if heure_pic is None:
                        heure_pic = datetime.now()
                        print(f">>> PIC a {heure_pic:%H:%M:%S} (+{PIC_HAUSSE:.0f} C pendant {PIC_DUREE:.0f} s)")
                elif t >= a.stable + PIC_DUREE and not fin_pic_annoncee:
                    fin_pic_annoncee = True
                    print(">>> Fin du pic, retour a la normale.")

            if a.scenario == "presence":
                nouvelle = 1
            elif presence == 0:
                nouvelle = 1 if random.random() < 0.03 else 0
            else:
                nouvelle = 0 if random.random() < 0.2 else 1

            luminosite = max(0, min(100, luminosite))
            humidite = max(0, min(100, humidite))

            client.publish(f"{base}/temperature", f"{temperature:.1f}")
            client.publish(f"{base}/humidite", f"{humidite:.0f}")
            client.publish(f"{base}/luminosite", f"{luminosite:.0f}")

            maintenant = time.time()
            if nouvelle != presence or maintenant - derniere_pub_presence >= 30:
                presence = nouvelle
                client.publish(f"{base}/presence", str(presence))
                derniere_pub_presence = maintenant

            print(f"T={temperature:.1f} H={humidite:.0f} Lum={luminosite:.0f} Pres={presence}")
            time.sleep(a.interval)
    except KeyboardInterrupt:
        print("Arret demande.")
    finally:
        client.loop_stop()
        client.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())