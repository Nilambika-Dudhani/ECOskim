from django.shortcuts import render,redirect
from django.db.models import Avg

from urllib.request import urlopen
from urllib.error import URLError
from django.http import JsonResponse

import json
from ultralytics import YOLO
from .models import WasteDetection
from django.http import StreamingHttpResponse
from django.views.decorators.http import require_GET

from .yolo_stream import generate_detected_frames


# =========================================================
# ESP32 IP ADDRESS
# =========================================================

CAMERA_IP = "10.234.69.134"
ESP32_IP = "10.234.69.63"


# =========================================================
# DASHBOARD
# =========================================================

def dashboard(request):

    # --------------------------------
    # Latest YOLO detection
    # --------------------------------

    latest_detection = WasteDetection.objects.order_by(
        '-detected_at'
    ).first()


    # --------------------------------
    # Dashboard statistics
    # --------------------------------

    total_waste = WasteDetection.objects.count()

    biodegradable_waste = WasteDetection.objects.filter(
        classification="Biodegradable"
    ).count()

    harmful_waste = WasteDetection.objects.filter(
        classification="Harmful"
    ).count()


    # --------------------------------
    # Waste type counts
    # --------------------------------

    plastic_waste = WasteDetection.objects.filter(
        waste_type="Plastic"
    ).count()

    paper_waste = WasteDetection.objects.filter(
        waste_type="Paper"
    ).count()

    metal_waste = WasteDetection.objects.filter(
        waste_type="Metal"
    ).count()

    organic_waste = WasteDetection.objects.filter(
        waste_type="Organic"
    ).count()


    # --------------------------------
    # Waste composition percentages
    # --------------------------------

    plastic_percentage = (
        plastic_waste / total_waste * 100
    ) if total_waste else 0

    paper_percentage = (
        paper_waste / total_waste * 100
    ) if total_waste else 0

    metal_percentage = (
        metal_waste / total_waste * 100
    ) if total_waste else 0

    organic_percentage = (
        organic_waste / total_waste * 100
    ) if total_waste else 0


    # --------------------------------
    # Donut chart cumulative values
    # --------------------------------

    plastic_end = plastic_percentage

    paper_end = (
        plastic_percentage
        + paper_percentage
    )

    metal_end = (
        plastic_percentage
        + paper_percentage
        + metal_percentage
    )

    organic_end = 100


        # --------------------------------
        # ESP32 controller status
        # --------------------------------

        # --------------------------------
    # ESP32-CAM status
    # --------------------------------

    try:
        response = urlopen(
            f"http://{CAMERA_IP}/capture",
            timeout=3
        )

        camera_status = "online"
        response.close()

    except Exception:
        camera_status = "offline"


    # --------------------------------
    # ESP32-WROOM status
    # --------------------------------

    try:
        response = urlopen(
            f"http://{ESP32_IP}/status",
            timeout=3
        )

        data = json.loads(response.read().decode())
        response.close()

        esp32_status = (
            "online" if data.get("online") is True else "offline"
        )

    except Exception:
        esp32_status = "offline"

    # --------------------------------
    # Send data to dashboard
    # --------------------------------

    return render(
        request,
        'dashboard.html',
        {# ESP32
            'esp32_status': esp32_status,
            'camera_status': camera_status,

            # Latest detection
            'latest_detection': latest_detection,

            # Dashboard statistics
            'total_waste': total_waste,
            'biodegradable_waste': biodegradable_waste,
            'harmful_waste': harmful_waste,

            # Waste counts
            'plastic_waste': plastic_waste,
            'paper_waste': paper_waste,
            'metal_waste': metal_waste,
            'organic_waste': organic_waste,

            # Waste percentages
            'plastic_percentage': round(
                plastic_percentage, 1
            ),

            'paper_percentage': round(
                paper_percentage, 1
            ),

            'metal_percentage': round(
                metal_percentage, 1
            ),

            'organic_percentage': round(
                organic_percentage, 1
            ),

            # Donut chart values
            'plastic_end': round(
                plastic_end, 1
            ),

            'paper_end': round(
                paper_end, 1
            ),

            'metal_end': round(
                metal_end, 1
            ),

            'organic_end': organic_end,
        }
    )

