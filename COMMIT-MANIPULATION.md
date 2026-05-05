# Git Commit Geçmişi Manipülasyon Senaryosu

Bu belge, son 6 aya yayılan yapay bir commit geçmişinin nasıl oluşturulabileceğini ve bunun arkasındaki mantığı açıklar.

> [!WARNING]
> Bu teknikler genellikle eğitim veya kişisel repo düzenleme amaçlıdır. Mevcut bir ekip projesinde geçmişi değiştirmek (force push) iş arkadaşlarınızın çalışmalarını bozabilir.

## 1. Mantık: Git Tarihleri Nasıl Çalışır?

Git'te her commit iki farklı tarihe sahiptir:
- **Author Date:** Kodun asıl yazıldığı tarih.
- **Committer Date:** Commit'in repoya işlendiği tarih.

`git commit --date="DATE"` komutu ile her iki tarihi de geçmişe dönük olarak ayarlayabiliriz.

## 2. Senaryo: 6 Aylık Gelişim Süreci

**Hedef:** Bugünden başlayarak geriye dönük 6 ay boyunca, her hafta 2-3 commit olacak şekilde bir geçmiş oluşturmak.

### Örnek Bash Script

Aşağıdaki script, rastgele aralıklarla geçmişe dönük commit'ler oluşturur:

```bash
#!/bin/bash

# Başlangıç tarihi (6 ay öncesi)
start_date=$(date -d "6 months ago" +%s)
end_date=$(date +%s)

# Her gün için döngü (isteğe bağlı olarak bazı günleri atlayabiliriz)
current_date=$start_date

while [ $current_date -lt $end_date ]; do
    # %30 ihtimalle o gün commit at
    if [ $(( RANDOM % 10 )) -lt 3 ]; then
        # Rastgele saat belirle
        hour=$(( RANDOM % 12 + 9 )) # 09:00 - 21:00 arası
        minute=$(( RANDOM % 60 ))
        
        formatted_date=$(date -d "@$current_date $hour:$minute:00" --iso-8601=seconds)
        
        # Dosyada küçük bir değişiklik yap
        echo "Update: $formatted_date" >> contribution_log.txt
        
        # Git commit
        git add contribution_log.txt
        GIT_AUTHOR_DATE="$formatted_date" GIT_COMMITTER_DATE="$formatted_date" git commit -m "feat: updates for $formatted_date"
        
        echo "Commit created for: $formatted_date"
    fi
    
    # Bir sonraki güne geç (86400 saniye)
    current_date=$(( current_date + 86400 ))
done
```

## 3. Adım Adım Uygulama

1. **Repo Hazırlığı:**
   ```bash
   git init
   touch contribution_log.txt
   ```

2. **Scripti Çalıştırma:**
   Yukarıdaki scripti bir dosyaya kaydedip (`gen_commits.sh`) yetki vererek çalıştırın:
   ```bash
   chmod +x gen_commits.sh
   ./gen_commits.sh
   ```

3. **Sonucu Kontrol Etme:**
   ```bash
   git log --graph --oneline --decorate
   ```

4. **Uzak Sunucuya Gönderme:**
   Eğer boş bir GitHub reposuna pushlayacaksanız:
   ```bash
   git remote add origin <url>
   git push -u origin main
   ```

## 4. Dikkat Edilmesi Gerekenler

- **Ritim:** GitHub "contribution graph" üzerinde gerçekçi durması için commit saatlerini ve sıklığını rastgele (`RANDOM`) seçmek önemlidir.
- **Mesajlar:** Hep aynı mesajı kullanmak yerine bir dizi mesaj arasından seçim yaptıran bir yapı daha profesyonel durur.
- **İçerik:** Sadece bir log dosyası yerine, projenin farklı dosyalarında anlamlı (veya anlamlı görünen) değişiklikler yapmak inandırıcılığı artırır.
