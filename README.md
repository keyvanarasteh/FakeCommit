# 🎓 Tersine Mühendislik Eğitimi & Git Commit Manipülasyonu

Bu repo, **tersine mühendislik** (reverse engineering) ve **Git commit geçmişi manipülasyonu** konularını öğretmek amacıyla hazırlanmış bir eğitim materyalidir.

> ⚠️ **Uyarı:** Bu içerikler yalnızca eğitim amaçlıdır. Yetkisiz sistemlere erişim yasadışıdır.

---

## 📋 İçindekiler

- [Proje Hakkında](#proje-hakkında)
- [Git Commit Manipülasyonu Nedir?](#git-commit-manipülasyonu-nedir)
- [6 Aylık Senaryo](#6-aylık-senaryo)
- [Teknik Detaylar](#teknik-detaylar)
- [Nasıl Tespit Edilir?](#nasıl-tespit-edilir)
- [Klasör Yapısı](#klasör-yapısı)

---

## 🔍 Proje Hakkında

Bu proje iki temel konuyu birleştirmektedir:

1. **Sızma Testi (Pentest) Araçları:** Keşiften raporlamaya kadar bir sızma testinin tüm aşamalarını kapsayan örnek araçlar.
2. **Git Geçmişi Manipülasyonu:** Git'in tarih mekanizmasının nasıl çalıştığını ve commit geçmişinin nasıl yapay olarak oluşturulabileceğini gösteren bir demo.

Bu repodaki tüm commit'ler, **tek seferde** oluşturulmuş ancak **6 aylık bir zaman dilimine** yayılmış gibi görünecek şekilde tarihlendirilmiştir.

---

## 🕰️ Git Commit Manipülasyonu Nedir?

Git'te her commit iki farklı zaman damgasına sahiptir:

| Tarih Türü | Açıklama | Ortam Değişkeni |
|---|---|---|
| **Author Date** | Kodun yazıldığı tarih | `GIT_AUTHOR_DATE` |
| **Committer Date** | Commit'in oluşturulduğu tarih | `GIT_COMMITTER_DATE` |

### Nasıl Yapılır?

```bash
# Tek bir commit'i geçmişe tarihleme
GIT_AUTHOR_DATE="2025-11-05 10:30:00" \
GIT_COMMITTER_DATE="2025-11-05 10:30:00" \
git commit -m "feat: initial commit"
```

Bu yöntemle GitHub contribution graph'ında istediğiniz tarihlerde yeşil kutucuklar oluşturabilirsiniz.

---

## 📅 6 Aylık Senaryo

Bu repodaki commit'ler, bir sızma testi projesinin 6 aylık gelişim sürecini simüle etmektedir:

```mermaid
graph TD
    A["🏁 Başlangıç"] --> B["Ay 1: Keşif<br/>(Kasım 2025)"]
    B --> C["Ay 2: Zafiyet Tarama<br/>(Aralık 2025)"]
    C --> D["Ay 3: Sömürü<br/>(Ocak 2026)"]
    D --> E["Ay 4: Post-Exploitation<br/>(Şubat 2026)"]
    E --> F["Ay 5: Raporlama<br/>(Mart 2026)"]
    F --> G["Ay 6: Final<br/>(Nisan-Mayıs 2026)"]
    G --> H["🚀 v1.0 Release"]

    style A fill:#2d333b,stroke:#539bf5,color:#adbac7
    style B fill:#1a4b77,stroke:#539bf5,color:#adbac7
    style C fill:#1a4b77,stroke:#539bf5,color:#adbac7
    style D fill:#6b3030,stroke:#e5534b,color:#adbac7
    style E fill:#6b3030,stroke:#e5534b,color:#adbac7
    style F fill:#2b4a2b,stroke:#57ab5a,color:#adbac7
    style G fill:#2b4a2b,stroke:#57ab5a,color:#adbac7
    style H fill:#2d333b,stroke:#539bf5,color:#adbac7
```

### Ay 1 — Keşif (Reconnaissance) 🔎
> **Kasım 2025**

- Port tarayıcı (`recon/port_scanner.py`)
- Subdomain keşif aracı (`recon/subdomain_enum.sh`)
- Hedef sistem hakkında bilgi toplama

### Ay 2 — Zafiyet Tarama (Vulnerability Scanning) 🛡️
> **Aralık 2025**

- SQL Injection tespit mantığı (`vuln/sqli_detector.py`)
- XSS tarayıcı (`vuln/xss_scanner.py`)
- Otomatik zafiyet tespiti

### Ay 3 — Sömürü (Exploitation) 💥
> **Ocak 2026**

- Buffer overflow şablonu (`exploit/bof_template.c`)
- Reverse shell payload üreteci (`exploit/payload_gen.py`)
- Hedef sisteme erişim kazanma

### Ay 4 — Sömürü Sonrası (Post-Exploitation) 🔓
> **Şubat 2026**

- Linux yetki yükseltme kontrolcüsü (`post_exploit/privesc.sh`)
- DNS üzerinden veri sızdırma (`post_exploit/exfil.py`)
- Kalıcılık ve yanal hareket

### Ay 5 — Raporlama & Otomasyon 📝
> **Mart 2026**

- Markdown rapor şablonu (`reports/template.md`)
- Tüm araçları çalıştıran otomasyon scripti (`scan_all.sh`)

### Ay 6 — Final & Optimizasyon 🚀
> **Nisan–Mayıs 2026**

- Kod optimizasyonları
- Dokümantasyon güncellemeleri
- v1.0 sürüm yayını

---

## ⚙️ Teknik Detaylar

### Kullanılan Otomasyon Scripti

```bash
#!/bin/bash
create_commit() {
    local date="$1"
    local msg="$2"
    local file="$3"
    local content="$4"

    mkdir -p "$(dirname "$file")"
    echo -e "$content" > "$file"
    git add "$file"
    GIT_AUTHOR_DATE="$date" GIT_COMMITTER_DATE="$date" \
    git commit -m "$msg"
}

# Örnek kullanım
create_commit "2025-11-05 10:30:00" \
    "feat: add port scanner" \
    "recon/port_scanner.py" \
    "import socket\n..."
```

### Gerçekçi Görünmesi İçin İpuçları

| Teknik | Açıklama |
|---|---|
| **Rastgele saatler** | Her commit farklı saatte (09:00–21:00) |
| **Farklı commit mesajları** | `feat:`, `fix:`, `docs:`, `chore:` prefix'leri |
| **Mantıksal sıralama** | Önce keşif, sonra sömürü — gerçekçi akış |
| **Farklı dosyalar** | Her commit farklı dosyalarda değişiklik |

---

## 🕵️ Nasıl Tespit Edilir?

Sahte commit geçmişini tespit etmek mümkündür:

```bash
# Tüm commit'lerin Author ve Committer tarihlerini karşılaştır
git log --format="%H %ai %ci"

# Eğer tüm commit'lerin committer date'i aynı güne
# düşüyorsa → muhtemelen toplu oluşturulmuştur

# GPG imzası kontrolü
git log --show-signature
# İmzasız commit'ler doğrulanamaz
```

### Kırmızı Bayraklar 🚩

- Tüm commit'lerin `committer date`'i aynı gün
- GPG imzası bulunmaması
- Çok düzenli commit aralıkları (gerçek hayatta olağandışı)
- `git reflog` incelendiğinde tek seferde oluşturulduğu görülür

---

## 📁 Klasör Yapısı

```
.
├── README.md                    # Bu dosya
├── COMMIT-MANIPULATION.md      # Detaylı manipülasyon senaryosu
├── recon/                      # Keşif araçları
│   ├── port_scanner.py
│   ├── subdomain_enum.sh
│   └── README.md
├── vuln/                       # Zafiyet tarayıcılar
│   ├── sqli_detector.py
│   └── xss_scanner.py
├── exploit/                    # Sömürü araçları
│   ├── bof_template.c
│   └── payload_gen.py
├── post_exploit/               # Sömürü sonrası araçlar
│   ├── privesc.sh
│   └── exfil.py
├── reports/                    # Rapor şablonları
│   └── template.md
├── scan_all.sh                 # Otomasyon scripti
└── VERSION                     # Sürüm bilgisi
```

---

## 📜 Lisans

Bu proje yalnızca **eğitim ve araştırma** amaçlıdır. Kötüye kullanımdan kullanıcı sorumludur.

---

*Bu repo, [Tersine Mühendislik Eğitimi](https://github.com/keyvanarasteh/FakeCommit) kapsamında oluşturulmuştur.*
