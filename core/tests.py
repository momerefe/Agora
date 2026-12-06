import pytest


@pytest.mark.django_db
def test_home_page_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    body = response.content.decode()
    assert "Voice of Students" in body
    assert "PostgreSQL bağlantısı kuruldu" in body


@pytest.mark.django_db
def test_health_reports_database(client):
    response = client.get("/saglik/")
    assert response.status_code == 200
    assert response.json() == {"durum": "ok", "veritabani": "ok"}
