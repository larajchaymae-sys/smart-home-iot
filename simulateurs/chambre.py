#!/usr/bin/env python3
"""Simulateur de la piece "chambre" (partie A3 du mini-projet Smart Home Dashboard).

Publie toutes les N secondes : temperature, humidite, luminosite (0 a 100) et presence (0/1)
sur <prefixe>/maison/chambre/... , en texte simple, sans unite.
La lampe de la chambre est geree par l'ESP32 (Wokwi) : ce script ne touche pas a lampe1.

Exemples :
  python simulateurs/chambre.py
  python simulateurs/chambre.py --scenario chaleur
  python simulateurs/chambre.py --scenario anomalie --stable 300 --pic 8
  python simulateurs/chambre.py --broker localhost --interval 5
"""
import argparse
import math
import random
import sys
import threading
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


def lire_arguments():
    p = argparse.ArgumentParser(description="Simulateur de la chambre (MQTT)")
    p.add_argument("--broker", default="localhost", help="adresse du broker (defaut : localhost)")
    p.add_argument("--port", type=int, default=1883, help="port MQTT (defaut : 1883)")
    p.add_argument("--prefix", default="tdia2-chaymae-oumayma", help="prefixe de groupe des topics")
    p.add_argument("--piece", default="chambre", help="nom de la piece (defaut : chambre)")
    p.add_argument("--interval", type=float, default=2.0, help="secondes entre deux mesures (defaut : 2)")
    p.add_argument(
        "--scenario",
        choices=["normal", "chaleur", "presence", "nuit", "anomalie"],
        default="normal",
        help="chaleur : 35 C ; presence : presence=1 en continu ; nuit : luminosite 5 ; anomalie : temperature stable puis un pic unique",
    )
    p.add_argument("--stable", type=float, default=300.0, help="anomalie : duree de la phase stable en secondes (defaut : 300)")
    p.add_argument("--pic", type=float, default=8.0, help="anomalie : amplitude du pic en degres C (defaut : 8)")
    p.add_argument("--duree-pic", type=float, default=6.0, help="anomalie : duree du pic en secondes (defaut : 6)")
    p.add_argument("--graine", type=int, default=42, help="anomalie : graine du bruit aleatoire (defaut : 42)")
    return p.parse_args()


def main():
    a = lire_arguments()
    base = f"{a.prefix}/maison/{a.piece}"
    connecte = threading.Event()

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f"{a.prefix}-{a.piece}-sim")
    client.reconnect_delay_set(min_delay=1, max_delay=30)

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
        print("Pas de reponse du broker apres 10 s, arret.")
        client.loop_stop()
        return 1

    print(f"Topics : {base}/temperature, humidite, luminosite, presence (scenario : {a.scenario})")
    print("Ctrl+C pour arreter.")

    t0 = time.time()
    if a.scenario == "anomalie":
        random.seed(a.graine)
    n = 0
    pic_annonce = False
    pic_termine = False
    presence = 0
    derniere_pub_presence = 0.0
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
                temperature = 21 + random.uniform(-0.1, 0.1)
                t_sim = n * a.interval
                if a.stable <= t_sim < a.stable + a.duree_pic:
                    temperature += a.pic
                    if not pic_annonce:
                        pic_annonce = True
                        instant = datetime.now(timezone.utc)
                        local = instant.astimezone()
                        print(f">>> DEBUT DU PIC (+{a.pic:g} C) : {local:%H:%M:%S}.{local.microsecond // 1000:03d} heure locale, {instant:%H:%M:%S}.{instant.microsecond // 1000:03d} UTC")
                elif pic_annonce and not pic_termine:
                    pic_termine = True
                    print(">>> FIN DU PIC : retour a la temperature stable.")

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
            n += 1
            time.sleep(a.interval)
    except KeyboardInterrupt:
        print("Arret demande.")
    finally:
        client.loop_stop()
        client.disconnect()
    return 0


if __name__ == "__main__":
    sys.exit(main())