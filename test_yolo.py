import requests
import cv2
import numpy as np
from ultralytics import YOLO

MODEL_PATH = "best.pt"
CAMERA_URL = "http://192.168.29.43/capture"

print("Loading YOLO model...")

model = YOLO(MODEL_PATH)

print("Getting image from ESP32-CAM...")

response = requests.get(CAMERA_URL, timeout=10)

image_array = np.frombuffer(response.content, dtype=np.uint8)
image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

if image is None:
    print("❌ Could not read image from ESP32-CAM")
    exit()

print("✅ Image received")
print("Image size:", image.shape)

print("Running YOLO detection...")

results = model.predict(
    source=i
    mage,
    conf=0.05,
    verbose=False
)

print("✅ Detection completed")

for result in results:

    # Save image with YOLO boxes
    annotated_image = result.plot()

    cv2.imwrite(
        "yolo_result.jpg",
        annotated_image
    )

    for box in result.boxes:

        class_id = int(box.cls[0])
        confidence = float(box.conf[0])

        class_name = model.names[class_id]

        print(
            f"Detected: {class_name} | "
            f"Confidence: {confidence * 100:.1f}%"
        )

print("✅ Result image saved as yolo_result.jpg")