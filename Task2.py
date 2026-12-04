import network
import time
from machine import Pin
import dht
import ujson
import urequests

SSID = "Wokwi-GUEST"
PASSWORD = ""

API_KEY = "AIzaSyBHluSZmoLD4u38XMkFPJZd8TqR45pGQZs"
DATABASE_URL = "https://iot-projectkel-default-rtdb.asia-southeast1.firebasedatabase.app/"
DATA_PATH = "/iot/dht22.json"

EMAIL = "kael@gmail.com"
PASSWORD_AUTH = "mikroskil"

ledr = Pin(21, Pin.OUT)
ledh = Pin(19, Pin.OUT)

sensor = dht.DHT22(Pin(14))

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

    try:
        r = urequests.post(
            url,
            data=ujson.dumps(payload),
            headers={"Content-Type": "application/json"}
        )

        data = r.json()
        r.close()

        if "idToken" in data:
            print("Firebase login berhasil.")
            return data["idToken"]

        print("Login gagal:", data)

    except Exception as e:
        print("Login error:", e)

    return None

ID_TOKEN = firebase_login()

def send_sensor_data(temperature, humidity, state_red, state_green):
    if not ID_TOKEN:
        return

    url = DATABASE_URL + DATA_PATH + "?auth=" + ID_TOKEN

    payload = {
        "temperature": temperature,
        "humidity": humidity,
        "ledr": state_red,
        "ledh": state_green,
        "firebase": "CONNECTED"
    }

    try:
        r = urequests.put(
            url,
            data=ujson.dumps(payload),
            headers={"Content-Type": "application/json"}
        )

        print("Upload Firebase:", r.text)
        r.close()

    except Exception as e:
        print("Gagal mengirim Firebase:", e)

print("Starting DHT22 system...")

ledr.off()
ledh.off()

if ID_TOKEN:
    print("ESP32 terhubung dengan Firebase")
    ledr.on()
    time.sleep(1)
    ledr.off()
else:
    print("Firebase belum terhubung")

while True:
    try:
        sensor.measure()

        temperature = round(sensor.temperature(), 1)
        humidity = round(sensor.humidity(), 1)

        if temperature > 50:
            ledr.on()
            state_red = "ON"
        else:
            ledr.off()
            state_red = "OFF"

        if humidity > 50:
            ledh.on()
            state_green = "ON"
        else:
            ledh.off()
            state_green = "OFF"

        print("----------------------")
        print("Temperature:", temperature, "C")
        print("Humidity:", humidity, "%")
        print("LED Merah:", state_red)
        print("LED Hijau:", state_green)

        send_sensor_data(
            temperature,
            humidity,
            state_red,
            state_green
        )

    except Exception as e:
        print("Sensor error:", e)

    time.sleep(2)
