"""Birlik rollerini grup olarak oluşturur.

Bir öğrenciye rol, yönetim panelinde (/yonetim/) hesabına bu gruplardan biri
eklenerek verilir. Gruplara ait izinler, paylaşım ve duyuru modelleri
eklendiğinde (aşama 3–5) tanımlanacak.
"""
from django.db import migrations

GROUPS = ["Birlik üyesi", "Birlik yöneticisi"]


def create_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    for name in GROUPS:
        Group.objects.get_or_create(name=name)


def remove_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name__in=GROUPS).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0002_privacy_consent"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [migrations.RunPython(create_groups, remove_groups)]
