# Terminal Arayüzlü Alıcı Satıcı (AI Pazarlık Arenası)

**Terminal Arayüzlü Alıcı Satıcı**, iki bağımsız kural tabanlı yapay zekâ ajanının (**BuyerAgent** ve **SellerAgent**) ikinci el elektronik ürünler üzerinde pazarlık yaptığı, **sadeleştirilmiş arka plan koduna** sahip ve **hiçbir harici paket gerektirmeyen** renkli bir terminal simülasyonudur (TUI).

> **Sıfır Harici Paket / Sıfır LLM API:** Yalnızca Python standart kütüphanesi ile çevrimdışı çalışır. Kurulum (`pip install`) gerekmez.

---

## Özellikler

- **Çerçeveli Renkli Terminal Arayüzü (`terminal_ui.py`):** 76 karakter hizalı Unicode kutular, ANSI renkleri (*Alıcı mavi, Satıcı mor, Oyuncu sarı, Anlaşma yeşil*), **Sabır / Güven / Bütçe** doluluk çubukları ve her tur güncellenen **ASCII fiyat grafiği** (`S` Satıcı, `A` Alıcı, `*` Anlaşma).
- **Alıcı / Satıcı Rol Seçimi:** Oyuna başlarken **Alıcı** veya **Satıcı** rolünü seçebilir, rolüne göre 6 stratejik müdahale kullanabilirsin.
- **Kısasa Kısas (`Tit-for-Tat`) Stratejisi:** Alıcı ajan; *Agresif, Dengeli, Sabırlı, İkna Edici* ve *Kısasa Kısas* stratejileriyle karar verir. Kısasa Kısas modunda satıcının bir önceki turdaki tavrını (indirim / red) doğrudan aynalar.
- **4 Satıcı Kişiliği:** *İnatçı, Yardımsever, Kurnaz, Profesyonel*.
- **4 Ürün & Sabit Gizli Kusur Sistemi:** Oyun başında `seed` ile sabitlenen gizli kusur veya kusursuz ürün; *Detaylı*, *Hızlı* veya *İncelemesiz* başlangıç.
- **Konuşma Sonu Nihai Karar:** Anlaşma aşamasında veya 10. tur sonunda **Ürünü Al / Ürünü Alma** (Alıcı rolü) ya da **Ürünü Sat / Satıştan Vazgeç** (Satıcı rolü) onayı.
- **7 Oyun Sonu & Detaylı Analiz:** Öncelik sıralı 7 son, `0–100` performans puanı, 6 unvan, 12 başarım rozeti ve koçluk önerisi.

---

## Çalıştırma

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

## Dosya Yapısı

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
| `tests/` | Arka plan, ajan, puanlama, oyun sonu ve motor testleri (`unittest`) |

---

## Testleri Çalıştırma

```bash
python3 -m unittest discover -s tests -v
```
