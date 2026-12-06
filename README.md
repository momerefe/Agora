# Voice of Students

Koç Okulu lise öğrencileri ile Öğrenci Birliği arasındaki iletişim sitesi. Öğrenciler sorunlarını, etkinlik ve sponsorluk önerilerini iletir; Birlik yanıtlar, duyuru ve etkinlik yayımlar.

Kapsam, kararlar ve aşamalar: [PLAN.md](PLAN.md). Tasarım referansı olan tıklanabilir prototipler: [prototip/](prototip/).

**Durum:** Aşama 2b (hesaplar) tamamlandı: okul e-postasıyla kayıt, e-posta doğrulama, giriş, çıkış ve şifre sıfırlama çalışıyor. Sıradaki: öğrenci paylaşım akışı (aşama 3).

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

## Hesap açmayı denemek

1. Açılış sayfasında "Hesap oluştur"a bas; `@stu.koc.k12.tr` ile biten bir adres gir.
2. Geliştirmede e-posta gönderilmez: doğrulama e-postası, `runserver`ın çalıştığı terminale yazılır. Oradaki `http://127.0.0.1:8000/hesap/confirm-email/…` bağlantısını tarayıcıda aç ve "Onayla"ya bas.
3. Hesabın açılır ve giriş yapmış olarak ana sayfaya dönersin.

Şifre sıfırlama e-postası da aynı şekilde terminale düşer.

## Birlik rolü vermek

Yönetim panelinde (`/yonetim/`) Hesaplar → ilgili hesap → Yetkiler bölümünde hesabı **Birlik üyesi** ya da **Birlik yöneticisi** grubuna ekle. "Personel" ve "süper kullanıcı" yalnızca site yöneticisi içindir.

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
| `accounts/` | Hesap modeli, kayıt formu, okul e-postası kuralı (`adapter.py`), Birlik grupları |
| `core/` | Açılış sayfası, giriş sonrası sayfa, aydınlatma metni, sağlık kontrolü |
| `templates/`, `static/` | Sayfa şablonları, stiller ve açılış sayfasının 3D animasyonu (`static/js/landing.js`) |
| `locale/` | İngilizce çeviriler |
| `prototip/` | Tasarım prototipleri; gerçek siteye bağlı değildir |

## Dil

Kaynak metinler Türkçedir ve varsayılan dil Türkçedir. İngilizce çeviriler `locale/en/LC_MESSAGES/django.po` dosyasındadır; sayfalardaki TR/EN düğmesiyle geçilir. Şablonlara yeni metin eklendiğinde:

```sh
.venv/bin/python manage.py makemessages -l en --ignore=.venv --ignore=prototip --no-location
# django.po içindeki boş msgstr satırlarını doldur, sonra:
.venv/bin/python manage.py compilemessages -l en --ignore=.venv
```
