# Agora

Koç Okulu lise öğrencileri ile Öğrenci Birliği arasındaki iletişim sitesi. Öğrenciler sorunlarını, etkinlik ve sponsorluk önerilerini iletir; Birlik yanıtlar, duyuru ve etkinlik yayımlar.

Önceki çalışma adı Voice of Students'tı (8 Aralık 2026'da Agora oldu); proje klasörü, veritabanı (`voiceofstudents`) ve depo adı değişmedi.

Kapsam, kararlar ve aşamalar: [PLAN.md](PLAN.md). Tasarım referansı olan tıklanabilir prototipler: [prototip/](prototip/).

**Durum:** Aşama 1–6 tamamlandı: öğrenciler paylaşıyor ve izliyor; Birlik panelden yanıtlıyor, duyuru ve etkinlik yönetiyor, uygunsuz içeriği gizliyor ve gerektiğinde paylaşımı kısıtlıyor. Sıradaki: pilot deneme (aşama 7).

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

## Paylaşımlar ve fotoğraflar

- Sorun konuları yönetim panelinde **Paylaşımlar → Sorun konuları** altından eklenip sıralanır.
- Yüklenen fotoğraflar `media/` klasörüne kaydedilir (git'e eklenmez). Konum ve cihaz bilgisi silinerek yeniden kaydedilir, özgün dosya adı saklanmaz.
- Fotoğraflar herkese açık bir adresten sunulmaz; yalnızca paylaşımı görebilen kullanıcı `/paylasimlarim/<no>/fotograf/` üzerinden açabilir.
- Gizlilik kuralları tek yerde: `Submission.objects.visible_to(...)` ve `Submission.sender_for(...)`.
- Günlük paylaşım sınırı ayarlarda: `SUBMISSIONS_DAILY_LIMIT` (varsayılan 3).

## Birlik paneli

Adres: `/birlik/`. Yalnızca **Birlik üyesi** ve **Birlik yöneticisi** gruplarındaki hesaplar görür; diğerleri için sayfa yokmuş gibi davranır (404). Rol vermek için hesabı yönetim panelinden ilgili gruba ekle.

| Bölüm | Kim | Ne var |
| --- | --- | --- |
| Genel bakış | Herkes | Yeni, hedef süreyi aşan, yarın süresi dolacak, öğrencinin yazıp yanıt beklediği, benim üstlendiğim paylaşımlar; ortalama ilk yanıt süresi, bu ay sonuçlanan, "işime yaradı" oranı; son 8 haftanın gelen/sonuçlanan grafiği (tablo görünümüyle); türlere ve konulara göre dağılım; en uzun bekleyenler; son işlemler |
| Paylaşımlar | Herkes | Durum sekmeleri ("Öğrenci yazdı" dahil), tür/konu filtresi, "benim üstlendiklerim / sahipsiz" filtresi, arama, "önce en uzun bekleyen" sıralaması, bekleme süresi uyarısı |
| Paylaşım ayrıntısı | Herkes | Öğrenciyle yazışma, "Ben ilgileniyorum" (üstlenme), iç notlar, yanıt ve durum güncelleme (hazır yanıtlar), öğrenciye Türkçe e-posta, rehberliğe aktarma, işlem kaydı; etkinlik önerisini takvime ekleme yalnızca yöneticide |
| Duyurular | Yönetici | Yayımlama, ileri tarihe planlama, sabitleme, arşivleme, düzenleme, silme, etkinliğe bağlama |
| Etkinlikler | Yönetici | Ekleme (isteğe bağlı duyuruyla), düzenleme, erteleme, iptal; öğrenci önerisinden doğanlar işaretli |
| Ekip | Herkes | Üyeler, rolleri, son 30 günde yazdıkları yanıt sayısı, son işlemleri |
| Kısıtlamalar | Yönetici | Süren ve geçmiş paylaşım kısıtlamaları; erken kaldırma |
| İşlem kaydı | Herkes | Paneldeki her işlem; işleme ve kişiye göre filtre. Değiştirilemez, silinemez |

- Gizli gönderilen paylaşımlarda gönderen "Gizli gönderen" görünür. Öğrenciler yanıtları "Öğrenci Birliği" adıyla görür; panelde kimin yazdığı görünür.
- "Uzun bekleyen" sayılan süre, öğrencilere verilen yanıt sözüyle aynıdır: `UNION_RESPONSE_TARGET_DAYS` (3 gün). Öğrenci yeniden yazdıysa süre onun son yazdığı andan sayılır.
- **Üstlenme:** "Ben ilgileniyorum" paylaşımı üstlenir; diğer üyeler kimin ilgilendiğini görür, isterlerse "Devral" ile (kayda geçerek) alır. İlk yanıtı yazan üye paylaşımı kendiliğinden üstlenir.
- **İç notlar:** Paylaşım sayfasındaki "İç notlar" yalnızca Birlik üyeleri arasındadır; öğrenciye hiçbir zaman gösterilmez ve e-postayla gitmez.
- **Değerlendirme:** Paylaşım "Tamamlandı" ya da "Yanıtlandı" olunca öğrenciye "Sorunun çözüldü mü?" sorulur. "Hayır" yanıtı paylaşımı "Öğrenci yazdı" sekmesine düşürür; durumu yeniden açmak değerlendirmeyi sıfırlar.

## Öğrenci tarafı

- **Yazışma:** Öğrenci açık paylaşımında Birliğe yanıt yazabilir (en fazla 1000 karakter; Birlik yanıt verene kadar üst üste en fazla 3 yanıt; kısıtlama süresince yazamaz). Öğrencinin yanıtı Birliğe e-posta ile gitmez, panelde "Öğrenci yazdı" olarak görünür.
- **Okunmamış yanıt:** Birlik yazınca menüdeki "Paylaşımlarım" üzerinde sayı, listede "Yeni yanıt", paylaşım sayfasında "Yeni" işareti çıkar; sayfa açılınca okunmuş sayılır.
- **Hesabım** (`/hesabim/`, üst çubuktaki ad/avatar): ad soyad, sınıf, şifre değiştirme. Okul e-postası değiştirilemez.
- **Sınıf hatırlatması:** Her 1 Eylül'den sonra sınıfını o dönem onaylamamış öğrenciye ana sayfada "Sınıfın hâlâ … mı?" sorulur.

## Günlük hatırlatma e-postası

Yanıt süresi dolan ya da yarın dolacak paylaşımları Birliğe tek e-postada hatırlatır: üstlenen varsa ona, yoksa tüm aktif Birlik üyelerine. Aynı paylaşım için günde en fazla bir kez gönderir. Önce denemek için (e-posta göndermeden listeler):

```bash
.venv/bin/python manage.py hatirlat --deneme
```

Yayında her sabah çalışacak biçimde zamanlanır (crontab):

```
0 8 * * * cd /yol/VoiceofStudents && .venv/bin/python manage.py hatirlat
```

E-postadaki bağlantılar `SITE_URL` ayarından üretilir (`.env.example`).

## Moderasyon ve güvenlik

- **Gizleme (her Birlik üyesi):** paylaşımın sayfasında "Uygunsuz içerik mi?" → gerekçe yaz → **Gizle ve bildir**. Gizlenen paylaşım olağan listelerden ve sayılardan çıkar, yalnızca "Gizlenenler" sekmesinde görünür, yanıtlanamaz. Öğrenci gerekçeyi paylaşımının sayfasında görür ve e-posta alır. **Gizlemeyi kaldır** ile geri alınır.
- **Kısıtlama (yalnızca Birlik yöneticisi):** paylaşımın sayfasında "Göndereni kısıtla" → süre (1 saat, 8 saat, 1 gün, 3 gün, 7 gün, 15 gün, 1 ay, 2 ay) ve gerekçe. Öğrenci süre bitene kadar yeni paylaşım gönderemez; siteye girip yanıtları görmeye devam eder, gerekçeyi ve bitiş zamanını görür, e-posta alır. Süren ve geçmiş kısıtlamalar panelde **Kısıtlamalar** sayfasında; oradan erken kaldırılabilir. Birlik üyeleri kısıtlanamaz.
  - Gizli gönderilmiş bir paylaşımdan verilen kısıtlamada Birlik öğrencinin adını görmez. Kısıtlama yalnızca verildiği paylaşımın sayfasında gösterilir; başka paylaşımlarda gösterilmez (aynı kişi olduğu anlaşılmasın diye).
- **Kimlik açma (yalnızca site yöneticisi):** yönetim panelinde (`/yonetim/`) Paylaşımlar → gizli paylaşım → gönderen satırındaki **Kimliği aç**. En az 20 karakterlik gerekçe ve onay kutusu ister; kimlik yalnızca o sayfada gösterilir, her açılış işlem kaydına geçer. Birlik üyeleri işlem kaydında açılışı görür, gerekçeyi görmez.
- **Yanıt sözü:** Birlik ilk yanıtı en geç 3 gün içinde verir (`UNION_RESPONSE_TARGET_DAYS`). Öğrencilere ana sayfada, paylaşım sayfasında ve aydınlatma metninde söylenir; panelde bu süreyi aşanlar "uzun bekleyen" sayılır.
- **Yayın ayarları:** `DJANGO_DEBUG=false` olunca güvenli çerezler, HTTPS yönlendirmesi ve güvenlik başlıkları açılır. `.venv/bin/python manage.py check --deploy` yalnızca HSTS uyarısı verir; HSTS, alan adı ve HTTPS kesinleşince `DJANGO_HSTS_SECONDS` ile açılacak (`.env.example`).

## Duyurular ve takvim

- Öğrenciler duyuruları ana sayfada (ve "Tüm duyurular" sayfasında), takvimi menüdeki **Takvim**'de görür.
- Duyuru ve etkinlikleri Birlik yöneticisi panelden (`/birlik/duyurular/`, `/birlik/etkinlikler/`) yönetir. Yönetim paneli (`/yonetim/`) site yöneticisi için yedek olarak kalır.
  - İleri tarihli bir duyuru o zamana kadar öğrencilere görünmez; arşive alınan duyuru Arşiv sekmesine geçer.
  - Öğrenci önerisinden doğan etkinlikte "bir öğrenci önerisiyle düzenlendi" yazar ve öneren öğrenci kendi paylaşımından etkinliğe gidebilir.
  - **İptal:** yaklaşan bir etkinliği silmek önce onay sayfasını açar. Silinince öğrencilere "İptal edildi: …" duyurusu yayımlanır (isteğe bağlı neden yazılır), etkinliğe bağlı eski duyurular arşive alınır.
  - **Erteleme** (Etkinlikler → Ertele): yeni tarih belliyse etkinlik o tarihe taşınır ve takvimde "Ertelendi" etiketiyle görünür. Belli değilse takvimden çekilir ve Takvim sayfasında "Ertelenen, tarihi belli olmayanlar" bölümünde durur; tarih belli olunca **Yeni tarih belirle** ile girilir. Her adımda öğrencilere duyuru yayımlanabilir, eski duyurular arşive alınır.
  - İptal ve erteleme duyuruları ayrı bir türdür: kartta renkli etiket ("İptal edildi", "Ertelendi", "Yeni tarih belli"), etkinlik adı ve alt alta kısa satırlar (Yeni tarih, Eski tarih, Yer, Neden) görünür.
  - Etkinlik bir öğrenci önerisinden doğduysa iptal ve ertelemede öneren öğrencinin paylaşımına not düşer ve kendisine Türkçe e-posta gider.
  - **Özel duyuru:** duyuru formunda "Kimler görsün?" → **Belirli öğrenciler**. Öğrenciler ad ya da okul e-postasıyla aranıp eklenir; e-posta listesi (virgülle ya da alt alta) yapıştırılınca bulunanların hepsi eklenir, bulunamayanlar yazılır. Yalnızca okul e-postalı, etkin hesaplar seçilebilir.
    - Duyuruyu yalnızca alıcıları görür ("Sana özel" etiketiyle); diğer öğrenciler, Birlik üyeleri dahil, öğrenci sayfalarında görmez. Panelin duyuru listesinde "Özel · N öğrenci" ve e-posta durumu görünür.
    - "E-postayla da bildir" işaretliyse her alıcıya ayrı Türkçe e-posta gider (alıcılar birbirini görmez). Duyuru düzenlenip yeni öğrenci eklenirse yalnızca yeni eklenene gider.
    - İleri tarihe planlanan özel duyurunun e-postası yayın anında gider; bunun için yayında şu komut birkaç dakikada bir çalışmalı (e-posta sunucusu bir an yanıt vermezse yeniden de dener):

      ```
      */10 * * * * cd /yol/VoiceofStudents && .venv/bin/python manage.py duyuru_bildir
      ```
- Denemek için örnek içerik: `.venv/bin/python manage.py ornek_pano` (6 etkinlik, 5 duyuru; tarihler bugüne göre). Başlıklarda işaret yoktur; komut kendi eklediklerini tanır, Birliğin eklediklerine dokunmaz. Silmek için: `… ornek_pano --sil`.
- Paylaşım akışı için örnek hesaplar ve paylaşımlar (bir özel duyuru dahil): `.venv/bin/python manage.py ornek_paylasim`. Hesapların hepsi `ornek.` ile başlar, şifreleri `Ornek-Deneme-2026`. Silmek için: `… ornek_paylasim --sil`.

## Demo (bu bilgisayardan, telefonla aynı Wi-Fi'de)

Geliştirme modunda (`DJANGO_DEBUG=true`) hatalarda Django'nun teknik sayfası çıkar. Demoda öğrencilerin göreceği hata sayfalarının (404, 403, 500) görünmesi için sunucuyu demo modunda başlat:

```bash
DJANGO_DEBUG=false DJANGO_HTTPS=false .venv/bin/python manage.py runserver 0.0.0.0:8000 --insecure
```

- `DJANGO_HTTPS=false`: site bu bilgisayarda HTTP ile açıldığı için güvenli çerez zorunluluğunu kapatır; yoksa giriş yapılamaz. **Yayında kullanılmaz.**
- `--insecure`: DEBUG kapalıyken stil ve betik dosyalarını sunar. Yalnızca demo içindir; yayında statik dosyaları web sunucusu verir.
- Telefondan açmak için bilgisayarın yerel adresi `.env` içindeki `DJANGO_ALLOWED_HOSTS`'a eklenmiş olmalı (ör. `192.168.1.110`).
- Hatalar terminale yazılır (`LOGGING`).
- Örnek veriyi tazelemek için: `ornek_pano` ve `ornek_paylasim`.

## Hata sayfaları

`templates/404.html`, `403.html`, `400.html` siteyle aynı görünümdedir; giriş yapmış öğrenciye Paylaş, Paylaşımlarım, Duyurular ve Takvim bağlantılarını gösterir. `500.html` bilerek bağımsızdır: sunucu ya da veritabanı çöktüğünde de açılabilsin diye oturuma ve veritabanına dayanmaz. Süresi dolmuş form için ayrıca `core/csrf_failure.html` vardır. Bu sayfalar yalnızca `DJANGO_DEBUG=false` iken görünür.

## Tema

İç sayfalarda açık ve koyu tema var (üst çubuktaki ay/güneş düğmesi). İlk açılışta cihazın tercihi kullanılır; öğrencinin seçimi o tarayıcıda hatırlanır. Açılış/giriş sayfası tasarımı gereği koyudur.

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

Not: Bu bilgisayarda `pip` ve zaman zaman `uv` paket indirirken takılıyor. Takılırsa paketi `curl` ile indirip yerel dosyadan kurmak işe yarıyor:
`uv pip install --python .venv/bin/python --offline /yol/paket.whl`

## Klasörler

| Klasör | İçerik |
| --- | --- |
| `config/` | Ayarlar ve ana adres tablosu |
| `accounts/` | Hesap modeli, kayıt formu, okul e-postası kuralı (`adapter.py`), Birlik grupları |
| `core/` | Açılış sayfası, öğrenci ana sayfası, aydınlatma metni, sağlık kontrolü, simgeler (`templatetags/ui.py`) |
| `submissions/` | Paylaşımlar: model, türe göre değişen form, Paylaşımlarım, geri çekme, fotoğraf işleme (`images.py`) |
| `board/` | Duyurular, etkinlikler, aylık takvim; örnek içerik komutu (`management/commands/ornek_pano.py`) |
| `union/` | Birlik paneli: gelen paylaşımlar, yanıt/durum, takvime ekleme, rehberlik, işlem kaydı, e-postalar |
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
