"""Sorun türü için başlangıç konuları. Yönetim panelinden değiştirilebilir."""
from django.db import migrations

TOPICS = [
    (1, "Yemekhane", "Cafeteria"),
    (2, "Servis", "School bus"),
    (3, "Tesis", "Facilities"),
    (4, "Ders programı", "Timetable"),
    (5, "Kulüpler", "Clubs"),
    (99, "Diğer", "Other"),
]


def create_topics(apps, schema_editor):
    Topic = apps.get_model("submissions", "Topic")
    for order, tr, en in TOPICS:
        Topic.objects.get_or_create(name_tr=tr, defaults={"name_en": en, "order": order})


def remove_topics(apps, schema_editor):
    Topic = apps.get_model("submissions", "Topic")
    Topic.objects.filter(name_tr__in=[tr for _, tr, _ in TOPICS], submission__isnull=True).delete()


class Migration(migrations.Migration):
    dependencies = [("submissions", "0001_initial")]

    operations = [migrations.RunPython(create_topics, remove_topics)]
