import network
import time
import ujson
from machine import Pin

led = Pin("LED", Pin.OUT)
led.value(0) # Startujeme zhasnuto

# Načtení konfigurace
try:
    with open('config.json', 'r') as f:
        config = ujson.load(f)
except Exception as e:
    print("CHYBA: Nelze načíst config.json", e)
    config = {}

def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    
    # 1. POKUS: Domácí WiFi z configu
    ssid_primary = config.get('wifi_ssid', '')
    pass_primary = config.get('wifi_pass', '')
    
    print(f"Boot: Připojuji k primární WiFi '{ssid_primary}'...")
    wlan.connect(ssid_primary, pass_primary)
    
    # Čekáme 30 sekund
    max_wait = 30
    while max_wait > 0:
        if wlan.status() == 3: # 3 = LINK_UP (Připojeno)
            break
        max_wait -= 1
        print(f"Čekám na WiFi... {max_wait}s")
        time.sleep(1)
        
    # Kontrola připojení
    if wlan.status() == 3:
        print("ÚSPĚCH: Připojeno k primární WiFi")
        print("IP:", wlan.ifconfig()[0])
        # 3x Rychlé bliknutí na znamení úspěchu
        for _ in range(3):
            led.value(1); time.sleep(0.1); led.value(0); time.sleep(0.1)
        return

    # 2. POKUS: Fallback (Hotspot) - pokud primární selhala
    print("\nVAROVÁNÍ: Primární WiFi selhala. Zkouším záložní Hotspot...")
    ssid_backup = "MajitelAfriky"
    pass_backup = "lolopolo"
    
    wlan.disconnect()
    wlan.connect(ssid_backup, pass_backup)
    
    # Čekáme dalších 30 sekund na hotspot
    max_wait = 30
    while max_wait > 0:
        if wlan.status() == 3:
            break
        max_wait -= 1
        print(f"Čekám na Hotspot... {max_wait}s")
        time.sleep(1)
        
    if wlan.status() == 3:
        print("ÚSPĚCH: Připojeno k Hotspotu (Záchranný režim)")
        print("IP:", wlan.ifconfig()[0])
        # Dlouhé bliknutí
        led.value(1); time.sleep(1); led.value(0)
    else:
        print("CHYBA: Nepodařilo se připojit ani k Hotspotu.")
        # SOS blikání (nekonečná smyčka, dál program nepustíme)
        while True:
            led.toggle()
            time.sleep(0.2)

# Spustit logiku
connect_wifi()