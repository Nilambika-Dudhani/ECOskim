import os
import django
import time

# -------------------------------
# Django setup
# -------------------------------

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "Ecoskim_project.settings"
)

django.setup()


# -------------------------------
# Imports
# -------------------------------

from ultralytics import YOLO
import requests
import cv2
import numpy as np

from dashboard.models import WasteDetection


# -------------------------------
# YOLO model
# -------------------------------

MODEL_PATH = "best.pt"

# ESP32-CAM capture URL
CAMERA_URL = "http://192.168.0.104/capture"


print("Loading YOLO model...")

model = YOLO(MODEL_PATH)

print("YOLO model loaded successfully!")
print("Camera URL:", CAMERA_URL)


# -------------------------------
# Detection cooldown
# -------------------------------

# Stores the last time each waste type was saved
last_saved = {}

# Wait 5 seconds before saving
# the same waste type again
COOLDOWN_SECONDS = 5


# -------------------------------
# Continuous detection loop
# -------------------------------

while True:

    print("\nGetting image from ESP32-CAM...")

    try:

        # -------------------------------
        # Get image from ESP32-CAM
        # -------------------------------

        response = requests.get(
            CAMERA_URL,
            timeout=10
        )

        # Convert received data into image
        image_array = np.frombuffer(
            response.content,
            dtype=np.uint8
        )

        image = cv2.imdecode(
            image_array,
            cv2.IMREAD_COLOR
        )

        # Check image
        if image is None:

            print("❌ Could not read image")

            continue

        print("✅ Image received")
        print("Image size:", image.shape)


        # -------------------------------
        # Run YOLO detection
        # -------------------------------

        results = model.predict(
            source=image,
            conf=0.25,
            verbose=False
        )

        print("✅ YOLO detection completed")


        detected = False


        # -------------------------------
        # Process detections
        # -------------------------------

        for result in results:

            for box in result.boxes:

                # -------------------------------
                # Get class ID
                # -------------------------------

                class_id = int(
                    box.cls[0]
                )


                # -------------------------------
                # Get confidence
                # -------------------------------

                confidence = float(
                    box.conf[0]
                )


                # -------------------------------
                # Get class name
                # -------------------------------

                class_name = model.names[
                    class_id
                ]


                # -------------------------------
                # Classification
                # -------------------------------

                if class_name in [
                    "organic",
                    "paper",
                    "carton"
                ]:

                    classification = "Biodegradable"

                else:

                    classification = "Harmful"


                # -------------------------------
                # Map YOLO class
                # to dashboard waste type
                # -------------------------------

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


                # -------------------------------
                # Display detection
                # -------------------------------

                print(
                    f"Detected: {class_name} | "
                    f"Type: {waste_type} | "
                    f"Confidence: "
                    f"{confidence * 100:.1f}% | "
                    f"Classification: "
                    f"{classification}"
                )


                detected = True


                # -------------------------------
                # Check cooldown
                # -------------------------------

                current_time = time.time()

                last_time = last_saved.get(
                    class_name,
                    0
                )


                if (
                    current_time - last_time
                    >= COOLDOWN_SECONDS
                ):

                    # -------------------------------
                    # Save detection to database
                    # -------------------------------

                    WasteDetection.objects.create(

                        waste_name=class_name.title(),

                        waste_type=waste_type,

                        confidence=confidence * 100,

                        classification=classification

                    )


                    # Update last saved time
                    last_saved[class_name] = (
                        current_time
                    )


                    print(
                        "✅ Detection saved "
                        "to database"
                    )


                else:

                    print(
                        "⏳ Detection skipped "
                        "(cooldown active)"
                    )


        # -------------------------------
        # No detection
        # -------------------------------

        if not detected:

            print(
                "No waste detected"
            )


    except Exception as e:

        print(
            "❌ Error:",
            e
        )