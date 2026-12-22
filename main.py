"""Terminalde çalışan sade, arayüzsüz AI Pazarlık Simülasyonu.

Harici paket, internet bağlantısı veya ücretli LLM API gerektirmez.
Yalnızca Python standart kütüphanesi (random, argparse) kullanılır.
Dosya, 4 kişinin slaytsız sunumda kolayca anlatabilmesi için 4 bölüme ayrılmıştır.
"""

import argparse
import random


# ============================================================================
# BÖLÜM 1 (1. KİŞİ): VERİLER, KURALLAR VE OYUN KURULUMU
# ============================================================================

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
# Fiyat yuvarlama, TL formatlama ve puanları 0-100 arasında tutma yardımcıları.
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


# --- Blok 1.6: Yeni Oyun Durumu Oluşturma ---
# Tüm oyun verisi tek bir düz 'durum' sözlüğünde tutulur.
# Aynı 'seed' değeri verildiğinde aynı gizli kusur ve sonuç tekrar üretilir.
def yeni_oyun(
    urun_id="telefon",
    rol="alici",
    zorluk="orta",
    strateji="dengeli",
    kisilik=None,
    inceleme="yok",
    seed=42,
):
    """Başlangıç oyun durumunu düz bir sözlük olarak oluşturur."""
    rng = random.Random(seed)
    urun = dict(URUNLER[urun_id])

    # Gizli kusur oyun başında %65 olasılıkla belirlenir ve oyun boyunca değişmez.
    gercek_kusur = None
    if rng.random() < 0.65:
        gercek_kusur = dict(rng.choice(urun["kusurlar"]))

    if kisilik is None:
        kisilik = rng.choice(list(SATICI_KISILIKLERI.keys()))

    durum = {
        "urun_id": urun_id,
        "urun": urun,
        "rol": rol,
        "zorluk": zorluk,
        "strateji": strateji,
        "kisilik": kisilik,
        "seed": seed,
        "baslangic_butce": urun["butce"],
        "kalan_butce": urun["butce"],
        "sabir": 100,
        "guven": 50,
        "tur": 0,
        "maks_tur": 10,
        "satici_fiyat": urun["baslangic"],
        "alici_teklif": None,
        "son_satici_aksiyon": None,
        "son_satici_indirim": 0,
        "gercek_kusur": gercek_kusur,
        "bulunan_kusur": None,
        "seffaf_paylasildi": False,
        "inceleme_durumu": "yok",
        "inceleme_raporu": "İnceleme yapılmadı.",
        "teklif_sayisi": 0,
        "cekildi": False,
        "satici_cekildi": False,
        "karar_bekliyor": False,
        "bekleyen_fiyat": None,
        "satin_alindi": False,
        "final_fiyat": None,
        "bitti": False,
        "sonuc": None,
        "fiyat_gecmisi": [(0, None, urun["baslangic"])],
    }

    if inceleme != "yok":
        urun_incele(durum, inceleme)
    return durum


# --- Blok 1.7: Gizli Kusur İnceleme Sistemi ---
# Detaylı inceleme gerçek kusuru kesin gösterir; hızlı inceleme olasılığa bağlıdır.
# Satıcının şeffaf paylaşımı ise yalnızca ilk kez güven puanı kazandırır.
def urun_incele(durum, tip):
    """Ürünü inceler ve tespit edilen kusur bilgisini günceller."""
    kusur = durum["gercek_kusur"]

    if tip == "detayli":
        durum["inceleme_durumu"] = "detayli"
        if kusur is not None:
            durum["bulunan_kusur"] = kusur
            durum["inceleme_raporu"] = (
                f"Detaylı inceleme: '{kusur['ad']}' kusuru tespit edildi "
                f"(%{int(kusur['indirim'] * 100)} indirim önerilir)."
            )
        else:
            durum["inceleme_raporu"] = "Detaylı inceleme: Ürün kusursuz."
    elif tip == "hizli":
        durum["inceleme_durumu"] = "hizli"
        if kusur is not None:
            rng = random.Random(durum["seed"] + 7919)
            sans = {"dusuk": 0.25, "orta": 0.50, "yuksek": 0.80}[kusur["seviye"]]
            if rng.random() < sans:
                durum["bulunan_kusur"] = kusur
                durum["inceleme_raporu"] = f"Hızlı inceleme: '{kusur['ad']}' kusuru fark edildi."
            else:
                durum["inceleme_raporu"] = "Hızlı inceleme: Kesin kusur bulunamadı (şüpheli durum olabilir)."
        else:
            durum["inceleme_raporu"] = "Hızlı inceleme: Belirgin bir kusur görülmedi."
    elif tip == "seffaf_paylas":
        durum["inceleme_durumu"] = "detayli"
        if kusur is not None:
            durum["bulunan_kusur"] = kusur
            durum["inceleme_raporu"] = f"Satıcı kusuru şeffafça paylaştı: '{kusur['ad']}'."
        else:
            durum["inceleme_raporu"] = "Satıcı ürünün kusursuz olduğunu şeffafça doğruladı."
        # Aynı şeffaf paylaşım birden fazla yapılırsa güven tekrar tekrar artmaz.
        if not durum["seffaf_paylasildi"]:
            durum["seffaf_paylasildi"] = True
            puan_guncelle(durum, "seffaf_paylas")

    return durum["inceleme_raporu"]


