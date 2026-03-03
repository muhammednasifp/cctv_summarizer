from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('upload', views.upload_video, name='upload_video'),
    path('status/<str:task_id>', views.get_status, name='get_status'),
    path('download/<str:filename>', views.download_file, name='download_file'),
]