def dashboard_data(request):

    latest_detection = WasteDetection.objects.order_by(
        '-detected_at'
    ).first()

    total_waste = WasteDetection.objects.count()

    biodegradable_waste = WasteDetection.objects.filter(
        classification="Biodegradable"
    ).count()

    harmful_waste = WasteDetection.objects.filter(
        classification="Harmful"
    ).count()

    plastic_waste = WasteDetection.objects.filter(
        waste_type="Plastic"
    ).count()

    paper_waste = WasteDetection.objects.filter(
        waste_type="Paper"
    ).count()

    metal_waste = WasteDetection.objects.filter(
        waste_type="Metal"
    ).count()

    organic_waste = WasteDetection.objects.filter(
        waste_type="Organic"
    ).count()

    return JsonResponse({
        "total_waste": total_waste,
        "biodegradable_waste": biodegradable_waste,
        "harmful_waste": harmful_waste,

        "plastic_waste": plastic_waste,
        "paper_waste": paper_waste,
        "metal_waste": metal_waste,
        "organic_waste": organic_waste,

        "latest_detection": (
            latest_detection.waste_name
            if latest_detection
            else None
        ),
    })
# =========================================================
# SEND ESP32 MOVEMENT COMMAND
# =========================================================


def send_command(request):

    # SPEED CONTROL
    speed = request.GET.get("speed")

    if speed in ["1", "2", "3"]:

        try:
            response = urlopen(
                f"http://{ESP32_IP}/command?move={speed}",
                timeout=3
            )

            response.read()
            response.close()

            request.session["current_speed"] = speed

        except URLError:
            request.session["motor_error"] = "ESP32 OFFLINE"

        return redirect("dashboard")

    # MOVEMENT CONTROL
    command = request.GET.get("move", "S").upper()

    if command not in ["F", "B", "L", "R", "S"]:
        return redirect("dashboard")

    try:
        response = urlopen(
            f"http://{ESP32_IP}/command?move={command}",
            timeout=3
        )

        response.read()
        response.close()

        request.session["current_command"] = command

    except URLError:
        request.session["motor_error"] = "ESP32 OFFLINE"

    return redirect("dashboard")

# =========================================================
# LIVE MONITORING
# =========================================================

def live_monitoring(request):

    camera_status = "offline"

    try:
        response = urlopen(
            "http://10.234.69.134/capture",
            timeout=2
        )

        if response.status == 200:
            camera_status = "online"

        response.close()

    except Exception:
        camera_status = "offline"

    return render(
        request,
        'live_monitoring.html',
        {
            'camera_status': camera_status
        }
    )


# =========================================================
# DETECTION HISTORY
# =========================================================

def detection_history(request):

    detections = WasteDetection.objects.all().order_by(
        "-detected_at"
    )


    return render(
        request,
        "detection_history.html",
        {
            "detections": detections
        }
    )

def detection_history_data(request):

    detections = WasteDetection.objects.all().order_by(
        '-detected_at'
    )

    data = []

    for detection in detections:

        data.append({
            'date': detection.detected_at.strftime('%d %b %Y'),
            'time': detection.detected_at.strftime('%H:%M:%S'),
            'waste_name': detection.waste_name,
            'waste_type': detection.waste_type,
            'confidence': round(detection.confidence, 1),
            'classification': detection.classification,
        })

    return JsonResponse({
        'detections': data
    })

# =========================================================
# ADD DEMO DATA
# =========================================================

def add_demo_data(request):

    WasteDetection.objects.all().delete()


    WasteDetection.objects.create(
        waste_name="Plastic Bottle",
        waste_type="Plastic",
        confidence=94,
        classification="Harmful"
    )


    WasteDetection.objects.create(
        waste_name="Paper",
        waste_type="Paper",
        confidence=91,
        classification="Biodegradable"
    )


    WasteDetection.objects.create(
        waste_name="Metal Can",
        waste_type="Metal",
        confidence=88,
        classification="Harmful"
    )


    WasteDetection.objects.create(
        waste_name="Organic Waste",
        waste_type="Organic",
        confidence=96,
        classification="Biodegradable"
    )


    WasteDetection.objects.create(
        waste_name="Plastic Bag",
        waste_type="Plastic",
        confidence=92,
        classification="Harmful"
    )


    return render(
        request,
        "dashboard.html"
    )