# ============================================================================
# BÖLÜM 2 (2. KİŞİ): ALICI VE SATICI AJAN KARARLARI
# ============================================================================

# Alıcı ajan bütçeyi aşmadan en düşük fiyata almaya çalışır.
# Satıcı ajan taban fiyatın altına inmeden en yüksek fiyata satmaya çalışır.
# İki ajan da oyun durumunu doğrudan değiştirmez; sadece karar sözlüğü döndürür.
def alici_karar_ver(durum, mudahale=None):
    """Alıcının mevcut durumu okuyarak yapılandırılmış karar sözlüğü üretir."""
    urun = durum["urun"]
    baslangic = urun["baslangic"]
    butce = durum["baslangic_butce"]
    satici_fiyat = durum["satici_fiyat"]
    onceki_teklif = durum["alici_teklif"]
    sabir = durum["sabir"]
    tur = durum["tur"]
    strateji = durum["strateji"]

    # --- Blok 2.1: Müdahale ile strateji değişimi ve çekilme kontrolü ---
    if mudahale in ("agresif", "sabirli", "ikna"):
        strateji = mudahale

    if mudahale == "cekil" or sabir <= 10:
        gerekce = "Oyuncu çekildi." if mudahale == "cekil" else f"Sabır kritik seviyede ({sabir}/100)."
        return {
            "ajan": "alici",
            "aksiyon": "cekil",
            "fiyat": None,
            "strateji": strateji,
            "mod": "cekilme",
            "mesaj": "Bu şartlarda devam edemeyeceğim, pazarlıktan çekiliyorum.",
            "gerekce": gerekce,
        }

    # --- Blok 2.2: Oyuncunun doğrudan kabul komutu (bütçe sınırı korunur) ---
    if mudahale == "kabul":
        if satici_fiyat <= butce:
            return {
                "ajan": "alici",
                "aksiyon": "kabul",
                "fiyat": satici_fiyat,
                "strateji": strateji,
                "mod": "oyuncu_onay",
                "mesaj": f"Mevcut {tl(satici_fiyat)} teklifinizi kabul ediyorum.",
                "gerekce": "Oyuncu kabul etti ve fiyat bütçe içinde.",
            }
        return {
            "ajan": "alici",
            "aksiyon": "karsi_teklif",
            "fiyat": butce,
            "strateji": strateji,
            "mod": "butce_tavan",
            "mesaj": f"Bütçem en fazla {tl(butce)}, bu fiyattan alabilirim.",
            "gerekce": "Mevcut fiyat bütçeyi aştığı için bütçe tavanı teklif edildi.",
        }

    # --- Blok 2.3: Kusura göre hedef fiyat düşürme ve otomatik kabul ---
    # Bilinen kusur varsa alıcı indirim oranı kadar daha düşük bir hedef belirler.
    etkin_hedef = urun["hedef"]
    kusur = durum["bulunan_kusur"]
    if kusur is not None:
        kusur_tavan = yuvarla(baslangic * (1.0 - kusur["indirim"]))
        etkin_hedef = min(etkin_hedef, kusur_tavan)

    # 2. turdan itibaren satıcı hedef fiyata veya altına indiyse alıcı kabul eder.
    if tur > 1 and satici_fiyat <= etkin_hedef and satici_fiyat <= butce:
        return {
            "ajan": "alici",
            "aksiyon": "kabul",
            "fiyat": satici_fiyat,
            "strateji": strateji,
            "mod": "hedef_yakalandi",
            "mesaj": f"{tl(satici_fiyat)} benim için uygun, anlaşabiliriz.",
            "gerekce": f"Satıcı fiyatı hedef olan {tl(etkin_hedef)} seviyesine veya altına indi.",
        }

    # --- Blok 2.4: Strateji seçimi ve Kısasa Kısas (Tit-for-Tat) mantığı ---
    # Kısasa Kısas'ta satıcı indirim yaparsa alıcı yumuşar; diretirse sertleşir.
    mod = strateji
    aksiyon = "teklif" if onceki_teklif is None else "karsi_teklif"

    if strateji == "kisasa_kisas":
        if tur == 1 or durum["son_satici_aksiyon"] is None:
            mod = "yapici_acilis"
            acilis_oran, artis_oran = 0.78, 0.20
            mesaj_taban = "Yapıcı bir başlangıç yapıyorum; tavrınıza göre karşılık vereceğim:"
        elif durum["son_satici_aksiyon"] == "reddet" or durum["son_satici_indirim"] <= 0:
            mod = "siki"
            acilis_oran, artis_oran = 0.78, 0.03
            mesaj_taban = "İndirim yapmadığınız için ben de temkinli artırıyorum:"
        elif durum["son_satici_indirim"] >= baslangic * 0.02:
            mod = "isbirlikci"
            aksiyon = "ikna"
            acilis_oran, artis_oran = 0.78, 0.32
            mesaj_taban = "Yaptığınız indirime karşılık ben de anlamlı bir adım atıyorum:"
        else:
            mod = "dengeli"
            acilis_oran, artis_oran = 0.78, 0.18
            mesaj_taban = "Adımınıza paralel olarak dengeli bir teklif sunuyorum:"
    elif strateji == "agresif":
        acilis_oran, artis_oran = 0.68, 0.10
        mesaj_taban = "Fiyat hâlâ yüksek, teklifim:"
    elif strateji == "sabirli":
        acilis_oran, artis_oran = 0.75, 0.12
        mesaj_taban = "Acelem yok, sakin ve ölçülü teklifim:"
    elif strateji == "ikna":
        aksiyon = "ikna"
        acilis_oran, artis_oran = 0.78, 0.24
        mesaj_taban = "Ürünün durumunu ve piyasayı düşünürsek makul teklifim:"
    else:  # dengeli
        acilis_oran, artis_oran = 0.76, 0.20
        mesaj_taban = "Orta yolu bulmak adına teklifim:"

    # --- Blok 2.5: Yeni teklifin hesaplanması ve üst sınır koruması ---
    if onceki_teklif is None:
        teklif = yuvarla(min(baslangic * acilis_oran, etkin_hedef * 0.96))
    else:
        fark = max(0, satici_fiyat - onceki_teklif)
        artis = max(50, yuvarla(fark * artis_oran))
        teklif = onceki_teklif + artis

    # Güvenlik: alıcı teklifi geri düşemez, bütçeyi ve satıcı fiyatını aşamaz.
    if onceki_teklif is not None:
        teklif = max(teklif, onceki_teklif)
    teklif = min(teklif, butce, satici_fiyat)

    etiket = ALICI_STRATEJILERI.get(strateji, strateji)
    return {
        "ajan": "alici",
        "aksiyon": aksiyon,
        "fiyat": int(teklif),
        "strateji": strateji,
        "mod": mod,
        "mesaj": f"{mesaj_taban} {tl(teklif)}.",
        "gerekce": f"Strateji: {etiket} | Mod: {mod} | Etkin hedef: {tl(etkin_hedef)} | Bütçe: {tl(butce)}",
    }


