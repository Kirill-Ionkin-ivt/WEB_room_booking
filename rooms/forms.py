from django import forms
from django.utils import timezone

from .models import Room


class BookingForm(forms.Form):
    room = forms.ModelChoiceField(
        queryset=Room.objects.all(),
        error_messages={"required": "Выберите аудиторию.", "invalid_choice": "Такой аудитории не существует."},
    )
    teacher_name = forms.CharField(
        max_length=150,
        error_messages={"required": "Укажите ФИО преподавателя.", "max_length": "ФИО не длиннее 150 символов."},
    )
    purpose = forms.CharField(max_length=255, required=False)
    date = forms.DateField(
        input_formats=["%Y-%m-%d"],
        error_messages={"required": "Укажите дату.", "invalid": "Неверный формат даты (ожидается ГГГГ-ММ-ДД)."},
    )
    start_time = forms.TimeField(
        input_formats=["%H:%M"],
        error_messages={"required": "Укажите время начала.", "invalid": "Неверный формат времени (ЧЧ:ММ)."},
    )
    end_time = forms.TimeField(
        input_formats=["%H:%M"],
        error_messages={"required": "Укажите время окончания.", "invalid": "Неверный формат времени (ЧЧ:ММ)."},
    )

    def clean_teacher_name(self):
        name = " ".join(self.cleaned_data["teacher_name"].split())
        if len(name) < 5 or " " not in name:
            raise forms.ValidationError("Введите фамилию и имя (ФИО полностью).")
        return name

    def clean_date(self):
        date = self.cleaned_data["date"]
        if date < timezone.localdate():
            raise forms.ValidationError("Нельзя бронировать аудиторию на прошедшую дату.")
        return date

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("start_time"), cleaned.get("end_time")
        if start and end and start >= end:
            self.add_error("end_time", "Время начала должно быть раньше времени окончания.")
        return cleaned