# =========================================================
# ANALYTICS
# =========================================================

def analytics(request):

    # -----------------------------------------------------
    # GET ALL DETECTION RECORDS
    # -----------------------------------------------------

    detections = WasteDetection.objects.all()


    # -----------------------------------------------------
    # TOTAL WASTE
    # -----------------------------------------------------

    total_waste = detections.count()


    # -----------------------------------------------------
    # CLASSIFICATION COUNTS
    # -----------------------------------------------------

    harmful_waste = detections.filter(
        classification="Harmful"
    ).count()


    biodegradable_waste = detections.filter(
        classification="Biodegradable"
    ).count()


    # -----------------------------------------------------
    # WASTE TYPE COUNTS
    # -----------------------------------------------------

    plastic_waste = detections.filter(
        waste_type="Plastic"
    ).count()


    metal_waste = detections.filter(
        waste_type="Metal"
    ).count()


    paper_waste = detections.filter(
        waste_type="Paper"
    ).count()


    organic_waste = detections.filter(
        waste_type="Organic"
    ).count()


    # -----------------------------------------------------
    # AVERAGE DETECTION CONFIDENCE
    # -----------------------------------------------------

    average_confidence = detections.aggregate(
        Avg("confidence")
    )["confidence__avg"]


    if average_confidence is None:

        average_confidence = 0


    # -----------------------------------------------------
    # WASTE COMPOSITION PERCENTAGES
    # -----------------------------------------------------

    if total_waste:

        plastic_percentage = (
            plastic_waste / total_waste
        ) * 100


        paper_percentage = (
            paper_waste / total_waste
        ) * 100


        metal_percentage = (
            metal_waste / total_waste
        ) * 100


        organic_percentage = (
            organic_waste / total_waste
        ) * 100

    else:

        plastic_percentage = 0

        paper_percentage = 0

        metal_percentage = 0

        organic_percentage = 0


    # -----------------------------------------------------
    # DONUT CHART CUMULATIVE VALUES
    # -----------------------------------------------------

    plastic_end = plastic_percentage


    paper_end = (
        plastic_percentage
        + paper_percentage
    )


    metal_end = (
        plastic_percentage
        + paper_percentage
        + metal_percentage
    )


    # -----------------------------------------------------
    # SEND DATA TO ANALYTICS PAGE
    # -----------------------------------------------------

    return render(
        request,
        "analytics.html",
        {

            # Summary cards

            "total_waste": total_waste,

            "harmful_waste": harmful_waste,

            "biodegradable_waste": biodegradable_waste,

            "average_confidence": round(
                average_confidence,
                1
            ),


            # Waste type counts

            "plastic_waste": plastic_waste,

            "metal_waste": metal_waste,

            "paper_waste": paper_waste,

            "organic_waste": organic_waste,


            # Waste type percentages

            "plastic_percentage": round(
                plastic_percentage,
                1
            ),

            "paper_percentage": round(
                paper_percentage,
                1
            ),

            "metal_percentage": round(
                metal_percentage,
                1
            ),

            "organic_percentage": round(
                organic_percentage,
                1
            ),


            # Donut chart values

            "plastic_end": round(
                plastic_end,
                1
            ),

            "paper_end": round(
                paper_end,
                1
            ),

            "metal_end": round(
                metal_end,
                1
            ),

        }
    )

# =========================================================
# ESP32 DEVICE STATUS
# =========================================================

def device_status(request):

    # Check ESP32-CAM
    try:
        response = urlopen(
            f"http://{CAMERA_IP}/capture",
            timeout=5
        )
        camera_status = "online"
        response.close()

    except Exception:
        camera_status = "offline"

    # Check ESP32-WROOM
    try:
        response = urlopen(
            f"http://{ESP32_IP}/status",
            timeout=5
        )
        esp32_status = "online"
        response.close()

    except Exception:
        esp32_status = "offline"

    return JsonResponse({
        "camera_status": camera_status,
        "esp32_status": esp32_status
    })

# =========================================
# YOLO LIVE VIDEO FEED
# =========================================

@require_GET
def video_feed(request):

    response = StreamingHttpResponse(
        generate_detected_frames(),
        content_type="multipart/x-mixed-replace; boundary=frame"
    )

    response["Cache-Control"] = "no-cache, no-store"

    return response