def satici_karar_ver(durum, alici_karari, satici_mudahale=None):
    """Satıcının mevcut durumu ve alıcı kararını okuyarak karar sözlüğü üretir."""
    urun = durum["urun"]
    taban = urun["taban"]
    mevcut_fiyat = durum["satici_fiyat"]
    kisilik = durum["kisilik"]
    kisilik_bilgi = SATICI_KISILIKLERI[kisilik]
    zorluk_bilgi = ZORLUKLAR[durum["zorluk"]]
    guven = durum["guven"]
    teklif = alici_karari["fiyat"] if alici_karari["fiyat"] is not None else durum["alici_teklif"]

    # --- Blok 2.6: Satıcı rolündeki oyuncu müdahaleleri ---
    if satici_mudahale == "satici_cekil":
        return {
            "ajan": "satici",
            "aksiyon": "cekil",
            "fiyat": None,
            "kisilik": kisilik,
            "mesaj": "Bu şartlarda satış yapmayacağım, masadan çekiliyorum.",
            "gerekce": "Satıcı oyuncu satıştan çekildi.",
        }

    if satici_mudahale == "satici_kabul" and teklif is not None and teklif >= taban:
        anlasma = min(teklif, mevcut_fiyat)
        return {
            "ajan": "satici",
            "aksiyon": "kabul",
            "fiyat": int(anlasma),
            "kisilik": kisilik,
            "mesaj": f"{tl(anlasma)} teklifinizi kabul ediyorum, hayırlı olsun.",
            "gerekce": f"Satıcı oyuncu onayladı ({tl(anlasma)} >= taban {tl(taban)}).",
        }

    if satici_mudahale == "diret":
        return {
            "ajan": "satici",
            "aksiyon": "reddet",
            "fiyat": mevcut_fiyat,
            "kisilik": kisilik,
            "mesaj": f"Bu fiyata inemem, {tl(mevcut_fiyat)} sabit.",
            "gerekce": "Satıcı oyuncu fiyatta diretmeyi seçti.",
        }

    # --- Blok 2.7: Alıcının çekilme, kabul veya teklifsizlik durumuna yanıt ---
    if alici_karari["aksiyon"] == "cekil":
        return {
            "ajan": "satici",
            "aksiyon": "reddet",
            "fiyat": mevcut_fiyat,
            "kisilik": kisilik,
            "mesaj": "Kararınıza saygı duyuyorum, iyi günler.",
            "gerekce": "Alıcı pazarlıktan çekildi.",
        }

    # Alıcı teklifi satıcının güncel fiyatından büyükse min(teklif, mevcut_fiyat) alınır.
    if alici_karari["aksiyon"] == "kabul" and teklif is not None and teklif >= taban:
        anlasma = min(teklif, mevcut_fiyat)
        return {
            "ajan": "satici",
            "aksiyon": "kabul",
            "fiyat": int(anlasma),
            "kisilik": kisilik,
            "mesaj": f"{tl(anlasma)} üzerinde anlaştık.",
            "gerekce": f"Alıcı fiyatı kabul etti; taban ({tl(taban)}) korundu.",
        }

    if teklif is None:
        return {
            "ajan": "satici",
            "aksiyon": "reddet",
            "fiyat": mevcut_fiyat,
            "kisilik": kisilik,
            "mesaj": f"Geçerli bir teklif bekliyorum; fiyatım {tl(mevcut_fiyat)}.",
            "gerekce": "Henüz değerlendirilecek alıcı teklifi yok.",
        }

    # --- Blok 2.8: Kişilik, zorluk, güven ve müdahaleye göre indirim hesabı ---
    # Güven çarpanı [0.70, 1.30] aralığında sınırlıdır; fiyat kendiliğinden çökmez.
    guven_carpan = 0.70 + (guven / 100.0) * 0.60
    mudahale_carpan = 1.0
    if satici_mudahale == "indirim":
        mudahale_carpan = 1.6
    elif satici_mudahale == "deger_savun":
        mudahale_carpan = 0.5
    elif satici_mudahale == "kusur_paylas":
        mudahale_carpan = 1.2

    ikna_carpan = 1.2 if alici_karari["aksiyon"] == "ikna" else 1.0
    fark = max(0, mevcut_fiyat - max(teklif, taban))
    indirim_orani = min(
        0.65,
        kisilik_bilgi["oran"] * zorluk_bilgi["taviz"] * guven_carpan * mudahale_carpan * ikna_carpan,
    )
    indirim = yuvarla(fark * indirim_orani)

    # Güven çok düştüyse (<= 15) ve manuel indirim yoksa satıcı indirim yapmaz.
    if guven <= 15 and satici_mudahale != "indirim":
        indirim = 0

    # Güvenlik: satıcı taban fiyatın altına inemez ve fiyatı yukarı artıramaz.
    yeni_fiyat = max(taban, mevcut_fiyat - indirim)
    yeni_fiyat = min(yeni_fiyat, mevcut_fiyat)

    # --- Blok 2.9: Kabul marjı, karşı teklif veya reddetme kararı ---
    kabul_marji = max(0, int((urun["baslangic"] - taban) * (0.04 if zorluk_bilgi["taviz"] < 1 else 0.08)))
    if teklif >= taban and (teklif >= yeni_fiyat or (guven >= 65 and teklif >= taban + kabul_marji)):
        anlasma = min(teklif, mevcut_fiyat)
        return {
            "ajan": "satici",
            "aksiyon": "kabul",
            "fiyat": int(anlasma),
            "kisilik": kisilik,
            "mesaj": f"Teklifiniz ({tl(anlasma)}) bana uyar, el sıkışalım.",
            "gerekce": f"Teklif taban fiyatın ({tl(taban)}) üzerinde ve kabul eşiğinde.",
        }

    if yeni_fiyat < mevcut_fiyat:
        return {
            "ajan": "satici",
            "aksiyon": "karsi_teklif",
            "fiyat": int(yeni_fiyat),
            "kisilik": kisilik,
            "mesaj": f"{tl(teklif)} düşük kalıyor; sizin için {tl(yeni_fiyat)} yapabilirim.",
            "gerekce": f"Kişilik: {kisilik_bilgi['ad']} | Güven: {guven}/100 | Taban: {tl(taban)}",
        }

    return {
        "ajan": "satici",
        "aksiyon": "reddet",
        "fiyat": mevcut_fiyat,
        "kisilik": kisilik,
        "mesaj": f"Bu teklifi kabul edemem, son fiyatım {tl(mevcut_fiyat)}.",
        "gerekce": f"İndirim koşulu oluşmadı (Güven: {guven}/100 | Taban: {tl(taban)}).",
    }


