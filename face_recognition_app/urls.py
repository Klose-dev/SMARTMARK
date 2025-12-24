from django.urls import path
from . import views

urlpatterns = [
    path('capture/', views.capture_face_image, name='capture_face_image'),
    path('delete/<int:pk>/', views.delete_face_encoding, name='delete_face_encoding'),
]