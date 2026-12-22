"""BÖLÜM 1 (1. KİŞİ): VERİLER, KURALLAR VE YARDIMCI FONKSİYONLAR.

Bu dosya hiçbir başka proje dosyasını içe aktarmaz (yaprak modül).
Ürün kataloğu, zorluk seviyeleri, strateji/kişilik tanımları,
7 oyun sonu açıklaması ve basit yardımcı fonksiyonlar buradadır.
"""


# --- Blok 1.1: Ürün Kataloğu ---
# Her üründe açılış fiyatı, satıcının gizli taban fiyatı, alıcının maksimum
# bütçesi, hedef fiyatı ve oyun başında rastgele seçilebilecek kusurlar tutulur.
URUNLER = {
    "telefon": {
        "ad": "ProPhone 14 Pro 256GB",
        "kategori": "Akıllı Telefon",
        "baslangic": 26000,
        "taban": 19500,
        "butce": 26500,
        "hedef": 21500,
        "kusurlar": [
            {"ad": "Pil sağlığı düşük (%76)", "seviye": "dusuk", "indirim": 0.12},
            {"ad": "Ekranda mikro çizikler", "seviye": "orta", "indirim": 0.14},
            {"ad": "Kamera OIS odaklama arızası", "seviye": "orta", "indirim": 0.17},
            {"ad": "Şarj soketinde gevşeklik", "seviye": "yuksek", "indirim": 0.22},
        ],
    },
    "laptop": {
        "ad": "UltraBook X15 RTX 4060",
        "kategori": "Dizüstü Bilgisayar",
        "baslangic": 38000,
        "taban": 29000,
        "butce": 38500,
        "hedef": 32000,
        "kusurlar": [
            {"ad": "Batarya kapasite kaybı", "seviye": "dusuk", "indirim": 0.11},
            {"ad": "Menteşe gevşekliği ve ışık sızması", "seviye": "orta", "indirim": 0.15},
            {"ad": "USB-C portu ve tuş tepki sorunu", "seviye": "orta", "indirim": 0.19},
            {"ad": "Yüksek yükte fan / termal kısma", "seviye": "yuksek", "indirim": 0.21},
        ],
    },
    "kulaklik": {
        "ad": "AirSound Studio ANC Pro",
        "kategori": "Kablosuz Kulaklık",
        "baslangic": 7500,
        "taban": 5200,
        "butce": 7600,
        "hedef": 6000,
        "kusurlar": [
            {"ad": "Kulak pedlerinde soyulma", "seviye": "dusuk", "indirim": 0.12},
            {"ad": "Mikrofon cızırtısı ve kopma", "seviye": "orta", "indirim": 0.16},
            {"ad": "Sağ sürücüde ses dengesizliği", "seviye": "orta", "indirim": 0.20},
            {"ad": "ANC modunda sürekli uğultu", "seviye": "yuksek", "indirim": 0.24},
        ],
    },
    "konsol": {
        "ad": "PlayStation 5 Slim 1TB",
        "kategori": "Oyun Konsolu",
        "baslangic": 22000,
        "taban": 16500,
        "butce": 22500,
        "hedef": 18500,
        "kusurlar": [
            {"ad": "Kasa çizikleri ve analog aşınması", "seviye": "dusuk", "indirim": 0.12},
            {"ad": "DualSense analog stick drift", "seviye": "orta", "indirim": 0.16},
            {"ad": "Disk sürücüsü okuma gecikmesi", "seviye": "orta", "indirim": 0.20},
            {"ad": "HDMI portunda temassızlık", "seviye": "yuksek", "indirim": 0.22},
        ],
    },
}


# --- Blok 1.2: Zorluk Seviyeleri ---
# 'taviz' satıcının indirim isteğini, 'sabir_kaybi' alıcının sabır düşüş hızını etkiler.
ZORLUKLAR = {
    "kolay": {"ad": "Kolay", "taviz": 1.35, "sabir_kaybi": 0.7},
    "orta": {"ad": "Orta", "taviz": 1.0, "sabir_kaybi": 1.0},
    "zor": {"ad": "Zor", "taviz": 0.68, "sabir_kaybi": 1.4},
}


# --- Blok 1.3: Alıcı Stratejileri ve Satıcı Kişilikleri ---
# Alıcı 5 farklı stratejiyle, satıcı ise farklı indirim oranlarına sahip 4 kişilikle oynar.
ALICI_STRATEJILERI = {
    "dengeli": "Dengeli",
    "agresif": "Agresif",
    "sabirli": "Sabırlı",
    "ikna": "İkna Edici",
    "kisasa_kisas": "Kısasa Kısas (Tit-for-Tat)",
}

SATICI_KISILIKLERI = {
    "inatci": {"ad": "İnatçı", "oran": 0.14},
    "yardimsever": {"ad": "Yardımsever", "oran": 0.30},
    "kurnaz": {"ad": "Kurnaz", "oran": 0.18},
    "profesyonel": {"ad": "Profesyonel", "oran": 0.22},
}


# --- Blok 1.4: Yedi Oyun Sonu Tanımları ---
# Oyun sonunda çakışma olmadan yalnızca bu 7 sonuçtan biri seçilir.
OYUN_SONLARI = {
    "perfect_bargain": (
        "Mükemmel Pazarlık",
        "Kusursuz ürün hedef fiyatta veya daha altında alındı.",
    ),
    "win_win": (
        "Kazan-Kazan",
        "İki taraf için de sınırlar içinde makul fiyatta uzlaşıldı.",
    ),
    "impatient_purchase": (
        "Sabırsız Satın Alma",
        "Hiç karşı teklif vermeden doğrudan mevcut fiyat kabul edildi.",
    ),
    "hidden_defect": (
        "Gizli Kusur Tuzağı",
        "Tespit edilmemiş gerçek bir kusurla ürün satın alındı.",
    ),
    "negotiation_crisis": (
        "Pazarlık Krizi",
        "Alıcının sabrı sıfıra düştü ve görüşme bozuldu.",
    ),
    "no_agreement": (
        "Anlaşma Sağlanamadı",
        "Tur sınırı doldu veya taraflardan biri masadan çekildi.",
    ),
    "smart_shopping": (
        "Akıllı Alışveriş",
        "Kusur tespit edilip indirimli alındı ya da riskli üründen bilinçli vazgeçildi.",
    ),
}


# --- Blok 1.5: Yardımcı Fonksiyonlar ---
# Fiyat yuvarlama, TL biçimlendirme ve puanları 0-100 arasında tutma yardımcıları.
def yuvarla(fiyat):
    """Fiyatı en yakın 50 TL'ye yuvarlar."""
    return int(round(fiyat / 50.0) * 50)


def tl(fiyat):
    """Sayıyı '21.500 TL' gibi okunaklı metne çevirir."""
    if fiyat is None:
        return "-"
    return f"{int(round(fiyat)):,}".replace(",", ".") + " TL"


def sinirla(deger):
    """Sabır, güven ve performans puanını 0-100 aralığında tutar."""
    return max(0, min(100, int(round(deger))))
