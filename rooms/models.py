from django.db import models
from django.db.models import F, Q


class Room(models.Model):
    number = models.CharField("Номер", max_length=20, unique=True)
    capacity = models.PositiveIntegerField("Вместимость")
    equipment = models.CharField("Оборудование", max_length=255, blank=True)

    class Meta:
        verbose_name = "аудитория"
        verbose_name_plural = "аудитории"
        ordering = ["number"]
        constraints = [
            models.CheckConstraint(condition=Q(capacity__gt=0), name="room_capacity_positive"),
        ]

    def __str__(self):
        return f"Ауд. {self.number} ({self.capacity} мест)"


class Booking(models.Model):
    room = models.ForeignKey(Room, verbose_name="Аудитория", on_delete=models.CASCADE, related_name="bookings")
    teacher_name = models.CharField("ФИО преподавателя", max_length=150)
    purpose = models.CharField("Цель / комментарий", max_length=255, blank=True)
    date = models.DateField("Дата")
    start_time = models.TimeField("Начало")
    end_time = models.TimeField("Окончание")
    created_at = models.DateTimeField("Создано", auto_now_add=True)

    class Meta:
        verbose_name = "бронирование"
        verbose_name_plural = "бронирования"
        ordering = ["date", "start_time"]
        indexes = [models.Index(fields=["room", "date"])]
        constraints = [
            models.CheckConstraint(condition=Q(start_time__lt=F("end_time")), name="booking_start_before_end"),
        ]

    def __str__(self):
        return f"{self.room.number} {self.date} {self.start_time:%H:%M}–{self.end_time:%H:%M} {self.teacher_name}"
