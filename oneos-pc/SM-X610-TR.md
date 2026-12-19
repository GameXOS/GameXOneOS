# Galaxy Tab S9 FE+ Wi-Fi · SM-X610

**19 Aralık 2026 · Development · Fiziksel deneme için dur.** Bu dalda tablete
yüklenecek Windows ARM64 paketi yok. QEMU imajını, EFI dosyalarını ve sanal
ACPI tablolarını tablete yazma. Önyükleyici kilidini ve doğrulama ayarlarını koru.

## Neyi doğruladık?

[Android envanteri](hardware/SM-X610.json) SM-X610, gts9fepwifi ve s5e8835
eşleşmesini gösteriyor. X610XXUGFZK4 Android derlemesinde **önyükleyici kilitli** ve Android doğrulanmış açılış değeri
`green`. Bu gözlem Windows UEFI Secure Boot durumunu belirlemiyor.
`13500000.ufs` Android tarafındaki denetleyici adıdır. Windows UFS sürücüsü
bu bilgiyle doğrulanamaz.

[UEFI menü testi](https://github.com/GameXOS/GameXOneOS/actions/runs/50414719429)
QEMU üzerinde yalnızca Recovery tanı ekranını açtı.
[Geçiş ve yedek testlerinde](https://github.com/GameXOS/GameXOneOS/actions/runs/50429143641)
tek seferlik seçim ve döngü denetimi bellekte çalıştı. Sanal diskin özeti
değişmedi. Gerçek tablet yedeği alınmadı ve geri yükleme denenmedi.
[OneOS'un bu sürümü](https://github.com/fahadalijaved/OneOS/blob/02627f8e9f9349a10803b4ac0a454b841071aec4/README.md)
One UI çekirdeğini paylaşıyor. Bağımsız OneOS önyükleyicisi doğrulanmadı.

## Fiziksel denemeden önce gereken kanıtlar

Herhangi bir madde eksikse dur. Bu liste kurulum izni vermez.

- [ ] Model, cihaz kodu, SoC, güncel Android derlemesi ve önyükleyici sürümü eşleşiyor.
- [ ] SM-X610 için yetkili UEFI açılış yolu, ACPI tabloları ve bağımsız OneOS hedefi doğrulandı.
- [ ] Windows ARM64 sürücüleri için donanım kimliği, kaynak, imza ve sürüm eşleşiyor.
      UFS, USB, ekran, dokunmatik, kalem, tuşlar, Wi-Fi, güç ve sıcaklık yönetimi incelendi.
- [ ] Kullanıcının yasal Windows ARM64 medyası güvenilir SHA-256 değeriyle eşleşiyor.
      EFI imzası, kurulum ve açılış imajlarının mimarisi doğrulandı.
- [ ] Şarj, pil ve sıcaklık güvenli. Dahili disk kimliği, GPT kopyaları, EFI, varsa A/B
      yuvaları, ayrılmamış alan ve şifreli kullanıcı verilerinin korunması doğrulandı.
- [ ] Kişisel verilerin ayrı yedeği ve cihazla sürüme bağlı GPT, boot, vbmeta, varsa
      recovery ve değişecek EFI dosyalarının yedekleri bağımsız özetlerle kontrol edildi.
- [ ] Üreticinin onayladığı geri dönüş yöntemi tam model ve önyükleyici sürümü için
      doğrulandı. Veri kaybı riski ve işlemi kimin uygulayacağı açıkça belirlendi.

## Fabrika sistemine dönüş

[Samsung Türkiye SM-X610 desteği](https://www.samsung.com/tr/support/model/SM-X610NLIATUR/)
ve [yetkili servis merkezi](https://www.samsung.com/tr/support/service-center/)
üzerinden tam model ve yazılım sürümüne göre orijinal sistemin geri yüklenebilirliğini,
bölüm tablosu onarımını ve veri kaybı olasılığını teyit et. Bunlar başvuru kanallarıdır.
Bu projede değiştirilmiş GPT ve açılış bölümlerini geri yükleyen doğrulanmış bir
SM-X610 fabrika paketi yok. Fabrika ayarlarına sıfırlamayı bölüm onarımı sayma.
Disk uyuşmazlığında, doğrulama hatasında, açılış döngüsünde veya beklenmedik veri
silme isteminde yeni işlem başlatma. Ekrandaki genel hata kodunu kaydet ve destek al.

## Bekleyen fiziksel testler

Aşağıdakilerin hiçbiri çalıştırılmadı. Önkoşullar tamamlanana kadar bekle.

| Test | Başarı için gereken gözlem |
|---|---|
| Soğuk açılış | Kapalı cihazdan menüye ulaşılması ve her hedefin ayrı ayrı açılması |
| OneOS → Windows | Tek seferlik seçimle Windows 11 ARM64 masaüstü ve çalışan UFS erişimi |
| Windows → OneOS | Doğru OneOS oturumu ve varsayılan seçimin korunması |
| Kurtarma | Başarısız başlangıçtan yetkili kurtarma yoluna dönüş ve iki sistemin verilerinin korunması |
| Donanım | Dokunmatik, kalem, USB, ağ, ses, güç, sıcaklık ve uyku testlerinin ayrı sonuçları |

## Kişisel kayıtları paylaşmadan geri bildirim

Mevcut bir OneOS bulgu ZIP'i varsa bilgisayarda Python 3.11 veya üzeriyle
`oneos-pc` klasöründen aşağıdaki komutu kullanabilirsin. Cihaza bağlanmaz.

```sh
python x610_share.py "findings-SM-X610-2026-12-18.zip"
```

Araç iki metin kaydından sabit alanlar üretir. Bir yolun görülmesi sürücünün
çalıştığını göstermez. Eksik bilgi `null`, gözlenmeyen yol `false` olarak görünür.
Çıktıyı paylaşmadan önce gözden geçir. ZIP'i, ham logu, seri numarasını, disk
kimliğini, hesap adresini, anahtarları, yedekleri veya ekran fotoğraflarını gönderme.

```text
Model                SM-X610
Ortam               Android envanteri / QEMU / fiziksel test
Proje commit'i      …
Test                …
Sonuç               denenmedi / engellendi / geçti / hata
Beklenen davranış   …
Gözlenen davranış   …
Genel hata kodu     …
Ayıklanmış özet     …
```
