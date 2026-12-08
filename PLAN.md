# Agora — Proje Planı

**Durum:** Aşama 1–6 tamamlandı. Sıradaki: pilot deneme (aşama 7).
**Tarih:** 6 Aralık 2026

## 1. Amaç

Koç Okulu lise öğrencileri ile Öğrenci Birliği arasındaki bağı güçlendirmek. Öğrenciler okulda yaşadıkları sorunları, etkinlik önerilerini ve sponsorluk önerilerini bu site üzerinden kolayca iletir; Öğrenci Birliği bunları tek bir yerden görür, yanıtlar ve sonucunu öğrencilerle paylaşır.

### Verilen kararlar

- **Sitenin adı Agora** (önceki çalışma adı: Voice of Students). Tasarım ve sloganlar aynı kalır; proje klasörü ve GitHub deposu da `Agora` oldu; yalnızca veritabanı adı `voiceofstudents` olarak kalır. (8 Aralık 2026)
- **Yalnızca lise.** Ortaokul kapsam dışıdır. (6 Aralık 2026)
- **Üç ana paylaşım türü:** sorun, etkinlik önerisi, sponsorluk önerisi; bunlara uymayanlar için "diğer". (6 Aralık 2026)
- **Duyurular ve etkinlik takvimi** sitenin parçasıdır ve ilk sürümde yer alır. (6 Aralık 2026)
- **Bağımsız proje, Django ile.** Kabine101'den kod ve teknoloji taşınmaz; ayrıntılar bölüm 7'de. (6 Aralık 2026)
- **Başlangıç varsayılanları** (sonradan değiştirilebilir, 6 Aralık 2026):
  - Gizli gönderimde kimlik Birliğe kapalıdır; yalnızca ciddi bir güvenlik durumunda site yöneticisi açabilir.
  - Sınıfı öğrenci kendisi seçer; hazırlık dahildir.
  - Arayüz Türkçe ve İngilizce birlikte kurulur.
  - Tüm Birlik üyeleri ortak havuzu görür; atama yoktur.
- **Aşama 3 kararları** (6 Aralık 2026):
  - Sorun türünde isteğe bağlı fotoğraf: JPG/PNG, en fazla 5 MB; konum bilgisi silinir.
  - Günde en fazla 3 paylaşım; geri çekilenler de sayılır.
  - Sorun konuları: Yemekhane, Servis, Tesis, Ders programı, Kulüpler, Diğer (panelden değiştirilebilir).
  - Gönderilen paylaşım düzenlenemez; durum "Yeni" iken öğrenci geri çekebilir ("Geri çekildi" durumu).
  - İç sayfalar mavi temelli, prototipten daha zengin bir tasarımla yapıldı.
- **Duyurular, takvim ve tema** (6 Aralık 2026):
  - Duyurular ana sayfada (son 3, sabitlenen önce) ve "Tüm duyurular" sayfasında; menüde yer almaz.
  - Takvim menüden açılır; bilgisayarda aylık ızgara, telefonda ayın etkinlik listesi.
  - Öğrenci tarafı öne alındı; Birlik paneli gelene kadar içerik yönetim panelinden girilir.
  - İç sayfalarda açık ve koyu tema; varsayılan cihaz tercihi.
  - Açılış sayfasındaki 3D telefon gerçekçi bir modelle yenilendi (katmanlı metal gövde, cam arka yüz, kamera modülü, yan düğmeler).
