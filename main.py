import time
import ujson
import ubinascii
import struct
import neopixel
from machine import Pin, unique_id, reset
from umqtt.simple import MQTTClient

# --- HARDWARE NASTAVENÍ ---
LED_PIN = 6       # GP6
NUM_LEDS = 64     # 8x8 matice

# --- LIMIT JASU ---
# 1.0 = 100% (cca 3.8 A - nebezpečné pro tenké dráty)
# 0.5 = 50%  (cca 1.9 A - tvůj nový limit pro 20W zdroj)
BRIGHTNESS = 0.5 

# Inicializace LED pásku
np = neopixel.NeoPixel(Pin(LED_PIN), NUM_LEDS)

# Načtení configu
try:
    with open('config.json', 'r') as f:
        config = ujson.load(f)
except:
    config = {}

# Funkce pro bezpečný zápis s aplikací jasu
def set_pixel(index, r, g, b):
    if 0 <= index < NUM_LEDS:
        # Aplikace limitu jasu (vždy se počítá z příchozí hodnoty)
        r = int(r * BRIGHTNESS)
        g = int(g * BRIGHTNESS)
        b = int(b * BRIGHTNESS)
        
        np[index] = (r, g, b)
        np.write()

def clear_matrix():
    np.fill((0, 0, 0))
    np.write()

# --- CALLBACK FUNKCE (Zpracování MQTT) ---
def on_message(topic, msg):
    delka = len(msg)
    
    # 1. Příkaz CLEAR (1 bajt)
    if delka == 1:
        if msg[0] == 255:
            # print("CMD: CLEAR")
            clear_matrix()
            
    # 2. Data PIXELU (4 bajty -> Index, R, G, B)
    elif delka == 4:
        i, r, g, b = struct.unpack("BBBB", msg)
        set_pixel(i, r, g, b)

# --- HLAVNÍ SMYČKA ---
def main():
    # Pro jistotu zhasnout při startu
    clear_matrix()
    
    # Generování ID klienta
    client_id = ubinascii.hexlify(unique_id())
    
    # Ošetření chybějícího configu
    broker = config.get('mqtt_broker', '')
    if not broker:
        print("Chyba: Chybí MQTT Broker v configu!")
        # Rychlé červené blikání jako error kód
        while True:
            np[0] = (50, 0, 0); np.write(); time.sleep(0.1)
            np[0] = (0, 0, 0); np.write(); time.sleep(0.1)

    ssl_params = {"server_hostname": broker}
    
    client = MQTTClient(
        client_id,
        broker,
        port=config.get('mqtt_port', 8883),
        user=config.get('mqtt_user'),
        password=config.get('mqtt_pass'),
        keepalive=60,
        ssl=True,
        ssl_params=ssl_params
    )
    
    client.set_callback(on_message)
    
    try:
        client.connect()
        client.subscribe(config.get('mqtt_topic'))
        print(f"Matrix Ready! (Limit jasu: {int(BRIGHTNESS*100)}% / max ~2A)")
        
        # Testovací startovací sekvence (Zelená -> Modrá -> Zhasnout)
        set_pixel(0, 0, 255, 0)
        time.sleep(0.3)
        set_pixel(0, 0, 0, 255)
        time.sleep(0.3)
        clear_matrix()
        
        while True:
            # Kontrola nových zpráv
            client.check_msg()
            time.sleep(0.005) # Minimální pauza pro stabilitu
            
    except Exception as e:
        print("Kritická chyba:", e)
        time.sleep(5)
        reset() # Restart Pica při ztrátě spojení

if __name__ == "__main__":
    main()