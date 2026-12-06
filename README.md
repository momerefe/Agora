# Voice of Students

Koç Okulu lise öğrencileri ile Öğrenci Birliği arasındaki iletişim sitesi. Öğrenciler sorunlarını, etkinlik ve sponsorluk önerilerini iletir; Birlik yanıtlar, duyuru ve etkinlik yayımlar.

Kapsam, kararlar ve aşamalar: [PLAN.md](PLAN.md). Tasarım referansı olan tıklanabilir prototipler: [prototip/](prototip/).

**Durum:** Aşama 2a (kurulum) tamamlandı. Hesap sistemi bir sonraki adımda (2b) eklenecek.

## Teknoloji

Python 3.13, Django 5.2, PostgreSQL. Ayrıntılar ve gerekçe PLAN.md bölüm 7'de.

## Bu bilgisayarda çalıştırma

Gerekenler Homebrew ile kuruludur: `python@3.13`, `postgresql@18` (arka planda çalışır), `uv`.

```sh
cd VoiceofStudents
.venv/bin/python manage.py runserver
```

Ardından tarayıcıda <http://127.0.0.1:8000> adresini aç. Sunucuyu durdurmak için terminalde `Ctrl+C`.

Site yönetimi <http://127.0.0.1:8000/yonetim/> adresindedir. İlk yönetici hesabını oluşturmak için (e-posta, ad soyad ve şifre sorar):

```sh
.venv/bin/python manage.py createsuperuser
```

## Testler

```sh
.venv/bin/pytest
```

## Sıfırdan kurulum (başka bir bilgisayarda)

```sh
brew install python@3.13 postgresql@18 uv
brew services start postgresql@18
createdb voiceofstudents

cd VoiceofStudents
python3.13 -m venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
cp .env.example .env        # sonra DJANGO_SECRET_KEY değerini doldur
.venv/bin/python manage.py migrate
```

Not: Bu bilgisayarda `pip` paket indirirken takılıyor; kütüphaneler bu yüzden `uv` ile kuruluyor. İkisi aynı ortama kurar.

## Klasörler

| Klasör | İçerik |
| --- | --- |
| `config/` | Ayarlar ve ana adres tablosu |
| `accounts/` | Hesap modeli (okul e-postasıyla giriş, ad soyad, sınıf) |
| `core/` | Ana sayfa ve sağlık kontrolü |
| `templates/`, `static/` | Sayfa şablonları ve stiller |
| `prototip/` | Tasarım prototipleri; gerçek siteye bağlı değildir |

## Dil

Kaynak metinler Türkçedir ve varsayılan dil Türkçedir. İngilizce çeviriler `locale/en/` altına eklenecektir.
