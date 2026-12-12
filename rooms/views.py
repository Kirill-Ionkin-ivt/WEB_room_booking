import json
from datetime import datetime

from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_http_methods

from .forms import BookingForm
from .models import Booking, Room
from .services import BookingConflict, create_booking


def serialize_room(room):
    return {"id": room.id, "number": room.number, "capacity": room.capacity, "equipment": room.equipment}


def serialize_booking(b):
    return {
        "id": b.id,
        "room_id": b.room_id,
        "room_number": b.room.number,
        "teacher_name": b.teacher_name,
        "purpose": b.purpose,
        "date": b.date.isoformat(),
        "start_time": b.start_time.strftime("%H:%M"),
        "end_time": b.end_time.strftime("%H:%M"),
    }


def error(message, status=400, errors=None):
    payload = {"error": message}
    if errors:
        payload["errors"] = errors
    return JsonResponse(payload, status=status, json_dumps_params={"ensure_ascii": False})


@ensure_csrf_cookie


def index(request):
    return render(request, "index.html", {"today": timezone.localdate().isoformat()})


@require_http_methods(["GET"])


def room_list(request):
    rooms = Room.objects.all()
    raw = request.GET.get("min_capacity", "").strip()
    if raw:
        try:
            min_capacity = int(raw)
            if min_capacity < 0:
                raise ValueError
        except ValueError:
            return error("min_capacity должен быть неотрицательным целым числом.")
        rooms = rooms.filter(capacity__gte=min_capacity)
    return JsonResponse({"rooms": [serialize_room(r) for r in rooms]}, json_dumps_params={"ensure_ascii": False})


@require_http_methods(["GET", "POST"])


def booking_collection(request):
    if request.method == "GET":
        return booking_list(request)
    return booking_create(request)


def booking_list(request):
    qs = Booking.objects.select_related("room")
    raw_date = request.GET.get("date", "").strip()
    if raw_date:
        try:
            qs = qs.filter(date=datetime.strptime(raw_date, "%Y-%m-%d").date())
        except ValueError:
            return error("Неверный формат date (ГГГГ-ММ-ДД).")
    else:
        qs = qs.filter(date__gte=timezone.localdate())
    raw_room = request.GET.get("room", "").strip()
    if raw_room:
        if not raw_room.isdigit():
            return error("room должен быть числом.")
        qs = qs.filter(room_id=int(raw_room))
    return JsonResponse({"bookings": [serialize_booking(b) for b in qs]}, json_dumps_params={"ensure_ascii": False})


def booking_create(request):
    try:
        data = json.loads(request.body or b"{}")
        if not isinstance(data, dict):
            raise ValueError
    except ValueError:
        return error("Тело запроса должно быть JSON-объектом.")

    form = BookingForm(data)
    if not form.is_valid():
        errors = {f: [e["message"] for e in errs] for f, errs in form.errors.get_json_data().items()}
        return error("Данные не прошли проверку.", 400, errors)

    try:
        booking = create_booking(**form.cleaned_data)
    except BookingConflict as exc:
        c = exc.conflicting
        msg = (f"Аудитория {c.room.number} уже занята {c.date:%d.%m.%Y} "
               f"с {c.start_time:%H:%M} до {c.end_time:%H:%M} ({c.teacher_name}).")
        return error(msg, 409, {"__all__": [msg]})

    return JsonResponse({"booking": serialize_booking(booking)}, status=201, json_dumps_params={"ensure_ascii": False})


@require_http_methods(["DELETE"])


def booking_detail(request, pk):
    deleted, _ = Booking.objects.filter(pk=pk).delete()
    if not deleted:
        return error("Бронирование не найдено.", 404)
    return JsonResponse({}, status=200)
