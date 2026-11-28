import cv2
import requests
import numpy as np
import time
from pyzbar.pyzbar import decode

# 1. Replace with your ESP32-CAM IP from Arduino Serial Monitor
ESP32_IP = "http://YOUR_ESP32_CAM_IP_ADDRESS"
CAPTURE_URL = f"{ESP32_IP}/capture"
GREEN_LED_URL = f"{ESP32_IP}/green"
RED_LED_URL = f"{ESP32_IP}/red"
OFF_LED_URL = f"{ESP32_IP}/off"

# 2. Replace with your Firebase Realtime Database URL + /esp32_scanner/latest_scan.json
FIREBASE_DB_URL = "https://YOUR_FIREBASE_PROJECT.firebaseio.com/esp32_scanner/latest_scan.json"

def send_to_website_and_wait(qr_link):
    payload = {
        "qrLink": qr_link,
        "status": "pending",
        "timestamp": int(time.time() * 1000)
    }

    requests.put(FIREBASE_DB_URL, json=payload, timeout=10)
    print(f"[SENT TO WEBSITE]: {qr_link}")
    print("[WAITING FOR WEBSITE VERIFICATION...]")

    for _ in range(40):
        time.sleep(0.5)

        res = requests.get(FIREBASE_DB_URL, timeout=10).json()

        if res:
            status = str(res.get("status", "")).lower().strip()
            print("[FIREBASE STATUS]:", status)

            if status == "valid":
                return True

            if status == "invalid":
                return False

    print("[TIMEOUT] Website did not respond.")
    return False


def trigger_led(is_valid):
    try:
        if is_valid:
            print(">>> VALID TICKET -> GREEN LED ON")
            requests.get(GREEN_LED_URL, timeout=5)
        else:
            print(">>> INVALID TICKET -> RED LED ON")
            requests.get(RED_LED_URL, timeout=5)

        # Keep the result LED ON for 3 seconds
        time.sleep(3)

        # Turn both LEDs OFF
        requests.get(OFF_LED_URL, timeout=5)
        print(">>> LEDs OFF")

    except Exception as e:
        print(f"[ESP32 LED ERROR]: {e}")

def main():
    print("ESP32-CAM to Website Bridge Started. Press 'q' to quit.")
    last_scanned = ""
    last_time = 0

    while True:
        try:
            res = requests.get(CAPTURE_URL, timeout=5)
            if res.status_code == 200:
                img_arr = np.asarray(bytearray(res.content), dtype=np.uint8)
                frame = cv2.imdecode(img_arr, cv2.IMREAD_COLOR)

                for obj in decode(frame):
                    qr_link = obj.data.decode("utf-8").strip()
                    if qr_link != last_scanned or (time.time() - last_time) > 5:
                        print(f"\n[QR SCANNED]: {qr_link}")
                        is_valid = send_to_website_and_wait(qr_link)
                        trigger_led(is_valid)
                        last_scanned = qr_link
                        last_time = time.time()

                cv2.imshow("ESP32-CAM Driver Feed", frame)

            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        except Exception as e:
            print(f"Waiting for ESP32-CAM... ({e})")
            time.sleep(2)

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()



