
import os
import time
import threading
import requests
import cv2
import numpy as np

from django.conf import settings
from ultralytics import YOLO
from dashboard.models import WasteDetection


# =========================================
# CAMERA CONFIGURATION
# =========================================

CAMERA_URL = "http://10.234.69.134/capture"


# =========================================
# YOLO MODEL
# =========================================

MODEL_PATH = os.path.join(
    settings.BASE_DIR,
    "best.pt"
)

model = YOLO(MODEL_PATH)

print("ECOskim YOLO model loaded successfully!")


# =========================================
# DETECTION COOLDOWN
# =========================================

last_saved = {}

COOLDOWN_SECONDS = 5

database_lock = threading.Lock()


# =========================================
# WASTE CLASSIFICATION
# =========================================

def classify_waste(class_name):

    if class_name in [
        "organic",
        "paper",
        "carton"
    ]:

        classification = "Biodegradable"

    else:

        classification = "Harmful"


    if class_name in [
        "bottle",
        "plastic"
    ]:

        waste_type = "Plastic"

    elif class_name in [
        "carton",
        "paper"
    ]:

        waste_type = "Paper"

    elif class_name == "metal":

        waste_type = "Metal"

    elif class_name == "organic":

        waste_type = "Organic"

    else:

        waste_type = class_name.title()


    return waste_type, classification


# =========================================
# SAVE DETECTION TO DATABASE
# =========================================

def save_detection(class_name, confidence):

    current_time = time.time()

    with database_lock:

        last_time = last_saved.get(
            class_name,
            0
        )

        if (
            current_time - last_time
            < COOLDOWN_SECONDS
        ):

            return

        try:

            waste_type, classification = classify_waste(
                class_name
            )

            WasteDetection.objects.create(

                waste_name=class_name.title(),

                waste_type=waste_type,

                confidence=confidence * 100,

                classification=classification

            )

            last_saved[class_name] = current_time

            print(
                "Detection saved:",
                class_name
            )

        except Exception as e:

            print(
                "Database save error:",
                e
            )


# =========================================
# GENERATE YOLO DETECTED FRAMES
# =========================================

def generate_detected_frames():

    while True:

        try:

            # Get camera image
            response = requests.get(
                CAMERA_URL,
                timeout=5
            )

            response.raise_for_status()

            image_array = np.frombuffer(
                response.content,
                dtype=np.uint8
            )

            frame = cv2.imdecode(
                image_array,
                cv2.IMREAD_COLOR
            )

            response.close()

            if frame is None:

                time.sleep(0.1)

                continue


            # Run YOLO
            results = model.predict(
                source=frame,
                conf=0.25,
                verbose=False
            )


            # Process detected objects
            for result in results:

                for box in result.boxes:

                    class_id = int(box.cls[0])

                    confidence = float(box.conf[0])

                    class_name = model.names[class_id]

                    print(
                        f"Detected: {class_name} | "
                        f"Confidence: {confidence * 100:.1f}%"
                    )

                    save_detection(
                        class_name,
                        confidence
                    )


            # Draw bounding boxes and labels
            annotated_frame = results[0].plot()


            # Convert to JPEG
            success, buffer = cv2.imencode(
                ".jpg",
                annotated_frame
            )

            if not success:

                continue


            frame_bytes = buffer.tobytes()


            # Send processed frame to browser
            yield (

                b"--frame\r\n"

                b"Content-Type: image/jpeg\r\n\r\n"

                + frame_bytes

                + b"\r\n"

            )

            time.sleep(0.05)


        except Exception as e:

            print(
                "YOLO stream error:",
                e
            )

            time.sleep(1)
