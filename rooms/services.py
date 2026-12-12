from django.db import transaction

from .models import Booking, Room


class BookingConflict(Exception):
    def __init__(self, conflicting: Booking):
        self.conflicting = conflicting
        super().__init__("Аудитория уже занята в это время.")


def find_conflict(room, date, start, end, exclude_id=None):
    qs = Booking.objects.filter(room=room, date=date, start_time__lt=end, end_time__gt=start)
    if exclude_id:
        qs = qs.exclude(pk=exclude_id)
    return qs.order_by("start_time").first()


def create_booking(*, room, teacher_name, purpose, date, start_time, end_time) -> Booking:
    with transaction.atomic():
        room = Room.objects.select_for_update().get(pk=room.pk)
        conflict = find_conflict(room, date, start_time, end_time)
        if conflict:
            raise BookingConflict(conflict)
        return Booking.objects.create(
            room=room, teacher_name=teacher_name, purpose=purpose,
            date=date, start_time=start_time, end_time=end_time,
        )
