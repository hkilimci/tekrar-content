# Tekrar hazır içerik kataloğu

Bu depo, Tekrar uygulamasının **Hazır İçerikler** ekranındaki zikir ve terkipleri GitHub Pages üzerinden sunar.
[Canlı katalog manifesti](https://hkilimci.github.io/tekrar-content/manifest.json)

## Metin kaynakları

- Namaz sonrası istiğfar ve tesbihatın adımları iki ayrı rivayete dayanır. [Sahîh-i Müslim 591](https://sunnah.com/muslim:591) · [Sahîh-i Müslim 597a](https://sunnah.com/muslim:597a)
- Kısa salavat, Buhârî’deki salât duasının başlangıcıdır. Günlük terkipteki 100’er tekrar uygulamanın önerdiği hedeflerdir. [Sahîh-i Buhârî 6357](https://sunnah.com/bukhari:6357)
- Kelime-i tevhid Muhammed sûresinin 19. âyetinde geçer. İhlâs kaydı sûrenin dört âyetini içerir. [Muhammed 47/19](https://kuran.diyanet.gov.tr/tefsir/Muhammed-suresi/4564/19-ayet-tefsiri) · [İhlâs 112](https://kuran.diyanet.gov.tr/tefsir/sure/112)

- Vesveseden korunmak için örnek terkip: [Haşr 59/23](https://quran.com/59/23), [Tevbe 9/51](https://quran.com/9/51), [Tevbe 9/129](https://quran.com/9/129) (dua bölümü), [Mü’minûn 23/97–98](https://quran.com/23/97-98) (97. âyetin dua bölümü), [Sâffât 37/7](https://quran.com/37/7), [Fussilet 41/36](https://quran.com/41/36), [Felak 113](https://quran.com/al-falaq). Son dua [Tirmizî 3528](https://sunnah.com/tirmidhi:3528) lafzıyla verilmiştir (Tirmizî: hasen garîb; Darussalam: zayıf); [Ebû Dâvûd 3893](https://sunnah.com/abudawud:3893) rivayetinde `ve ikâbihî` yoktur. Terkibin sırası ve 100/7/3 tekrar hedefleri paylaşılan içerikten alınmıştır; bir bütün olarak hadisle sabit oldukları doğrulanmamıştır. Kitap sayfası görselleri yayın hakları teyit edilmediğinden eklenmemiştir. Türkçe anlamlar sadeleştirilerek yeniden ifade edilmiştir.

```
tekrar-content/
├── manifest.json     sürüm, kategoriler, içerik dosyalarının boyutu ve SHA-256 özeti
├── dhikrs.json       zikirler
├── routines.json     terkipler (zikirlere kaynak kimliğiyle başvurur)
├── media/            zikirlerin görselleri
├── tools/catalog.py  doğrulama ve manifest özetlerini güncelleme
└── .github/workflows/pages.yml   doğrulayıp GitHub Pages'e yayınlar
```

## Yayınlama (bir kez)

Bu klasörün **içeriği** yeni reponun köküne gider (klasörün kendisi değil).

```bash
# 1. Public repoyu oluştur
gh repo create hkilimci/tekrar-content --public --description "Tekrar hazır zikir ve terkip kataloğu"

# 2. İçeriği yeni repoya kopyala ve gönder
git clone https://github.com/hkilimci/tekrar-content.git
cp -R path/to/TekrarApp/content/. tekrar-content/
cd tekrar-content
python3 tools/catalog.py            # "catalog is valid" yazmalı
git add -A && git commit -m "Add catalog" && git push origin HEAD:main

# 3. GitHub Pages'i Actions ile yayınlamaya ayarla ve iş akışını çalıştır
#    (Pages açılmadan önce itilen ilk çalıştırma başarısız olabilir; bu normaldir.)
gh api -X POST repos/hkilimci/tekrar-content/pages -f build_type=workflow
gh workflow run pages.yml --repo hkilimci/tekrar-content

# 4. Workflow bitince doğrula
gh run watch --repo hkilimci/tekrar-content
curl -fsS https://hkilimci.github.io/tekrar-content/manifest.json
```

Pages adresi farklıysa (başka kullanıcı/repo adı veya özel alan adı) iki yerde güncelleyin; sonu `/` ile bitmelidir:

- Android: `CatalogEndpoint.BASE_URL` (`android/app/src/main/java/app/tekrar/data/CatalogEndpoint.kt`)
- iOS: `CatalogEndpoint.baseURL` (`ios/TekrarCore/Sources/TekrarData/Catalog/`)

`pages.yml` içindeki eylemler sürüm etiketiyle (`@v4` gibi) çağrılır; ana repodaki iş akışları gibi tam
commit SHA'sına sabitlemek isterseniz yayından önce değiştirin.

## İçerik eklemek veya değiştirmek

1. `dhikrs.json` / `routines.json` dosyalarını düzenleyin. Görsel eklemek için aşağıya bakın.
2. `python3 tools/catalog.py --write` çalıştırın: içeriği doğrular, `manifest.json` içindeki `files` özetlerini günceller.
3. `manifest.json` içinde `contentVersion` değerini bir artırın ve `updatedAt` değerini güncelleyin.
4. `main`'e gönderin. İş akışı yeniden doğrular ve yayınlar; geçersiz katalog yayınlanmaz.

Uygulamalar kataloğu en fazla 24 saatte bir kontrol eder; yeni sürüm kullanıcılara en geç o zaman ulaşır.
Kullanıcının kütüphanesine daha önce eklediği içerik **hiçbir zaman otomatik değişmez.**

## Şema (sürüm 1)

Android ve iOS aynı dosyaları okur. Bilinmeyen alanlar yok sayılır; bu yüzden aynı şema sürümü içinde
isteğe bağlı yeni alanlar eklenebilir. Tanımlı bir alanın türü yanlışsa bütün katalog reddedilir.

### `manifest.json`

| Alan | Tür | Açıklama |
|---|---|---|
| `format` | metin | Her zaman `app.tekrar.catalog`. |
| `schemaVersion` | tam sayı | `1`. Uygulama daha yeni bir şema görürse kataloğu kullanmaz ve "uygulamayı güncelleyin" der. |
| `contentVersion` | tam sayı ≥ 1 | İçerik her değiştiğinde artar. |
| `updatedAt` | ISO-8601 an | Örn. `2026-11-22T00:00:00Z`. |
| `categories[]` | liste | `id` (aşağıdaki kimlik kuralı) ve `names`: dil kodundan ada harita (`tr`, `en`, `ar`…). Gösterimde uygulama dili, sonra `en`, sonra ilk ad kullanılır. |
| `files.dhikrs`, `files.routines` | nesne | `path` (tabana göre yol), `bytes` (dosya boyutu), `sha256` (küçük harf, 64 karakter). `tools/catalog.py --write` bunları hesaplar. |

İçerik dosyaları `path?v=<contentVersion>` adresinden indirilir; bayt sayısı ve SHA-256 manifest ile eşleşmezse
(ör. CDN eski dosyayı sunuyorsa) katalog reddedilir ve kullanıcının son geçerli önbelleği korunur.

### `dhikrs.json` → `{ "items": [ … ] }`

| Alan | Zorunlu | Açıklama |
|---|---|---|
| `id` | evet | **Kaynak kimliği.** Benzersiz ve **hiç değişmez** (aşağıya bakın). |
| `name` | evet | Ad, boş olamaz (≤ 200). |
| `category` | evet | `manifest.categories` içinde tanımlı bir kimlik. |
| `language` | evet | Metinlerin dili, BCP-47 benzeri (`tr`, `en`, `ar`, `pt-BR`). |
| `description` | hayır | Listede görünen kısa açıklama (≤ 1000). Kütüphaneye kaydedilmez. |
| `arabicText`, `transliteration`, `meaning` | hayır | Arapça metin, okunuş, anlam (her biri ≤ 20 000). |
| `source` | hayır | Kaynak bilgisi (≤ 500); zikrin `source` alanına yazılır. |
| `repetitionCount` | hayır | Tam sayı > 0 ya da `null`: zikrin varsayılan tekrar sayısı. |
| `images` | hayır | En fazla 8: `{ "path": "media/ad.png", "sha256": "…" }`. Aşağıya bakın. |

### `routines.json` → `{ "items": [ … ] }`

`id`, `name`, `category`, `language`, `description`, `source` zikirlerdeki gibidir. Ek olarak:

| Alan | Zorunlu | Açıklama |
|---|---|---|
| `steps` | evet | Sıralı adımlar (1–100). Sıra, listedeki konumdur. |
| `steps[].dhikrId` | evet | `dhikrs.json` içindeki bir zikrin kaynak kimliği. Aynı zikir birden çok adımda ve birden çok terkipte kullanılabilir. |
| `steps[].targetCount` | evet | Tam sayı > 0. **Sınırsız adım için `null` yazın; alanı atlamak hatadır.** Sınırsız adım yalnızca son adım olabilir. |
| `steps[].soundOn` | hayır | Varsayılan `true`. |

Terkip kuralları uygulamanın kendi terkip kurallarıdır (`RoutineRules`): ad boş olamaz, en az bir adım, hedefler
pozitif, sınırsız adım sonda. Uygulama terkibe `description` ve `source` değerlerini alt alta açıklama olarak yazar.

### Kimlik kuralı

`id` değerleri `[a-z0-9][a-z0-9._-]{0,63}` biçimindedir (`dhikr.subhanallah`, `routine.namaz-sonrasi-tesbihat`).

- Bir `id` yayınlandıktan sonra **asla değiştirilmez ve başka bir içerik için yeniden kullanılmaz.** Uygulama,
  bir içeriğin kütüphanede olduğunu bu kimlikle anlar ("Eklendi" işareti, yinelenen eklemeyi önleme).
- İçeriğin metnini düzeltmek serbesttir; kimlik aynı kalır. Kullanıcılarda önceden eklenmiş kopyalar değişmez.
- Bir içeriği kaldırmak güvenlidir: eklemiş kullanıcıların kopyası kalır. Yerine yeni içerik koyacaksanız yeni kimlik verin.

### Görseller

Görseller `media/` altında durur ve **yalnızca kullanıcı içeriği eklediğinde indirilir** (listede önizlenmez).

- Yol `media/<ad>.png|jpg|jpeg|webp`; her görselin `sha256` değeri `images` girdisinde yazılıdır (`sha256sum media/ad.png`).
- En fazla 5 MB. Uygulama indirileni özetle doğrular, gerçekten bir resim olduğunu denetler ve kullanıcının kendi
  eklediği bir fotoğraf gibi saklar; düzenleme, silme ve paylaşma aynen çalışır.
- Bir terkibin zikri daha önce eklenmişse görsel yeniden indirilmez.

### Sürüm uyumu

- Aynı şema içinde: yeni isteğe bağlı alanlar eklemek serbesttir, mevcut alanın anlamı değişmez.
- Uyumsuz değişiklik gerekirse `schemaVersion` artar ve yeni dosyalar **yeni bir klasörde** (`v2/`) yayınlanır; eski
  uygulamalar kökteki sürüm 1 dosyalarını okumaya devam eder.

### Sınırlar

Manifest ≤ 64 KB, `dhikrs.json` ≤ 2 MB, `routines.json` ≤ 1 MB, dosya başına ≤ 2000 öğe. Bu sınırlar uygulamada da
uygulanır; aşan indirme bırakılır.

## Yerelde doğrulama

```bash
python3 tools/catalog.py          # doğrular; manifest özetleri eskiyse hata verir
python3 tools/catalog.py --write  # doğrular ve manifest özetlerini günceller
```

Betik yalnızca Python 3 standart kütüphanesini kullanır. Kendi testleri: `python3 -I -m unittest discover -s tools -p "test_*.py"`.
Doğrulayıcı uygulamalarla aynı kuralları uygular (ör. `updatedAt` yalnızca `...Z` biçimindedir, kimlikler tam eşleşir);
uygulamalar tek bir hatada bütün kataloğu reddettiği için kuralları gevşetmeyin.
