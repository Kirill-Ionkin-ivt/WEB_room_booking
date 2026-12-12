from django.db import migrations

ROOMS = [
    ("101", 30, "Проектор, маркерная доска"),
    ("102", 25, "Интерактивная доска"),
    ("201", 60, "Проектор, микрофон, звукоусиление"),
    ("202", 18, "Компьютеры (18 шт.), проектор"),
    ("305", 12, "Телевизор, флипчарт"),
    ("Актовый зал", 150, "Сцена, проектор, звукоусиление"),
]


def seed(apps, schema_editor):
    Room = apps.get_model("rooms", "Room")
    for number, capacity, equipment in ROOMS:
        Room.objects.get_or_create(number=number, defaults={"capacity": capacity, "equipment": equipment})


def unseed(apps, schema_editor):
    apps.get_model("rooms", "Room").objects.filter(number__in=[r[0] for r in ROOMS]).delete()


class Migration(migrations.Migration):
    dependencies = [("rooms", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
