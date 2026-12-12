from django.contrib import admin

from .models import Booking, Room


@admin.register(Room)


class RoomAdmin(admin.ModelAdmin):
    list_display = ("number", "capacity", "equipment")
    search_fields = ("number", "equipment")


@admin.register(Booking)


class BookingAdmin(admin.ModelAdmin):
    list_display = ("room", "date", "start_time", "end_time", "teacher_name")
    list_filter = ("room", "date")
    search_fields = ("teacher_name",)