# ============================================================================
# BÖLÜM 3 (3. KİŞİ): TUR MOTORU, PUANLAMA VE 7 OYUN SONU
# ============================================================================

# --- Blok 3.1: Olay Tabanlı Puanlama (Sabır ve Güven: 0-100) ---
# Normal tur geçişi ('tur_gecti') güveni asla otomatik artırmaz.
def puan_guncelle(durum, olay):
    """Sabır ve güven puanlarını yalnızca tanımlı olaylara göre günceller."""
    zorluk = ZORLUKLAR[durum["zorluk"]]

    if olay == "tur_gecti":
        durum["sabir"] = sinirla(durum["sabir"] - 6 * zorluk["sabir_kaybi"])
    elif olay == "makul_teklif":
        durum["guven"] = sinirla(durum["guven"] + 6)
    elif olay == "dusuk_teklif":
        durum["guven"] = sinirla(durum["guven"] - 10)
        durum["sabir"] = sinirla(durum["sabir"] - 4 * zorluk["sabir_kaybi"])
    elif olay == "ikna":
        durum["guven"] = sinirla(durum["guven"] + 8)
    elif olay == "agresif":
        durum["guven"] = sinirla(durum["guven"] - 8)
        durum["sabir"] = sinirla(durum["sabir"] - 5 * zorluk["sabir_kaybi"])
    elif olay == "satici_indirim":
        durum["sabir"] = sinirla(durum["sabir"] + 3)
        durum["guven"] = sinirla(durum["guven"] + 4)
    elif olay == "satici_red":
        durum["sabir"] = sinirla(durum["sabir"] - 9 * zorluk["sabir_kaybi"])
    elif olay == "seffaf_paylas":
        durum["guven"] = sinirla(durum["guven"] + 12)


