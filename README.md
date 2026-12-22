# Terminal Arayüzlü Alıcı Satıcı (AI Pazarlık Arenası)

**Terminal Arayüzlü Alıcı Satıcı**, iki bağımsız kural tabanlı yapay zekâ ajanının (**`BuyerAgent`** ve **`SellerAgent`**) ikinci el elektronik ürünler üzerinde pazarlık yaptığı, **%58 sadeleştirilmiş arka plan koduna** (`4.895 → 2.071` satır) sahip ve **hiçbir harici paket gerektirmeyen** renkli bir terminal simülasyonudur (TUI).

> **Python 3.10+ · Sıfır Harici Paket / Sıfır LLM API · `52/52 OK` Birim Test**  
> Yalnızca Python standart kütüphanesi ile çevrimdışı çalışır. `pip install`, internet bağlantısı veya API anahtarı gerekmez.

---

## 1. Projenin Amacı ve Temel Özellikler

Bu proje, ikinci el ürün pazarlığını sabit diyalog listeleriyle değil; **bütçe, taban fiyat, sabır, güven, gizli kusur ve taviz** kurallarına göre her turda kendi kararını üreten iki bağımsız ajanla modeller.

| Boyut | Alıcı Ajan (`BuyerAgent`) | Satıcı Ajan (`SellerAgent`) |
| :--- | :--- | :--- |
| **Temel Hedef** | Ürünü bütçeyi aşmadan en düşük fiyata almak | Ürünü taban fiyatın altına inmeden en yüksek fiyata satmak |
| **Kırmızı Çizgi** | Maksimum bütçe sınırı | Gizli taban fiyat (`seller_min_price`) |
| **Strateji / Kişilik** | *Agresif, Dengeli, Sabırlı, İkna Edici, **Kısasa Kısas (Tit-for-Tat)*** (+ *Çekilme*) | *İnatçı, Yardımsever, Kurnaz, Profesyonel* |
| **Konuşma Sonu Kararı** | **Ürünü Al / Ürünü Alma** | **Ürünü Sat / Satıştan Vazgeç** |

- **Çerçeveli Renkli Terminal Arayüzü (`terminal_ui.py`):** 76 karakter hizalı Unicode kutular, ANSI renkleri (*Alıcı mavi, Satıcı mor, Oyuncu sarı, Anlaşma yeşil*), **Sabır / Güven / Bütçe** doluluk çubukları ve her tur güncellenen **ASCII fiyat grafiği** (`S` Satıcı, `A` Alıcı, `*` Anlaşma).
- **Alıcı / Satıcı Rol Seçimi:** Oyuna başlarken **Alıcı** veya **Satıcı** rolünü seçebilir, rolüne göre 6 stratejik müdahale kullanabilirsin.
- **4 Ürün Kategorisi & Sabit Gizli Kusur:** Akıllı telefon, dizüstü bilgisayar, kablosuz kulaklık ve oyun konsolu. Kusur oyun başında `seed` ile sabitlenir; *Detaylı*, *Hızlı* veya *İncelemesiz* başlanabilir.
- **Kritik Fiyat Kuralı:** Teklifler kesişirse ortalama alınmaz; anlaşma fiyatı **`min(alıcı_teklifi, satıcı_fiyatı)`** ile sınırlanır. Alıcı asla satıcının güncel istediği fiyattan fazla ödemez.
- **7 Oyun Sonu & Detaylı Analiz:** Öncelik sıralı 7 son (*satın alma varsa:* `Hidden Defect → Impatient Purchase → Perfect Bargain → Smart Shopping → Win-Win`; *satın alma yoksa:* `Negotiation Crisis → Smart Shopping → No Agreement`), `0–100` performans puanı, 6 unvan, 12 başarım rozeti ve koçluk önerisi.

---

## 2. Canlı Terminal Ekran Görüntüleri

Aşağıdaki görsellerin tamamı doğrudan `python3 terminal_ui.py` çalıştırmalarından alınmıştır.

