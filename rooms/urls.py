from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("api/rooms/", views.room_list, name="room-list"),
    path("api/bookings/", views.booking_collection, name="booking-collection"),
    path("api/bookings/<int:pk>/", views.booking_detail, name="booking-detail"),
]