# --- Blok 3.2: Tek Tur Çalıştırma ve Karar Doğrulama Motoru ---
# Her turda önce alıcı, sonra satıcı karar verir; motor sınırları doğrular.
def tur_oynat(durum, mudahale=None):
    """Tek bir pazarlık turunu çalıştırır ve doğrulama kurallarını uygular."""
    if durum["bitti"] or durum["karar_bekliyor"]:
        return None

    durum["tur"] += 1
    tur = durum["tur"]
    urun = durum["urun"]
    rol = durum["rol"]

    # Müdahaleyi seçili role göre yönlendir
    alici_mud = mudahale if rol == "alici" else None
    satici_mud = mudahale if rol == "satici" else None

    if alici_mud in ("agresif", "sabirli", "ikna"):
        durum["strateji"] = alici_mud

    inceleme_notu = None
    if alici_mud == "incele":
        inceleme_notu = urun_incele(durum, "detayli")
    elif satici_mud == "kusur_paylas":
        inceleme_notu = urun_incele(durum, "seffaf_paylas")

    # Alıcı kararı ve bütçe/fiyat sınırı doğrulaması
    alici_karari = alici_karar_ver(durum, mudahale=alici_mud)
    if alici_karari["fiyat"] is not None:
        alici_karari["fiyat"] = min(int(alici_karari["fiyat"]), durum["baslangic_butce"], durum["satici_fiyat"])

    # Alıcı olay puanlarının işlenmesi
    puan_guncelle(durum, "tur_gecti")
    if alici_karari["aksiyon"] in ("teklif", "karsi_teklif", "ikna") and alici_karari["fiyat"] is not None:
        durum["teklif_sayisi"] += 1
        durum["alici_teklif"] = alici_karari["fiyat"]
        oran = alici_karari["fiyat"] / urun["baslangic"]
        if oran < 0.72:
            puan_guncelle(durum, "dusuk_teklif")
        elif oran >= 0.80:
            puan_guncelle(durum, "makul_teklif")
    if alici_karari["aksiyon"] == "ikna":
        puan_guncelle(durum, "ikna")
    if alici_karari["strateji"] == "agresif" or alici_mud == "agresif":
        puan_guncelle(durum, "agresif")
    if alici_karari["aksiyon"] == "cekil":
        durum["cekildi"] = True

    # Satıcı kararı ve taban fiyat / tek yönlü düşüş doğrulaması
    eski_satici_fiyat = durum["satici_fiyat"]
    satici_karari = satici_karar_ver(durum, alici_karari, satici_mudahale=satici_mud)
    if satici_karari["fiyat"] is not None:
        satici_karari["fiyat"] = max(urun["taban"], min(int(satici_karari["fiyat"]), eski_satici_fiyat))

    if satici_karari["aksiyon"] == "karsi_teklif" and satici_karari["fiyat"] is not None:
        indirim = eski_satici_fiyat - satici_karari["fiyat"]
        durum["satici_fiyat"] = satici_karari["fiyat"]
        durum["son_satici_indirim"] = max(0, indirim)
        if indirim >= max(200, int(urun["baslangic"] * 0.02)):
            puan_guncelle(durum, "satici_indirim")
    elif satici_karari["aksiyon"] == "reddet":
        durum["son_satici_indirim"] = 0
        if not durum["cekildi"]:
            puan_guncelle(durum, "satici_red")
    elif satici_karari["aksiyon"] == "cekil":
        durum["son_satici_indirim"] = 0
        durum["satici_cekildi"] = True
    elif satici_karari["aksiyon"] == "kabul":
        durum["son_satici_indirim"] = max(0, eski_satici_fiyat - (satici_karari["fiyat"] or eski_satici_fiyat))

    durum["son_satici_aksiyon"] = satici_karari["aksiyon"]

    # Anlaşma kontrolü: ortalama alınmaz, her zaman min(alıcı, satıcı) seçilir.
    anlasma_aday = None
    alici_fiyat = alici_karari["fiyat"] if alici_karari["fiyat"] is not None else durum["alici_teklif"]
    if not durum["cekildi"] and not durum["satici_cekildi"]:
        if satici_karari["aksiyon"] == "kabul" and satici_karari["fiyat"] is not None:
            anlasma_aday = min(satici_karari["fiyat"], durum["satici_fiyat"])
        elif alici_fiyat is not None and alici_fiyat >= durum["satici_fiyat"]:
            anlasma_aday = min(alici_fiyat, durum["satici_fiyat"])

    acik_onay = (alici_mud == "kabul") or (satici_mud == "satici_kabul")

    if anlasma_aday is not None and urun["taban"] <= anlasma_aday <= durum["baslangic_butce"]:
        durum["satici_fiyat"] = anlasma_aday
        if acik_onay:
            durum["satin_alindi"] = True
            durum["final_fiyat"] = anlasma_aday
            durum["kalan_butce"] = durum["baslangic_butce"] - anlasma_aday
        else:
            # Oyuncu doğrudan kabul etmediyse konuşma sonu onayı beklenir.
            durum["karar_bekliyor"] = True
            durum["bekleyen_fiyat"] = anlasma_aday

    # 10. tur sonunda geçerli bir teklif varsa oyuncuya son karar sorulur.
    if (
        not durum["satin_alindi"]
        and not durum["karar_bekliyor"]
        and tur >= durum["maks_tur"]
        and durum["sabir"] > 0
        and not durum["cekildi"]
        and not durum["satici_cekildi"]
    ):
        aday = durum["alici_teklif"] if rol == "satici" else durum["satici_fiyat"]
        if aday is not None and urun["taban"] <= aday <= durum["baslangic_butce"]:
            durum["karar_bekliyor"] = True
            durum["bekleyen_fiyat"] = aday

    durum["fiyat_gecmisi"].append((tur, durum["alici_teklif"], durum["satici_fiyat"]))

    # Onay beklenmiyorsa oyun sonu koşulları kontrol edilir.
    if not durum["karar_bekliyor"]:
        sonuc = sonuc_belirle(durum)
        if sonuc is not None:
            durum["sonuc"] = sonuc
            durum["bitti"] = True

    return {
        "tur": tur,
        "inceleme_notu": inceleme_notu,
        "alici": alici_karari,
        "satici": satici_karari,
        "sabir": durum["sabir"],
        "guven": durum["guven"],
        "alici_teklif": durum["alici_teklif"],
        "satici_fiyat": durum["satici_fiyat"],
    }