- **Birlik paneli kararları** (6 Aralık 2026):
  - Öğrenci yanıtları "Öğrenci Birliği" adıyla görür; panelde yanıtı yazan üyenin adı görünür.
  - Paylaşımları tüm Birlik üyeleri yanıtlar; duyuru/etkinlik yönetimi ve öneriyi takvime ekleme yalnızca Birlik yöneticisinde.
  - Öğrenciye giden durum e-postaları her zaman Türkçe.
  - Rehberlik servisine aktarma panelde işaretlenir ve kayda geçer; öğrenciye otomatik e-posta gitmez.
  - Paneldeki her işlem kaydedilir (aşama 6'da genişletilecek).
- **Panelin genişletilmesi ve aşama 5** (6 Aralık 2026):
  - Panel bölümleri: Genel bakış, Paylaşımlar, Duyurular, Etkinlikler, Ekip, İşlem kaydı.
  - Genel bakışta haftalık grafik, türlere/konulara göre dağılım, ortalama ilk yanıt süresi ve hedefi aşan paylaşımlar.
  - "Uzun bekleyen" eşiği şimdilik 3 gün (bölüm 9, soru 5 yanıtlanınca güncellenecek).
  - Duyuru ve etkinlik yönetimi panelde, yalnızca Birlik yöneticisinde; duyurular öğrencilere e-postayla gitmez (soru 11 açık).
- **Aşama 6: moderasyon** (7 Aralık 2026):
  - Uygunsuz içeriği her Birlik üyesi gizleyebilir, ancak gerekçe yazarak; öğrenci gerekçeyi görür.
  - Paylaşım kısıtlama süreleri: 1 saat, 8 saat, 1 gün, 3 gün, 7 gün, 15 gün, 1 ay, 2 ay. Kısıtlamayı Birlik yöneticisi verir ve kaldırır.
  - Yanıt süresi sözü: 3 gün (bölüm 9, soru 5).
  - Gizli gönderenin kimliğini yalnızca site yöneticisi, gerekçe yazarak açar; her açılış kayda geçer, öğrenciye otomatik bildirim gitmez.
- **İptal ve erteleme** (7 Aralık 2026):
  - Yaklaşan bir etkinlik silinirse öğrencilere "İptal edildi" duyurusu yayımlanır (yönetici isterse kapatabilir).
  - Ertelemenin iki yolu var: yeni tarih belliyse etkinlik o tarihe taşınır ve "Ertelendi" etiketiyle görünür; belli değilse takvimden çekilir, "Ertelenen, tarihi belli olmayanlar" listesinde durur ve tarih sonradan girilir.
  - Her iki durumda etkinliğe bağlı eski duyurular arşive alınır. Etkinlik bir öğrenci önerisinden doğduysa öneren öğrencinin paylaşımına not düşer ve kendisine Türkçe e-posta gider.

Sitenin öğrenciye verdiği söz üç cümledir:

1. Talebini iki dakikadan kısa sürede iletebilirsin.
2. Talebinin şu an hangi aşamada olduğunu her zaman görürsün.
3. Her talep bir yanıt alır; yanıtsız kapanan talep olmaz.

Bu üçüncü söz projenin asıl değeridir. Talep toplamak kolaydır; öğrencinin siteye güvenmesini sağlayan şey, taleplerin görünür biçimde sonuçlanmasıdır.

## 2. Kullanıcılar ve roller

| Rol | Kim | Ne yapar |
| --- | --- | --- |
| Öğrenci | `stu.koc.k12.tr` e-postası doğrulanmış lise öğrencisi | Sorun ve öneri iletir, kendi paylaşımlarını izler, açık paylaşımları destekler |
| Birlik üyesi | Öğrenci Birliği temsilcileri | Paylaşımları inceler, durumunu günceller, yanıt yazar; duyuru ve etkinlik taslağı hazırlar |
| Birlik yöneticisi | Birlik başkanı / yetkilendirilen kişi | Üyelere yetki verir, duyuruları ve etkinlikleri yayımlar, konu listesini yönetir, moderasyon kararlarını verir |
| Site yöneticisi | Proje sahibi | Teknik yönetim, hesap sorunları, işlem günlüğü |

## 3. Paylaşım türleri ve yaşam döngüsü

Öğrenci formun başında bir tür seçer; form o türe göre birkaç ek alan gösterir.

| Tür | Örnek | Türe özel alanlar |
| --- | --- | --- |
| Sorun | "Kantinde öğle arası sıra çok uzun" | Konu (yemekhane, servis, tesis, ders programı, kulüpler, diğer), isteğe bağlı fotoğraf |
| Etkinlik önerisi | "Bahar şenliğinde açık hava sineması" | Ne zaman olabilir, kimlere yönelik, öğrenci düzenlemeye yardım etmek ister mi |
| Sponsorluk önerisi | "Okulun yakınındaki kafe Birliğe sponsor olabilir" | İşletmenin adı, neden uygun, varsa tanıdık/iletişim bilgisi |
| Diğer | Yukarıdakilere uymayan talep ve fikirler | — |

Sponsorluk önerileri KoçBenefits ile doğal olarak ilişkilidir: Birlik uygun bulduğu öneriyi KoçBenefits'teki sponsorluk sürecine elle taşır. İki site arasında otomatik bağlantı ilk sürümde yoktur.

Tüm türler aynı durumlardan geçer:

```
Öğrenci iletir → Yeni → İnceleniyor → Okul yönetimine iletildi → Tamamlandı
                                   ↘ Yanıtlandı (bilgi verildi)
                                   ↘ Reddedildi (gerekçesiyle)
```

"Tamamlandı", sorun için çözüldüğü, etkinlik önerisi için etkinliğin takvime alındığı, sponsorluk önerisi için işletmeyle görüşmenin sonuçlandığı anlamına gelir.

- Her durum değişikliği kısa bir açıklama ister; öğrenci bunu kendi talep sayfasında görür ve e-posta ile haberdar edilir.
- "Reddedildi" durumu gerekçe yazılmadan seçilemez.
- Birlik, bir talebi **herkese açık** olarak işaretleyebilir. Açık talepler "Gündem" sayfasında listelenir ve diğer öğrenciler tarafından desteklenebilir. Varsayılan olarak her talep yalnızca sahibi ve Birlik tarafından görülür.

## 4. Duyurular ve etkinlik takvimi

Paylaşımlar öğrenciden Birliğe giden yöndür; bu iki sayfa Birlikten öğrenciye giden yönü kurar.

**Duyurular.** Birlik başlık, metin ve isteğe bağlı görselle duyuru yayımlar. Duyurular en yeniden eskiye listelenir, önemli olan en üste sabitlenebilir ve ana sayfada son üç duyuru görünür. Bir duyuru ileri bir tarihte yayımlanmak üzere hazırlanabilir ve süresi dolunca arşive alınabilir.

**Etkinlik takvimi.** Birlik etkinlikleri başlık, tarih ve saat, yer, açıklama ve isteğe bağlı görselle ekler. Öğrenci bunları aylık takvimde görür; telefonda aynı etkinlikler tarihe göre sıralı "yaklaşan etkinlikler" listesi olarak gösterilir, çünkü aylık ızgara küçük ekranda okunmaz. Etkinliğe tıklayınca ayrıntı sayfası açılır. Geçmiş etkinlikler takvimde kalır.

**Üçünün birbirine bağlanması.**

- Kabul edilen bir etkinlik önerisi, panelde tek adımla takvim etkinliğine dönüştürülür. Öneren öğrenci "önerin takvime alındı" bildirimi alır ve etkinlik sayfasında "bir öğrenci önerisiyle düzenlendi" notu görünür. Bu, sitenin işe yaradığının en görünür kanıtıdır.
- Bir duyuru bir etkinliğe bağlanabilir; duyurudan etkinliğin ayrıntı sayfasına geçilir.
- Etkinlik iptal edilir ya da ertelenirse öğrenciler bunu ana sayfadaki duyurudan ve takvimdeki "Ertelendi" etiketinden öğrenir; eski tarihli davetler arşive alınır.

Takvim ilk sürümde yalnızca Öğrenci Birliği etkinliklerini gösterir. Katılım kaydı (etkinliğe "geliyorum" deme) ilk sürümde yoktur.

## 5. Kapsam

### İlk sürüm (MVP)

- Okul e-postasıyla kayıt, e-posta doğrulama, giriş
- Paylaşım formu: tür (sorun, etkinlik önerisi, sponsorluk önerisi, diğer), başlık, açıklama, türe özel alanlar, isteğe bağlı fotoğraf
- "Paylaşımlarım" sayfası: durum ve Birlik yanıtları
- Birlik paneli: gelen paylaşımlar listesi, filtreleme (tür, durum, konu, tarih), durum güncelleme, yanıt yazma
- Duyurular sayfası ve panelde duyuru yönetimi (taslak, yayımlama, sabitleme, arşiv)
- Etkinlik takvimi ve panelde etkinlik yönetimi; kabul edilen etkinlik önerisini takvime dönüştürme
- Durum değişikliğinde e-posta bildirimi
- Türkçe ve İngilizce arayüz
- Telefonda rahat kullanım (öğrencilerin çoğu telefondan girecek)

### İkinci sürüm

- Gündem sayfası: açık talepler ve destek (oy) verme
- "Siz istediniz, biz yaptık" sonuç sayfası
- Etkinliklere katılım kaydı ve takvimi kişisel takvime ekleme
- Kısa anketler
- Birlik için özet ekranı: kategori dağılımı, ortalama yanıt süresi, bekleyen talepler

### Kapsam dışı

- Ortaokul öğrencileri
- Öğrenciler arası mesajlaşma veya yorumlaşma (moderasyon yükü çok yüksek)
- Öğretmen ya da kişi hakkında şikâyet kanalı (bkz. bölüm 6)
- Mobil uygulama (site telefonda iyi çalışacak; ayrı uygulama gerekmez)

## 6. Gizlilik, güvenlik ve moderasyon

Kullanıcılar reşit olmayan öğrenciler olduğu için bu bölüm, özelliklerden önce karara bağlanmalıdır.

**Anonimlik.** Önerilen model: öğrenci talep gönderirken "adım Birliğe görünmesin" seçeneğini işaretleyebilir. Hesap yine doğrulanmış okul hesabıdır, ancak Birlik üyeleri gönderenin kimliğini göremez. Kimlik yalnızca ciddi bir güvenlik durumunda, site yöneticisi tarafından ve işlem günlüğüne kaydedilerek açılabilir. Bu kural siteye girişte öğrenciye açıkça söylenir; "tamamen anonim" denip sonra kimlik açılması güveni yok eder.

**Acil ve hassas konular.** Site bir acil durum kanalı değildir. Zorbalık, taciz, kendine zarar verme gibi konular için formda ve ana sayfada rehberlik servisine yönlendiren açık bir uyarı yer alır. Böyle bir içerik yine de gelirse Birlik üyesi onu kendi başına ele almaz; rehberlik servisine aktarma adımı panelde tanımlı olur.

**Kişileri hedef alan içerik.** Bir öğretmeni ya da öğrenciyi adıyla hedef alan talepler herkese açık hale getirilemez. Sorun türündeki konu listesi kişilere değil alanlara göre kurulur (yemekhane, servis, tesis, ders programı, kulüpler, diğer).

**Sponsorluk önerilerinde üçüncü kişi bilgisi.** Öğrenci bir işletme sahibinin adını ya da telefonunu yazabilir. Bu bilgi yalnızca Birlik tarafından görülür, herkese açık sayfada gösterilmez.

**Kötüye kullanım.** Kişi başına günlük talep sınırı, uygunsuz içerik için gizleme ve hesabı geçici kısıtlama.

**KVKK.** Toplanan veri en aza indirilir: okul e-postası, ad, sınıf düzeyi. Aydınlatma metni ve saklama süresi okul yönetimiyle birlikte belirlenir.

**Okul onayı.** Yayına çıkmadan önce okul yönetiminin ve Öğrenci Birliği danışman öğretmeninin onayı alınır.

## 7. Teknik yaklaşım

Agora, Kabine101'den kod ya da teknoloji taşımayan bağımsız bir projedir (6 Aralık 2026 kararı). Kabine101 ayrı bir Go sunucusu ve React arayüzünden oluşur; bu proje ise sayfalarını sunucuda üreten tek parça bir Django sitesidir.

| Parça | Seçim |
| --- | --- |
| Dil ve çatı | Python 3.13, Django 5 |
| Veritabanı | PostgreSQL |
| Giriş ve e-posta doğrulama | django-allauth |
| Sayfa içi etkileşim | htmx (filtreler, durum güncelleme sayfa yenilenmeden) |
| Yerel e-posta | Django'nun konsol/dosya e-posta kutusu |
| Testler | pytest, pytest-django |

Gerekçe:

- Şifre saklama, oturum, form doğrulama, güvenlik korumaları, e-posta, veritabanı güncellemeleri ve iki dil desteği Django'da hazır gelir.
- Site yöneticisinin işleri (hesap yönetimi, moderasyon, işlem günlüğü) Django'nun hazır yönetim panelinde yapılır; Birlik paneli ayrı tasarlanmış sayfalardır.
- Öğrenci, Birlik üyesi ve Birlik yöneticisi rolleri Django'nun yetki gruplarıyla kurulur.
- Prototipteki HTML ve CSS sayfa şablonlarına doğrudan taşınır.
- Okul izin verirse "okul hesabıyla giriş" (Google/Microsoft) ileride aynı kütüphaneyle eklenebilir.

Değerlendirilip seçilmeyenler: Next.js (arayüz yine React olurdu, giriş sistemi parça parça kurulurdu), Supabase/Firebase (öğrenci verisi yurt dışında durur; reşit olmayanlar için KVKK riski).

Prototipler (`prototip/` klasörü) tasarım referansı olarak korunur.

### Temel veri modeli

| Tablo | İçerik |
| --- | --- |
| `accounts` | E-posta, ad, sınıf düzeyi, rol, doğrulama durumu |
| `sessions` | Oturumlar (Django'nun hazır tablosu) |
| `topics` | Sorun türü için konu listesi (iki dilli ad) |
| `submissions` | Tür, başlık, açıklama, konu, türe özel alanlar, durum, gizlilik seçimi, açık/kapalı |
| `submission_updates` | Durum değişiklikleri ve Birlik yanıtları (zaman çizelgesi) |
| `attachments` | Talebe eklenen fotoğraflar |
| `supports` | Açık taleplere verilen destekler (2. sürüm) |
| `announcements` | Duyurular: başlık, metin, görsel, yayın tarihi, sabitleme, arşiv durumu, bağlı etkinlik |
| `events` | Etkinlikler: başlık, başlangıç/bitiş, yer, açıklama, görsel, kaynak öneri (varsa) |
| `audit_log` | Yönetim ve moderasyon işlemleri |

## 8. Aşamalar

| Aşama | İçerik | Çıktı |
| --- | --- | --- |
| 0. Kararlar | Bölüm 9'daki sorular yanıtlanır; okul ve Birlik ile ön görüşme | Onaylanmış kapsam |
| 1. Tasarım | Ekran taslakları: ana sayfa, paylaşım formu, Paylaşımlarım, duyurular, takvim, Birlik paneli | Tıklanabilir HTML prototipi |
| 2a. Kurulum | Python 3.13, Django proje iskeleti, PostgreSQL bağlantısı, git deposu | Boş site yerelde açılıyor |
| 2b. Hesaplar | Okul e-postasıyla kayıt, doğrulama e-postası, giriş, şifre sıfırlama; giriş sayfası prototipten taşınır | Çalışan hesap sistemi |
| 3. Öğrenci akışı | Türe göre değişen paylaşım formu, fotoğraf ekleme, Paylaşımlarım | Öğrenci sorun ve öneri iletip izleyebilir |
| 4. Birlik paneli | Liste, filtre, durum güncelleme, yanıt, e-posta bildirimi | Uçtan uca talep döngüsü |
| 5. Duyurular ve takvim | Duyuru ve etkinlik sayfaları, panelde yönetimleri, öneriyi takvime dönüştürme | Birlik duyuru ve etkinlik yayımlayabilir |
| 6. Güvenlik ve moderasyon | Anonimlik, sınırlar, gizleme, işlem günlüğü, aydınlatma metni | Yayına hazır MVP |
| 6b. Kullanıcı deneyimi | Öğrenci–Birlik yazışması, okunmamış yanıt işareti, Hesabım ve yıllık sınıf onayı, üstlenme ve iç notlar, günlük hatırlatma e-postası, "Sorunun çözüldü mü?" değerlendirmesi | Döngü iki yönlü, takip kolay |
| 7. Pilot | Tek sınıf düzeyiyle 2–3 haftalık deneme, geri bildirim | Düzeltme listesi |
| 8. Yayın | Barındırma, alan adı, gerçek e-posta gönderimi, tüm okula duyuru | Canlı site |
| 9. İkinci sürüm | Gündem ve destek, sonuç sayfası, katılım kaydı, anketler, özet ekranı | — |

Her aşama, bir öncekinin çıktısı görülüp onaylandıktan sonra başlar.

## 9. Karar bekleyen sorular

1. ~~**Anonimlik**~~ (varsayılan seçildi, bkz. bölüm 1): Bölüm 6'daki "Birliğe karşı gizli, güvenlik durumunda açılabilir" modeli uygun mu, yoksa tüm talepler isimli mi olsun?
2. **Gündem sayfası:** Açık paylaşımlar ve oy verme ilk sürümde mi olsun, ikinci sürüme mi kalsın? (Plan ikinci sürümü öneriyor: önce yanıt döngüsünün işlediğini görmek daha güvenli. Ancak etkinlik önerileri oy vermeye en uygun türdür; istenirse yalnızca etkinlik önerileri için ilk sürüme alınabilir.)
3. ~~**Lise öğrencisini ayırt etme**~~ (varsayılan: öğrencinin beyanı, hazırlık dahil): `stu.koc.k12.tr` adresini ortaokul öğrencileri de kullanıyor mu? Kullanıyorsa lise öğrencisi nasıl ayırt edilecek: e-posta biçiminden mi, okuldan alınacak bir listeden mi, öğrencinin kendi beyanından mı? Hazırlık sınıfı dahil mi?
4. ~~**Birlik yapısı**~~ (karar: ortak havuz; takvim ve duyuru yöneticide): Kaç Birlik üyesi panel kullanacak? Paylaşımlar türe göre belirli üyelere mi atanacak (örneğin sponsorluk önerileri sponsorluk sorumlusuna), hepsi ortak havuzda mı duracak?
5. ~~**Yanıt süresi sözü**~~ (karar: 3 gün): Birlik bir talebe kaç gün içinde ilk yanıtı vermeyi taahhüt ediyor? (Sitede yazılacak.)
6. **Okul yönetimi:** Okul yönetiminden bir kişi panele erişecek mi, yoksa Birlik talepleri okul yönetimine site dışında mı iletecek?
7. ~~**Dil**~~ (varsayılan: ikisi birlikte): Türkçe + İngilizce birlikte mi, önce yalnızca Türkçe mi?
8. **Barındırma ve alan adı:** Site nerede yayınlanacak, okul bir alt alan adı verebilir mi?
9. ~~**Tasarım dili**~~ (prototipteki kimlik kullanılır): Kabine101'in görsel kimliğiyle akraba mı olsun, tamamen ayrı bir kimlik mi?
10. **Duyuru ve takvimi kim görür:** Yalnızca giriş yapmış öğrenciler mi, yoksa giriş yapmadan herkes mi? (Plan yalnızca giriş yapmış öğrencileri öneriyor: etkinlik yeri ve saati okul dışına açık olmamalı.)
11. **Duyuru bildirimi:** Yeni duyuru öğrencilere e-posta ile de gitsin mi, yalnızca sitede mi görünsün? (Plan yalnızca siteyi öneriyor; her duyuruda e-posta kısa sürede okunmaz hale gelir. İstenirse Birlik yöneticisi tek tek duyurular için "e-posta da gönder" seçebilir.)
12. **Takvimin kapsamı:** Yalnızca Birlik etkinlikleri mi, kulüp etkinlikleri ve okul takvimi (sınav haftaları, tatiller) de gösterilsin mi?

## 10. Başarı ölçütleri

- Pilot süresince gelen taleplerin tamamının yanıt alması
- İlk yanıtın taahhüt edilen süre içinde verilme oranı
- Dönem içinde en az bir talep ileten öğrenci sayısı
- "Çözüldü" durumuna ulaşan talep sayısı ve bunların öğrencilere duyurulması