<table>
  <tr>
    <td align="center" width="50%">
      <img src="docs/images/term_1_menu.png" alt="Terminal Kurulum Menüsü" width="380"><br>
      <sub><strong>Kurulum Menüsü:</strong> Rol, ürün, zorluk ve strateji seçimi</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/images/term_2_alici.png" alt="Alıcı Rolü Canlı Ekran" width="340"><br>
      <sub><strong>Alıcı Rolü:</strong> Canlı grafik, Sabır/Güven/Bütçe ve 7 müdahale</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="docs/images/term_3_satici_karar.png" alt="Satıcı Rolü Son Karar" width="340"><br>
      <sub><strong>Satıcı Rolü &amp; Son Karar:</strong> <em>[e] Ürünü Sat / [h] Vazgeç</em> onayı</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/images/term_4_sonuc.png" alt="Oyun Sonu Analiz Raporu" width="360"><br>
      <sub><strong>Oyun Sonu Raporu:</strong> Akıllı Alışveriş, 20.750 TL, 100/100 puan</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/term_5_kriz.png" alt="Pazarlık Krizi Senaryosu" width="380"><br>
  <sub><strong>Kriz Senaryosu:</strong> Satıcı sürekli diretince <em>Kısasa Kısas</em> alıcının sabrı 7. turda <code>0/100</code> olur → <strong>Pazarlık Krizi</strong></sub>
</p>

---

## 3. Sistem Mimarisi ve Alt Ajan Döngüsü

<p align="center">
  <img src="docs/images/light_mimari.png" alt="Sistem ve Alt Ajan Mimarisi" width="820">
</p>

- **Güvenli Motor Kuralı:** Ajanlar (`BuyerAgent`, `SellerAgent`) oyun değişkenlerini doğrudan değiştirmez; yalnızca yapılandırılmış karar önerir. Tüm kararlar **`NegotiationSystem`** ve **`GameEngine`** tarafından bütçe/taban sınırlarına göre doğrulanıp uygulanır.
- **Tek Yönlü Modüler Yapı:** `models.py` hiçbir üst modülü içe aktarmayan yaprak katmandır; modüller arasında döngüsel bağımlılık yoktur.

---

## 4. Deneysel Bulgular (Taviz Miktarı ve Anlaşma Dinamiği)

<p align="center">
  <img src="docs/images/light_taviz_grafigi.png" alt="Taviz Miktarı ve Anlaşma Grafiği" width="820">
</p>

Tüm ölçümler `ProPhone 14 Pro 256GB` üzerinde (`Açılış: 26.000 TL`, `Hedef: 21.500 TL`, `Taban: 19.500 TL`) gerçek `GameEngine` çalıştırmalarından elde edilmiştir:

| Deney | Ayar / Senaryo | Sonuç | Öne Çıkan Bulgu |
| :--- | :--- | :--- | :--- |
| **`n = 100` seed** *(Agresif Alıcı, incelemesiz)* | Kolay (`1.35x`) · Orta (`1.00x`) · Zor (`0.68x`) | **%100 → %52 → %22** anlaşma | Taviz çarpanı küçüldükçe anlaşma oranı keskin düşer |
| **`seed = 2`** *(İnatçı + Dengeli, Detaylı)* | Kolay (`1.35x`) · Orta (`1.00x`) · Zor (`0.68x`) | `4 tur / 21.450 TL` (`Perfect Bargain`)<br>`5 tur / 21.800 TL` (`Win-Win`)<br>`7 tur / 22.300 TL` (`Win-Win`) | Zorluk arttıkça tur sayısı uzar, fiyat yükselir, sabır azalır |
| **`seed = 42`** *(Anlaşma vs Kriz)* | Taviz + Kısasa Kısas<br>Sürekli Diretme + Kısasa Kısas<br>Agresif + İnatçı (Zor) | `2. tur / 21.600 TL` (`Smart Shopping`)<br>`7. tur / Sabır 0` (`Pazarlık Krizi`)<br>`6. tur / Güven 0` (`Bilinçli Çekilme`) | Yapıcı taviz uzlaşma getirir; diretme ve sert baskı masayı dağıtır |

---

## 5. Kodda İnceleme Noktaları (`# İPUCU` Satırları)

Sunum sırasında doğrudan ilgili satırlara tıklayarak temel kuralları gösterebilirsin:

