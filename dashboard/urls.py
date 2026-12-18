from django.urls import path
from .views import *

urlpatterns = [
    path('',dashboard,name='dashboard'),
    path('command/',send_command,name="send_command"),
    path('live_monitoring',live_monitoring,name="live_monitoring"),
    path('detection_history/',detection_history,name="detection_history"),
    path('analytics/',analytics,name="analytics"),
    path('add_demo_data/',add_demo_data,name="add_demo_data"),
    path('dashboard-data/', dashboard_data, name='dashboard_data'),
    path('detection_history_data/',detection_history_data,name='detection_history_data'),
    path('device-status/', device_status, name='device_status'),
    path("video_feed/", video_feed, name="video_feed"),

]