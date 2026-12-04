import network
import time
from machine import Pin
import ujson
import urequests

SSID = "Wokwi-GUEST"
PASSWORD = ""

API_KEY = "AIzaSyBHluSZmoLD4u38XMkFPJZd8TqR45pGQZs"
DATABASE_URL = "https://iot-projectkel-default-rtdb.asia-southeast1.firebasedatabase.app/"
DATA_PATH = "/iot/pir.json"

EMAIL = "kael@gmail.com"
PASSWORD_AUTH = "mikroskil"

led = Pin(21, Pin.OUT)
pir = Pin(14, Pin.IN)

print("Connecting WIFI...", end="")

sta = network.WLAN(network.STA_IF)
sta.active(True)
sta.connect(SSID, PASSWORD)

while not sta.isconnected():
    print(".", end="")
    time.sleep(0.2)

print("\nConnected")
print("IP:", sta.ifconfig()[0])

def firebase_login():
    url = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=" + API_KEY

    payload = {
        "email": EMAIL,
        "password": PASSWORD_AUTH,
        "returnSecureToken": True
    }

    r = None

    try:
        r = urequests.post(
            url,
            data=ujson.dumps(payload),
            headers={"Content-Type": "application/json"}
        )

        data = r.json()

        if "idToken" in data:
            print("Firebase login berhasil.")
            return data["idToken"]

        print("Login gagal:", data)

    except Exception as e:
        print("Login error:", e)

    finally:
        if r:
            r.close()

    return None

ID_TOKEN = firebase_login()

def send_pir_status(motion, led_state, event):
    if not ID_TOKEN:
        return

    url = DATABASE_URL + DATA_PATH + "?auth=" + ID_TOKEN

    payload = {
        "motion": motion,
        "led": "ON" if led_state else "OFF",
        "timeout_seconds": 10,
        "event": event
    }

    r = None

    try:
        r = urequests.put(
            url,
            data=ujson.dumps(payload),
            headers={"Content-Type": "application/json"}
        )

        print("Upload Firebase:", r.text)

    except Exception as e:
        print("Gagal mengirim Firebase:", e)

    finally:
        if r:
            r.close()

print("Starting PIR system...")

led.off()

led_state = False
last_motion_time = time.ticks_ms()
last_pir_state = 0

if ID_TOKEN:
    print("ESP32 terhubung dengan Firebase")
    send_pir_status(False, False, "system_started")
else:
    print("Firebase belum terhubung")

while True:

    current_motion = pir.value()
    current_time = time.ticks_ms()

    if current_motion == 1:

        last_motion_time = current_time

        if led_state == False:
            led.on()
            led_state = True
            print("Gerakan terdeteksi - LED ON")

        if last_pir_state == 0:
            send_pir_status(True, led_state, "motion_detected")

    else:

        if last_pir_state == 1:
            print("Tidak ada gerakan, menghitung 10 detik...")
            send_pir_status(False, led_state, "waiting_10_seconds")

        if led_state:
            elapsed = time.ticks_diff(
                current_time,
                last_motion_time
            )

            if elapsed >= 10000:
                led.off()
                led_state = False

                print("10 detik tanpa gerakan - LED OFF")

                send_pir_status(
                    False,
                    led_state,
                    "no_motion_10_seconds"
                )

    last_pir_state = current_motion

    time.sleep_ms(100)
