# 🔍 Sahte Git Commit Tespiti: Kapsamlı Algoritma ve Metodoloji

Bu belge, büyük ölçekli projelerde manipüle edilmiş (sahte tarihli, sahte yazarlı veya toplu üretilmiş) git commit'lerinin tespit edilmesine yönelik profesyonel bir kılavuzdur.

---

## 📋 İçindekiler

1. [Giriş ve Tehdit Modeli](#1-giriş-ve-tehdit-modeli)
2. [Tespit Katmanları](#2-tespit-katmanları)
3. [Katman 1: Zaman Damgası Analizi](#3-katman-1-zaman-damgası-analizi)
4. [Katman 2: Yazar Kimlik Doğrulama](#4-katman-2-yazar-kimlik-doğrulama)
5. [Katman 3: İçerik ve Davranış Analizi](#5-katman-3-içerik-ve-davranış-analizi)
6. [Katman 4: İstatistiksel Anomali Tespiti](#6-katman-4-istatistiksel-anomali-tespiti)
7. [Katman 5: Reflog ve Sunucu Tarafı Forensik](#7-katman-5-reflog-ve-sunucu-tarafı-forensik)
8. [Katman 6: CI/CD ve Harici Doğrulama](#8-katman-6-cicd-ve-harici-doğrulama)
9. [Tespit Algoritması Akış Şeması](#9-tespit-algoritması-akış-şeması)
10. [Pratik Komutlar ve Araçlar](#10-pratik-komutlar-ve-araçlar)
11. [Sonuç ve Öneriler](#11-sonuç-ve-öneriler)

---

## 1. Giriş ve Tehdit Modeli

### Neden Önemli?

Sahte commit geçmişi şu amaçlarla kullanılabilir:

| Motivasyon | Risk Seviyesi | Açıklama |
|---|---|---|
| CV/Portfolyo şişirme | 🟡 Orta | GitHub contribution graph'ını yeşillendirme |
| Fikri mülkiyet sahteciliği | 🔴 Yüksek | "Bu kodu ben yazdım" iddiası |
| Supply-chain saldırısı | 🔴 Kritik | Zararlı kodu eski tarihe gizleme |
| Audit/compliance kaçırma | 🔴 Yüksek | Denetim geçmişini manipüle etme |
| Backdoor gizleme | 🔴 Kritik | Zararlı kodu eski bir commit'e gömme |

### Git'in Güven Modeli

Git **dağıtık** bir sistemdir ve varsayılan olarak commit meta verilerine **güvenmez**. Author, tarih ve e-posta alanları tamamen kullanıcı tarafından belirlenir. Bu, Git'in bir **zayıflığı** değil, tasarım kararıdır — ancak doğrulama mekanizmaları (GPG imza gibi) kullanılmadığında manipülasyona açıktır.

---

## 2. Tespit Katmanları

```mermaid
graph TB
    A["🎯 Şüpheli Repo"] --> B["Katman 1<br/>Zaman Damgası Analizi"]
    B --> C["Katman 2<br/>Yazar Kimlik Doğrulama"]
    C --> D["Katman 3<br/>İçerik Analizi"]
    D --> E["Katman 4<br/>İstatistiksel Anomali"]
    E --> F["Katman 5<br/>Reflog Forensik"]
    F --> G["Katman 6<br/>Harici Doğrulama"]
    G --> H["📊 Sonuç Raporu"]

    style A fill:#e5534b,stroke:#e5534b,color:#fff
    style H fill:#57ab5a,stroke:#57ab5a,color:#fff
```

Her katman bağımsız çalışır ve bir **güven skoru** üretir. Toplam skor, commit'in sahte olma olasılığını belirler.

---

## 3. Katman 1: Zaman Damgası Analizi

Bu en güçlü tespit katmanıdır, çünkü saldırganların çoğu buradaki ince detayları gözden kaçırır.

### 3.1 Author Date vs Committer Date Karşılaştırması

Her Git commit'inde iki tarih vardır:

```
Author Date (AD):    Kodun yazıldığı iddia edilen tarih
Committer Date (CD): Commit'in gerçekte oluşturulduğu tarih
```

**Normal bir commit'te:** AD ≈ CD (saniyeler farkla)
**Rebase/cherry-pick'te:** AD < CD (makul fark)
**Sahte commit'te:** AD ≪ CD veya AD = CD ama her ikisi de sahte

#### Tespit Komutu:

```bash
# Tüm commit'lerin AD ve CD farkını hesapla
git log --format="%H | AD: %ai | CD: %ci" | head -20

# Farkı saniye cinsinden hesaplayan script
git log --format="%at %ct" | while read ad cd; do
    diff=$((cd - ad))
    if [ $diff -gt 86400 ]; then  # 1 günden fazla fark
        echo "⚠️  SUSPICIOUS: diff=${diff}s ($(echo "$diff/3600" | bc)h)"
    fi
done
```

### 3.2 Timezone Tutarsızlığı

Saldırgan farklı timezone'da çalışıyorsa, commit saatleri ile timezone bilgisi çelişebilir:

```bash
# Timezone dağılımını kontrol et
git log --format="%ai" | grep -oP '[+-]\d{4}$' | sort | uniq -c | sort -rn
```

**Kırmızı Bayrak:** Bir Türkiye'de yaşayan geliştirici (+0300) aniden UTC veya PST timezone ile commit atıyorsa şüphelidir.

### 3.3 Çalışma Saati Analizi

```bash
# Commit saatlerinin dağılımını incele
git log --format="%ai" | awk '{print $2}' | cut -d: -f1 | sort | uniq -c | sort -k2 -n
```

**Kırmızı Bayrak:** Tüm commit'ler mesai saatlerinde (09:00–18:00) mükemmel dağılıyorsa ve hiç gece/hafta sonu commit yoksa, bu yapay bir dağılım olabilir.

### 3.4 Tarih Boşlukları ve Kümelenme

```bash
# Ardışık commit'ler arası süreyi hesapla
git log --format="%at" --reverse | awk '
NR > 1 { 
    diff = $1 - prev
    days = diff / 86400
    printf "%.1f gün\n", days
}
{ prev = $1 }'
```

**Kırmızı Bayrak:** Commit'ler arasında çok düzenli aralıklar (tam 7 gün, tam 14 gün) → algoritmik üretim.

---

## 4. Katman 2: Yazar Kimlik Doğrulama

### 4.1 GPG İmza Kontrolü

```bash
# Tüm commit'lerin imza durumunu kontrol et
git log --format="%H %G? %GS %ai" 

# G? değerleri:
# G = İyi (geçerli imza)
# B = Kötü imza
# U = Bilinmeyen anahtar
# N = İmza yok
# E = İmza süresi dolmuş
```

**İmzasız commit'ler doğrulanamaz.** Büyük projelerde tüm commit'lerin imzalı olması beklenir.

### 4.2 Yazar E-posta Doğrulama

```bash
# Tüm yazar e-postalarını listele
git log --format="%ae" | sort -u

# GitHub verified e-posta kontrolü
# GitHub'da her commit "Verified" rozeti taşımalı
```

### 4.3 Committer vs Author Tutarsızlığı

```bash
# Author ve Committer farklı mı?
git log --format="A: %an <%ae> | C: %cn <%ce>" | grep -v "$(git log --format='%an' | head -1)"
```

---

## 5. Katman 3: İçerik ve Davranış Analizi

### 5.1 Commit Mesajı Kalıp Analizi

```bash
# Mesaj kalıplarını incele
git log --format="%s" | sort | uniq -c | sort -rn | head -20

# Tekrarlayan kalıplar şüphelidir
# Örn: "Update file_1", "Update file_2" → otomatik üretim
```

**Kırmızı Bayraklar:**
- Tüm mesajlar aynı format/template
- Mesaj karmaşıklığı commit içeriğiyle orantısız
- Conventional commits formatı kullanılıyor ama içerik anlamsız

### 5.2 Diff Büyüklüğü Analizi

```bash
# Her commit'in eklenen/silinen satır sayısı
git log --oneline --stat | grep -E "^\s+\d+ file"

# Detaylı analiz
git log --format="%H %ai" --shortstat | paste - - - | \
    awk '{print $1, $2, $3, $NF}'
```

**Kırmızı Bayrak:** Her commit tam olarak aynı miktarda değişiklik içeriyorsa (örneğin hep 1-2 satır) → otomatik üretim.

### 5.3 Dosya Değişiklik Sırası

Gerçek bir projede dosya değişiklikleri **organik** bir akış izler:
1. Önce config/setup dosyaları
2. Sonra core modüller
3. Ardından testler
4. En son dokümantasyon

```bash
# Hangi dosyalar hangi sırayla değiştirilmiş?
git log --reverse --name-only --format="--- %ai ---"
```

**Kırmızı Bayrak:** Dosyalar alfabetik sırayla veya hiç bağlantısız bir sırayla değiştirilmişse → yapay.

### 5.4 Kod Kalitesi Tutarlılığı

İlk commit ile son commit arasında kod stili **aynı olgunlukta** ise şüphelidir. Gerçek bir projede:
- Erken commit'lerde daha ham kod
- Sonraki commit'lerde refactoring izleri
- Zamanla artan test coverage

---

## 6. Katman 4: İstatistiksel Anomali Tespiti

### 6.1 Benford Yasası (Commit Saatleri)

Gerçek commit saatleri Benford dağılımına yakın olmalıdır. Yapay tarihler genellikle uniform dağılım gösterir.

```bash
# Saat dağılımı histogramı
git log --format="%ai" | awk '{split($2,a,":"); print a[1]}' | \
    sort | uniq -c | awk '{printf "%s: %s ", $2, $1; 
    for(i=0;i<$1;i++) printf "█"; print ""}'
```

### 6.2 Gün-Saat Isı Haritası

```bash
# Hafta günü + saat matrisi
git log --format="%ai" | awk '{
    cmd = "date -d \""$1" "$2"\" +%u"
    cmd | getline dow
    close(cmd)
    split($2,t,":")
    print dow, t[1]
}' | sort | uniq -c | sort -k2,2n -k3,3n
```

**Kırmızı Bayrak:** Isı haritasında çok homojen bir dağılım → yapay.

### 6.3 Commit Aralığı Standart Sapması

```bash
# Aralıkların standart sapmasını hesapla
git log --format="%at" --reverse | awk '
NR > 1 { 
    diff = $1 - prev
    sum += diff
    sumsq += diff*diff
    n++
}
{ prev = $1 }
END {
    mean = sum/n
    variance = sumsq/n - mean*mean
    stddev = sqrt(variance)
    printf "Ortalama: %.0f sn (%.1f gün)\n", mean, mean/86400
    printf "Std Sapma: %.0f sn (%.1f gün)\n", stddev, stddev/86400
    printf "CV (Değişkenlik): %.2f\n", stddev/mean
}'
```

**Kırmızı Bayrak:** Çok düşük CV (< 0.3) → aralıklar yapay olarak düzenli.
**Normal değer:** CV genellikle 0.5–2.0 arasıdır.

---

## 7. Katman 5: Reflog ve Sunucu Tarafı Forensik

### 7.1 Git Reflog Analizi

Reflog, **yerel** tüm HEAD hareketlerini kaydeder ve manipüle edilmesi zordur:

```bash
# Reflog'u incele (sadece yerel makinede)
git reflog --format="%gd %gs %ci"

# Tüm commit'lerin reflog'da tek seferde göründüğünü kontrol et
git reflog show --all --format="%ci %gs" | head -50
```

**Kritik:** Eğer reflog'da 14 commit'in hepsi aynı dakikada oluşturulmuşsa → kesinlikle toplu üretim.

> ⚠️ **Not:** Reflog varsayılan olarak 90 gün tutulur ve sadece yerel repoda bulunur. Remote'a pushlanmaz.

### 7.2 Git Object Zaman Damgaları

Git objeleri dosya sistemi seviyesinde incelenebilir:

```bash
# .git/objects dizinindeki dosyaların gerçek oluşturulma tarihlerini kontrol et
find .git/objects -type f -name "*.pack" -exec stat -c "%n %y" {} \;

# Loose object'lerin tarihleri
find .git/objects -type f ! -name "*.idx" ! -name "*.pack" | \
    head -20 | while read f; do
        stat -c "%y $f" "$f"
    done
```

**Bu, en güvenilir kanıttır:** Dosya sistemi zaman damgaları Git tarafından değil, OS tarafından yönetilir.

### 7.3 Pack Dosyası Analizi

```bash
# Pack dosyasının oluşturulma tarihi
ls -la .git/objects/pack/

# Pack içindeki objeleri listele
git verify-pack -v .git/objects/pack/*.idx | head -20
```

---

## 8. Katman 6: CI/CD ve Harici Doğrulama

### 8.1 GitHub API ile Doğrulama

```bash
# GitHub push event'lerini kontrol et
curl -s "https://api.github.com/repos/OWNER/REPO/events" | \
    jq '.[] | select(.type=="PushEvent") | {date: .created_at, commits: .payload.size}'

# Commit'in GitHub'da ne zaman göründüğünü kontrol et
curl -s "https://api.github.com/repos/OWNER/REPO/commits/COMMIT_SHA" | \
    jq '{author_date: .commit.author.date, committer_date: .commit.committer.date}'
```

### 8.2 CI/CD Log Korelasyonu

Eğer projede CI/CD varsa:
- Her commit bir pipeline tetikler
- Pipeline loglarının zaman damgası commit tarihiyle karşılaştırılır
- CI'da commit tarihi ile pipeline başlangıç tarihi arasında büyük fark → şüpheli

### 8.3 Issue/PR Korelasyonu

```bash
# Commit mesajlarında referans edilen issue'ları kontrol et
git log --format="%s" | grep -oP '#\d+' | sort -u

# Bu issue'ların açılma tarihleri commit tarihleriyle tutarlı mı?
```

**Kırmızı Bayrak:** Commit "fixes #42" diyor ama #42 commit tarihinden 3 ay sonra açılmış → sahte.

---

## 9. Tespit Algoritması Akış Şeması

```mermaid
flowchart TD
    START["🔍 Analiz Başlat"] --> T1{"Author Date =<br/>Committer Date?"}
    
    T1 -->|"Hayır, büyük fark"| S1["🔴 +30 puan"]
    T1 -->|"Evet veya küçük fark"| T2
    
    T2{"GPG İmzası<br/>var mı?"} -->|"Yok"| S2["🟡 +15 puan"]
    T2 -->|"Var ve geçerli"| S3["🟢 -20 puan"]
    
    S1 --> T3
    S2 --> T3
    S3 --> T3
    
    T3{"Commit aralıkları<br/>çok düzenli mi?<br/>(CV < 0.3)"} -->|"Evet"| S4["🔴 +25 puan"]
    T3 -->|"Hayır"| T4
    
    S4 --> T4
    
    T4{"Tüm commit'ler<br/>mesai saatlerinde mi?"} -->|"Evet"| S5["🟡 +10 puan"]
    T4 -->|"Hayır"| T5
    
    S5 --> T5
    
    T5{"Commit mesajları<br/>template bazlı mı?"} -->|"Evet"| S6["🟡 +15 puan"]
    T5 -->|"Hayır"| T6
    
    S6 --> T6
    
    T6{"Reflog tek seferde<br/>oluşturulmuş mu?"} -->|"Evet"| S7["🔴 +40 puan"]
    T6 -->|"Hayır veya yok"| CALC
    
    S7 --> CALC
    
    CALC["📊 Toplam Skor Hesapla"] --> R1{"Skor >= 60?"}
    R1 -->|"Evet"| FAKE["🔴 SAHTE"]
    R1 -->|"Hayır"| R2{"Skor >= 30?"}
    R2 -->|"Evet"| SUSPECT["🟡 ŞÜPHELİ"]
    R2 -->|"Hayır"| LEGIT["🟢 MEŞRU"]
```

### Skor Tablosu

| Kontrol | Puan | Ağırlık |
|---|---|---|
| AD ≠ CD (>1 gün fark) | +30 | Kritik |
| Reflog toplu oluşturma | +40 | Kritik |
| Düzenli commit aralığı (CV < 0.3) | +25 | Yüksek |
| GPG imzası yok | +15 | Orta |
| Template commit mesajları | +15 | Orta |
| Sadece mesai saati commit'leri | +10 | Düşük |
| Kod olgunluğu tutarsızlığı | +10 | Düşük |
| GPG imzası geçerli | -20 | Güven |
| CI/CD log korelasyonu tutarlı | -15 | Güven |

**Sonuç:**
- **0–29:** 🟢 Meşru görünüyor
- **30–59:** 🟡 Şüpheli — derinlemesine inceleme gerekli
- **60+:** 🔴 Büyük olasılıkla sahte

---

## 10. Pratik Komutlar ve Araçlar

### Tek Komutla Hızlı Tarama

```bash
#!/bin/bash
# quick_audit.sh - Hızlı commit geçmişi denetimi

echo "=== GIT COMMIT GEÇMİŞİ DENETİMİ ==="
echo ""

echo "📊 Toplam commit sayısı:"
git rev-list --count HEAD

echo ""
echo "📅 Tarih aralığı:"
echo "  İlk: $(git log --reverse --format='%ai' | head -1)"
echo "  Son: $(git log --format='%ai' | head -1)"

echo ""
echo "🕐 Author vs Committer Date farkları (>1 saat):"
git log --format="%H %at %ct" | while read hash ad cd; do
    diff=$((cd - ad))
    if [ ${diff#-} -gt 3600 ]; then
        echo "  ⚠️  $hash: fark = $((diff/3600)) saat"
    fi
done

echo ""
echo "🔑 GPG imza durumu:"
git log --format="%G?" | sort | uniq -c | sort -rn

echo ""
echo "📈 Commit aralığı istatistikleri:"
git log --format="%at" --reverse | awk '
NR > 1 { diff = $1 - prev; sum += diff; sumsq += diff*diff; n++ }
{ prev = $1 }
END {
    if(n > 0) {
        mean = sum/n
        stddev = sqrt(sumsq/n - mean*mean)
        cv = (mean > 0) ? stddev/mean : 0
        printf "  Ortalama aralık: %.1f gün\n", mean/86400
        printf "  Std sapma: %.1f gün\n", stddev/86400
        printf "  CV: %.2f %s\n", cv, (cv < 0.3 ? "⚠️  ÇOK DÜZENLİ" : "✅ Normal")
    }
}'

echo ""
echo "📝 En sık commit mesaj kalıpları:"
git log --format="%s" | sed 's/[0-9]/#/g' | sort | uniq -c | sort -rn | head -5
```

### Daha Kapsamlı Araçlar

| Araç | Amaç | Kullanım |
|---|---|---|
| `git-forensics` | Kapsamlı geçmiş analizi | `pip install git-forensics` |
| `git-fame` | Yazar katkı analizi | `pip install git-fame` |
| `gitrob` | Hassas veri taraması | Go binary |
| `truffleHog` | Secret/credential tarama | `pip install trufflehog` |

---

## 11. Sonuç ve Öneriler

### Önleme Stratejileri

1. **Zorunlu GPG İmzası:** Tüm commit'lerin imzalı olmasını zorunlu kılın
   ```bash
   # Repo seviyesinde
   git config commit.gpgSign true
   ```

2. **Branch Protection:** GitHub/GitLab'da "Require signed commits" kuralı aktif edin

3. **CI/CD Entegrasyonu:** Her push event'ini loglayın ve commit tarihleriyle karşılaştırın

4. **Düzenli Denetim:** Periyodik olarak commit geçmişi denetimi yapın

### Bu Repoda Test Edin

Bu repo bizzat sahte commit'ler içermektedir. Yukarıdaki komutları çalıştırarak tespit algoritmalarını test edebilirsiniz:

```bash
# Bu reponun denetimini çalıştırın
chmod +x quick_audit.sh
./quick_audit.sh
```

---

*Bu belge, [Tersine Mühendislik Eğitimi](https://github.com/keyvanarasteh/FakeCommit) kapsamında hazırlanmıştır.*
