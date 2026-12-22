# Terminal Arayüzlü Alıcı Satıcı (AI Pazarlık Simülasyonu)

Tek klasörde, **4 sade Python dosyası** hâlinde, **arayüzsüz**, **dış paketsiz** ve **blok açıklamalı** terminal simülasyonu.  
İki kural tabanlı yapay zekâ ajanı (**Alıcı** ve **Satıcı**) ikinci el elektronik ürünler üzerinde en fazla 10 tur pazarlık yapar. Hazır LLM API, internet bağlantısı veya `pip install` gerektirmez; yalnızca Python standart kütüphanesi (`random`, `argparse`, `sys`) kullanılır.

---

## 4 Dosya ve 4 Kişilik GitHub Anlatım Planı

Her konuşmacı doğrudan kendi dosyasına tıklayarak Türkçe `# --- Blok ... ---` açıklamaları üzerinden anlatımını yapabilir:

| Konuşmacı | Dosya | Görevi / Anlatılacak Başlıklar |
| :--- | :--- | :--- |
| **1. Kişi** | [`veri.py`](veri.py) | 4 ürün kataloğu, zorluk çarpanları (`1.35x / 1.0x / 0.68x`), 5 alıcı stratejisi, 4 satıcı kişiliği, 7 oyun sonu açıklaması ve yardımcılar (`yuvarla`, `tl`, `sinirla`) |
| **2. Kişi** | [`ajanlar.py`](ajanlar.py) | `alici_karar_ver` (**Kısasa Kısas** 4 modu, kusura göre hedef düşüşü, bütçe sınırı) ve `satici_karar_ver` (kişilik/zorluk/güven indirimi, `taban` fiyat koruması) |
| **3. Kişi** | [`oyun.py`](oyun.py) | `yeni_oyun` (`seed` ile sabitlenen gizli kusur), `urun_incele`, `puan_guncelle` (normal tur güveni artırmaz), `tur_oynat` (**`min(alıcı, satıcı)`** kuralı), `son_karar_ver`, `sonuc_belirle` (7 son öncelik sırası) ve `ozet_olustur` |
| **4. Kişi** | [`main.py`](main.py) | Müdahale menüleri, `oyunu_calistir`, canlı `python3 main.py --oto` demosu ve dahili doğrulama testleri (`python3 main.py --test` → `7/7 OK`) |

---

## Sunumda Sorulabilecek 4 Temel Soru

1. **Bu projede bir ajan nedir, hangi bilgiye göre karar verir?**  
   Ortamın güncel durumunu (`durum` sözlüğü) okuyup kendi hedef ve sınırlarına göre karar sözlüğü (`ajan`, `aksiyon`, `fiyat`, `strateji`/`kisilik`, `mesaj`, `gerekce`) üreten fonksiyondur. Fiyat, bütçe/taban, sabır, güven, tur sayısı, tespit edilen kusur ve oyuncu müdahalesine göre karar verir.
2. **Alıcı ve satıcının hedefleri neden farklıdır?**  
   Alıcı bütçeyi aşmadan en düşük fiyata almak, satıcı taban fiyatın (`taban`) altına inmeden en yüksek fiyata satmak ister. Bu zıt hedefler gerçek pazarlık gerilimini oluşturur.
3. **Neden bazı senaryolarda anlaşma olurken bazılarında olmaz?**  
   Satıcı tabanı ile alıcı bütçesi arasında ortak alan bulunup sabır/güven tükenmeden fiyatlar kesişirse anlaşma olur. Sürekli diretme, aşırı düşük teklif veya 10 tur sınırının dolması anlaşmasızlık ya da *Pazarlık Krizi* doğurur.
4. **Taviz miktarı değişince hangi sonuçlar değişiyor?**  
   Zorluk seviyesindeki `taviz` çarpanı (`kolay: 1.35`, `orta: 1.0`, `zor: 0.68`) satıcının indirim oranını doğrudan değiştirir. Taviz azaldıkça indirim küçülür, pazarlık uzar, kapanış fiyatı yükselir ve sabır daha hızlı düşer.

---

## Çalıştırma ve Test Komutları

Python **3.10+** yeterlidir.

```bash
# 1. Depoyu indir
git clone https://github.com/AlfaAvc/terminal-arayuzlu-alici-satici.git
cd terminal-arayuzlu-alici-satici

# 2. Etkileşimli terminal modunu başlat (menülü)
python3 main.py

# 3. Hızlı otomatik demo (Satıcı rolü + Kısasa Kısas)
python3 main.py --oto --rol satici --strateji kisasa_kisas --kisilik profesyonel --inceleme detayli --seed 42

# 4. Dahili 7 doğrulama testini çalıştır (ek test dosyası yok)
python3 main.py --test
```
*(Windows'ta `python3` yerine `python` yazabilirsin.)*

### Örnek Terminal Çıktısı (`--oto`)

```text
========================================================
AI PAZARLIK — SADE TERMİNAL SİMÜLASYONU
========================================================
Rol      : Satıcı
Ürün     : ProPhone 14 Pro 256GB (Akıllı Telefon)
Açılış   : 26.000 TL | Bütçe: 26.500 TL | Taban: 19.500 TL
Zorluk   : Orta | Alıcı: Kısasa Kısas (Tit-for-Tat) | Satıcı: Profesyonel
İnceleme : Detaylı inceleme: 'Pil sağlığı düşük (%76)' kusuru tespit edildi (%12 indirim önerilir).

--- TUR 1 ---
  [Alıcı ] (teklif | yapici_acilis) 20.300 TL -> Yapıcı bir başlangıç yapıyorum; tavrınıza göre karşılık vereceğim: 20.300 TL.
  [Satıcı] (karsi_teklif) 24.750 TL -> 20.300 TL düşük kalıyor; sizin için 24.750 TL yapabilirim.
  [Durum ] Sabır: 97/100 | Güven: 54/100

--- TUR 2 ---
  [Alıcı ] (ikna | isbirlikci) 21.700 TL -> Yaptığınız indirime karşılık ben de anlamlı bir adım atıyorum: 21.700 TL.
  [Satıcı] (kabul) 21.700 TL -> Teklifiniz (21.700 TL) bana uyar, el sıkışalım.
  [Durum ] Sabır: 91/100 | Güven: 68/100

[Otomatik Karar] 21.700 TL fiyatı onaylandı.

OYUN SONU: Akıllı Alışveriş (smart_shopping)
Final Fiyat: 21.700 TL | Taban Üstü Kâr: 2.200 TL | Tur: 2/10 | Puan: 97/100 | Unvan: Smart Buyer
```