# --- Blok 3.3: Konuşma Sonu Nihai Karar (Al/Alma veya Sat/Vazgeç) ---
def son_karar_ver(durum, onayla):
    """Konuşma sonunda oyuncunun nihai onay veya vazgeçme kararını uygular."""
    if durum["bitti"] or not durum["karar_bekliyor"]:
        return durum["sonuc"]

    fiyat = durum["bekleyen_fiyat"]
    durum["karar_bekliyor"] = False
    durum["bekleyen_fiyat"] = None
    urun = durum["urun"]

    if onayla and fiyat is not None and urun["taban"] <= fiyat <= durum["baslangic_butce"]:
        durum["satin_alindi"] = True
        durum["final_fiyat"] = fiyat
        durum["satici_fiyat"] = fiyat
        durum["kalan_butce"] = durum["baslangic_butce"] - fiyat
        son_tur = durum["fiyat_gecmisi"][-1]
        durum["fiyat_gecmisi"][-1] = (son_tur[0], son_tur[1], fiyat)
    else:
        durum["satin_alindi"] = False
        if durum["rol"] == "satici":
            durum["satici_cekildi"] = True
        else:
            durum["cekildi"] = True

    durum["sonuc"] = sonuc_belirle(durum) or "no_agreement"
    durum["bitti"] = True
    return durum["sonuc"]


# --- Blok 3.4: Yedi Oyun Sonu Öncelik Sırası ---
# Satın alma varsa: hidden_defect -> impatient_purchase -> perfect_bargain -> smart_shopping -> win_win
# Satın alma yoksa: negotiation_crisis -> smart_shopping (kusurlu çekilme) -> no_agreement
def sonuc_belirle(durum):
    """7 oyun sonunu çakışmadan katı öncelik sırasıyla belirler."""
    urun = durum["urun"]
    kusur = durum["gercek_kusur"]
    bulunan = durum["bulunan_kusur"]

    if durum["satin_alindi"]:
        if kusur is not None and bulunan is None:
            return "hidden_defect"
        if durum["teklif_sayisi"] == 0:
            return "impatient_purchase"
        if kusur is None and durum["final_fiyat"] <= urun["hedef"]:
            return "perfect_bargain"
        if kusur is not None and bulunan is not None:
            adil_tavan = yuvarla(urun["baslangic"] * (1.0 - kusur["indirim"]))
            if durum["final_fiyat"] <= adil_tavan:
                return "smart_shopping"
        return "win_win"

    if durum["sabir"] <= 0:
        return "negotiation_crisis"
    if durum["cekildi"] or durum["satici_cekildi"] or durum["tur"] >= durum["maks_tur"]:
        if bulunan is not None and durum["cekildi"]:
            return "smart_shopping"
        return "no_agreement"
    return None


# --- Blok 3.5: Oyun Sonu Performans Özeti ---
def ozet_olustur(durum):
    """Oyun sonunda istatistik, performans puanı, unvan ve öneri üretir."""
    urun = durum["urun"]
    sonuc_kodu = durum["sonuc"] or "no_agreement"
    baslik, aciklama = OYUN_SONLARI[sonuc_kodu]

    if durum["satin_alindi"] and durum["final_fiyat"] is not None:
        tasarruf = urun["baslangic"] - durum["final_fiyat"]
        tasarruf_yuzde = (tasarruf / urun["baslangic"]) * 100
        taban_ustu_kar = durum["final_fiyat"] - urun["taban"]
    else:
        tasarruf = 0
        tasarruf_yuzde = 0.0
        taban_ustu_kar = 0

    puan = 50 + int(tasarruf_yuzde * 1.5) + int(durum["sabir"] * 0.15) + int(durum["guven"] * 0.15)
    if sonuc_kodu in ("hidden_defect", "negotiation_crisis"):
        puan -= 30
    elif sonuc_kodu == "perfect_bargain":
        puan += 15
    puan = sinirla(puan)

    if sonuc_kodu == "hidden_defect":
        unvan = "Risky Shopper"
        oneri = "Satın almadan önce mutlaka 'detayli' inceleme yapın."
    elif sonuc_kodu == "negotiation_crisis":
        unvan = "Poor Negotiator"
        oneri = "Daha yapıcı teklifler ve indirim/ikna adımlarıyla sabrı koruyun."
    elif sonuc_kodu == "perfect_bargain":
        unvan = "Negotiation Master"
        oneri = "Harika bir stratejiyle kusursuz ürünü hedef fiyatta kapattınız."
    elif sonuc_kodu == "smart_shopping":
        unvan = "Smart Buyer"
        oneri = "Kusur kanıtını doğru kullanıp riski iyi yönettiniz."
    elif durum["satin_alindi"]:
        unvan = "Budget Protector"
        oneri = "Dengeli bir anlaşma sağladınız; bir sonraki oyunda daha erken ikna deneyin."
    else:
        unvan = "Patient Trader"
        oneri = "Anlaşma için tarafların biraz daha fazla taviz vermesi gerekir."

    return {
        "sonuc_kodu": sonuc_kodu,
        "baslik": baslik,
        "aciklama": aciklama,
        "tasarruf": tasarruf,
        "tasarruf_yuzde": round(tasarruf_yuzde, 1),
        "taban_ustu_kar": taban_ustu_kar,
        "puan": puan,
        "unvan": unvan,
        "oneri": oneri,
    }