- [`buyer_agent.py#L68`](buyer_agent.py#L68) — **Kısasa Kısas (`Tit-for-Tat`)** modu (`cooperative` / `firm`)
- [`buyer_agent.py#L131`](buyer_agent.py#L131) — Alıcı ajan **5 adımlı karar sırası**
- [`seller_agent.py#L176`](seller_agent.py#L176) ve [`seller_agent.py#L195`](seller_agent.py#L195) — Satıcı kişilikleri ve zorluk taviz çarpanları (`1.35x / 1.00x / 0.68x`)
- [`negotiation.py#L139`](negotiation.py#L139) ve [`negotiation.py#L177`](negotiation.py#L177) — **`min(alıcı, satıcı)`** fiyat kuralı (ortalama alınmaması)
- [`scoring.py#L53`](scoring.py#L53) — Tekrar korumalı (`event_key`) `0–100` puanlama
- [`endings.py#L70`](endings.py#L70) — **7 oyun sonu** katı öncelik sırası
- [`game_engine.py#L324`](game_engine.py#L324) ve [`game_engine.py#L443`](game_engine.py#L443) — Merkezi motor doğrulaması ve konuşma sonu **Al/Sat** onay kapısı
- [`terminal_ui.py#L142`](terminal_ui.py#L142) — Sıfır bağımlılıklı **ASCII fiyat grafiği**

---

## 6. Çalıştırma

Python **3.10+** yeterlidir.

```bash
# 1. Depoyu indir
git clone https://github.com/AlfaAvc/terminal-arayuzlu-alici-satici.git
cd terminal-arayuzlu-alici-satici

# 2. Etkileşimli terminal arayüzünü başlat
python3 terminal_ui.py
```
*(Windows'ta `python3` yerine `python` yazabilirsin.)*

### Hızlı Otomatik Demo Örnekleri

```bash
# Satıcı rolü + Kısasa Kısas Alıcı Ajan
python3 terminal_ui.py --oto --rol seller --strateji tit_for_tat --kisilik professional --inceleme detailed --seed 42

# Alıcı rolü + İnatçı Satıcı
python3 terminal_ui.py --oto --rol buyer --strateji balanced --kisilik stubborn --inceleme detailed --seed 2

# Renkleri veya ekran temizlemeyi kapatmak için
python3 terminal_ui.py --renksiz --temizleme
```

### Desteklenen Parametreler
- `--oto`: Otomatik oynatır.
- `--renksiz`: ANSI renklerini kapatır.
- `--temizleme`: Turlar arasında ekranı temizlemez.
- `--rol`: `buyer`, `seller`
- `--urun`: `smartphone_pro14`, `laptop_ultrabook`, `headphones_anc`, `console_ps5`
- `--zorluk`: `easy`, `medium`, `hard`
- `--inceleme`: `none`, `quick`, `detailed`
- `--strateji`: `aggressive`, `balanced`, `patient`, `persuasive`, `tit_for_tat`
- `--kisilik`: `stubborn`, `helpful`, `cunning`, `professional`
- `--seed`: Tekrarlanabilirlik için tam sayı tohum değeri (varsayılan: `42`)

---

## 7. Dosya Yapısı

| Dosya | Açıklama |
| :--- | :--- |
| `terminal_ui.py` | Çerçeveli renkli terminal arayüzü, fiyat grafiği ve menüler (giriş noktası) |
| `models.py` | Ortak veri sınıfları, enum'lar ve `GameState` |
| `product_data.py` | 4 ürün kataloğu ve gizli kusur üretici |
| `buyer_agent.py` | Alıcı ajan karar motoru (*Kısasa Kısas* dahil) |
| `seller_agent.py` | Satıcı ajan karar motoru (4 kişilik ve satıcı müdahaleleri) |
| `dialogue_templates.py` | Türkçe sohbet mesajları ve gerekçe şablonları |
| `negotiation.py` | Karar doğrulama, bütçe/taban sınırı ve `min(alıcı, satıcı)` yakınsama kuralı |
| `scoring.py` | Olay tabanlı, tekrar korumalı `0–100` sabır ve güven puanlaması |
| `endings.py` | Öncelik sıralı 7 oyun sonu yöneticisi |
| `game_engine.py` | Ana oyun motoru, inceleme, tur akışı ve son karar yönetimi |
| `achievements.py` | 6 unvan ve 12 başarım rozeti değerlendirici |
| `analysis_engine.py` | Performans puanı ve kural tabanlı koçluk analizi |
| `docs/images/` | Gerçek terminal ekran görüntüleri, mimari ve taviz grafikleri |
| `tests/` | Arka plan, ajan, puanlama, oyun sonu ve motor testleri (`unittest`) |

---

## 8. Otomatik Testleri Çalıştırma

<p align="center">
  <img src="docs/images/term_6_testler.png" alt="Otomatik Test Sonuçları" width="720">
</p>

```bash
python3 -m unittest discover -s tests -v
```