# ============================================================================
# BÖLÜM 4 (4. KİŞİ): TERMİNAL ÇALIŞTIRMA VE KULLANICI ETKİLEŞİMİ
# ============================================================================

# --- Blok 4.1: Rol Bazlı Oyuncu Müdahale Menüleri ---
ALICI_MUDAHALELERI = [
    ("1", None, "Normal devam et (bir tur oynat)"),
    ("2", "agresif", "Daha agresif pazarlık yap"),
    ("3", "sabirli", "Sabırlı ol"),
    ("4", "ikna", "Satıcıyı ikna etmeye çalış"),
    ("5", "incele", "Ürünü detaylı incele"),
    ("6", "kabul", "Mevcut teklifi kabul et"),
    ("7", "cekil", "Pazarlıktan çekil"),
]

SATICI_MUDAHALELERI = [
    ("1", None, "Normal devam et (bir tur oynat)"),
    ("2", "diret", "Fiyatta diret"),
    ("3", "indirim", "İndirim teklif et"),
    ("4", "deger_savun", "Ürün değerini savun"),
    ("5", "kusur_paylas", "Kusuru şeffafça paylaş"),
    ("6", "satici_kabul", "Alıcının teklifini kabul et"),
    ("7", "satici_cekil", "Satıştan çekil"),
]


# --- Blok 4.2: Sade Terminal Yazdırma ve Seçim Fonksiyonları ---
def menu_sec(baslik, secenekler, varsayilan):
    """Kullanıcıdan numaralı menüden basit bir seçim alır."""
    print(f"\n{baslik}")
    for i, (_, etiket) in enumerate(secenekler, start=1):
        print(f"  {i}) {etiket}")
    secim = input(f"Seçiminiz (Enter = {varsayilan}): ").strip()
    if secim.isdigit():
        idx = int(secim) - 1
        if 0 <= idx < len(secenekler):
            return secenekler[idx][0]
    return varsayilan


def tur_yazdir(kayit):
    """Tek bir turun konuşma ve gerekçe çıktısını terminale yazar."""
    print(f"\n--- TUR {kayit['tur']} ---")
    if kayit["inceleme_notu"]:
        print(f"  [Bilgi ] {kayit['inceleme_notu']}")
    a = kayit["alici"]
    s = kayit["satici"]
    print(f"  [Alıcı ] ({a['aksiyon']} | {a['mod']}) {tl(a['fiyat'])} -> {a['mesaj']}")
    print(f"           Gerekçe: {a['gerekce']}")
    print(f"  [Satıcı] ({s['aksiyon']}) {tl(s['fiyat'])} -> {s['mesaj']}")
    print(f"           Gerekçe: {s['gerekce']}")
    print(f"  [Durum ] Sabır: {kayit['sabir']}/100 | Güven: {kayit['guven']}/100")


def gecmis_tablosu_yazdir(durum):
    """Tüm turların fiyat değişim geçmişini sade metin tablosu olarak gösterir."""
    print("\nFiyat Geçmişi Tablosu:")
    print(f"  {'Tur':<5} {'Alıcı Teklifi':<16} {'Satıcı Fiyatı':<16}")
    print("  " + "-" * 39)
    for tur, alici_f, satici_f in durum["fiyat_gecmisi"]:
        print(f"  {tur:<5} {tl(alici_f):<16} {tl(satici_f):<16}")


def ozet_yazdir(durum):
    """Oyun sonu analiz özetini terminale yazar."""
    ozet = ozet_olustur(durum)
    print("\n" + "=" * 56)
    print(f"OYUN SONU: {ozet['baslik']} ({ozet['sonuc_kodu']})")
    print(ozet["aciklama"])
    print("-" * 56)
    print(f"Rol               : {'Satıcı' if durum['rol'] == 'satici' else 'Alıcı'}")
    print(f"Başlangıç Fiyatı  : {tl(durum['urun']['baslangic'])}")
    print(f"Final Fiyat       : {tl(durum['final_fiyat'])}")
    if durum["rol"] == "satici":
        print(f"Satıcı Taban      : {tl(durum['urun']['taban'])}")
        print(f"Taban Üstü Kâr    : {tl(ozet['taban_ustu_kar'])}")
    else:
        print(f"Tasarruf          : {tl(ozet['tasarruf'])} (%{ozet['tasarruf_yuzde']})")
        print(f"Kalan Bütçe       : {tl(durum['kalan_butce'])}")
    print(f"Son Sabır / Güven : {durum['sabir']}/100 | {durum['guven']}/100")
    print(f"Tur Sayısı        : {durum['tur']}/{durum['maks_tur']}")
    print(f"Performans Puanı  : {ozet['puan']}/100 | Unvan: {ozet['unvan']}")
    print(f"Öneri             : {ozet['oneri']}")
    print("=" * 56)
    gecmis_tablosu_yazdir(durum)


# --- Blok 4.3: Ana Oyun Döngüsü (Etkileşimli veya Otomatik Demo) ---
def oyunu_calistir(durum, otomatik=False):
    """Pazarlık döngüsünü sade print/input ile çalıştırır."""
    urun = durum["urun"]
    print("=" * 56)
    print("AI PAZARLIK — SADE TERMİNAL SİMÜLASYONU")
    print("=" * 56)
    print(f"Rol      : {'Satıcı' if durum['rol'] == 'satici' else 'Alıcı'}")
    print(f"Ürün     : {urun['ad']} ({urun['kategori']})")
    print(f"Açılış   : {tl(urun['baslangic'])} | Bütçe: {tl(urun['butce'])} | Taban: {tl(urun['taban'])}")
    print(f"Zorluk   : {ZORLUKLAR[durum['zorluk']]['ad']} | Alıcı: {ALICI_STRATEJILERI[durum['strateji']]} | Satıcı: {SATICI_KISILIKLERI[durum['kisilik']]['ad']}")
    print(f"İnceleme : {durum['inceleme_raporu']}")

    while not durum["bitti"]:
        # Anlaşma veya 10. tur sonunda oyuncunun son onayı alınır.
        if durum["karar_bekliyor"]:
            fiyat = durum["bekleyen_fiyat"]
            if otomatik:
                print(f"\n[Otomatik Karar] {tl(fiyat)} fiyatı onaylandı.")
                son_karar_ver(durum, True)
            else:
                soru = (
                    f"\nAlıcının son teklifi {tl(fiyat)}. Ürünü satmak istiyor musunuz? (e/h): "
                    if durum["rol"] == "satici"
                    else f"\nMasadaki son fiyat {tl(fiyat)}. Ürünü satın almak istiyor musunuz? (e/h): "
                )
                cevap = input(soru).strip().lower()
                son_karar_ver(durum, cevap in ("e", "evet", "y", "yes"))
            break

        mudahale = None
        if not otomatik:
            menu = SATICI_MUDAHALELERI if durum["rol"] == "satici" else ALICI_MUDAHALELERI
            print("\nMüdahale seçin:")
            for tus, _, yazi in menu:
                print(f"  {tus}) {yazi}")
            secim = input("Hamleniz (Enter = 1): ").strip() or "1"
            for tus, kod, _ in menu:
                if secim == tus:
                    mudahale = kod
                    break

        kayit = tur_oynat(durum, mudahale=mudahale)
        if kayit is not None:
            tur_yazdir(kayit)

    ozet_yazdir(durum)


# --- Blok 4.4: Komut Satırı Argümanları ve Program Giriş Noktası ---
def main():
    parser = argparse.ArgumentParser(description="Sade terminal AI pazarlık simülasyonu")
    parser.add_argument("--oto", action="store_true", help="Kullanıcı sormadan otomatik oynatır.")
    parser.add_argument("--rol", choices=["alici", "satici"], default=None)
    parser.add_argument("--urun", choices=list(URUNLER.keys()), default=None)
    parser.add_argument("--zorluk", choices=list(ZORLUKLAR.keys()), default=None)
    parser.add_argument("--strateji", choices=list(ALICI_STRATEJILERI.keys()), default=None)
    parser.add_argument("--kisilik", choices=list(SATICI_KISILIKLERI.keys()), default=None)
    parser.add_argument("--inceleme", choices=["yok", "hizli", "detayli"], default=None)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.oto:
        durum = yeni_oyun(
            urun_id=args.urun or "telefon",
            rol=args.rol or "alici",
            zorluk=args.zorluk or "orta",
            strateji=args.strateji or "dengeli",
            kisilik=args.kisilik,
            inceleme=args.inceleme or "yok",
            seed=args.seed,
        )
        oyunu_calistir(durum, otomatik=True)
        return

    rol = args.rol or menu_sec("1) Rolünüz:", [("alici", "Alıcı"), ("satici", "Satıcı")], "alici")
    urun_id = args.urun or menu_sec(
        "2) Ürün seçin:",
        [(k, f"{v['ad']} ({tl(v['baslangic'])})") for k, v in URUNLER.items()],
        "telefon",
    )
    zorluk = args.zorluk or menu_sec(
        "3) Zorluk seçin:",
        [(k, v["ad"]) for k, v in ZORLUKLAR.items()],
        "orta",
    )
    strateji = args.strateji or menu_sec(
        "4) Alıcı stratejisi:",
        [(k, v) for k, v in ALICI_STRATEJILERI.items()],
        "dengeli",
    )
    kisilik = args.kisilik or menu_sec(
        "5) Satıcı kişiliği:",
        [(k, v["ad"]) for k, v in SATICI_KISILIKLERI.items()],
        "profesyonel",
    )
    inceleme = args.inceleme or menu_sec(
        "6) Başlangıç incelemesi:",
        [("yok", "İnceleme yapma"), ("hizli", "Hızlı inceleme"), ("detayli", "Detaylı inceleme")],
        "detayli",
    )

    durum = yeni_oyun(
        urun_id=urun_id,
        rol=rol,
        zorluk=zorluk,
        strateji=strateji,
        kisilik=kisilik,
        inceleme=inceleme,
        seed=args.seed,
    )
    oyunu_calistir(durum, otomatik=False)


if __name__ == "__main__":
    main()
