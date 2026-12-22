"""BÖLÜM 3 (3. KİŞİ): OYUN KURULUMU, TUR MOTORU, PUANLAMA VE 7 OYUN SONU.

Bu dosya 'random', 'veri' ve 'ajanlar' modüllerini kullanır.
Ajanların ürettiği kararlar burada bütçe/taban sınırlarına göre doğrulanır,
olay tabanlı puanlama yapılır ve çakışmadan tek bir oyun sonu belirlenir.
"""

import random

from ajanlar import alici_karar_ver, satici_karar_ver
from veri import OYUN_SONLARI, SATICI_KISILIKLERI, URUNLER, ZORLUKLAR, sinirla, yuvarla


# --- Blok 3.1: Yeni Oyun Durumu Oluşturma ---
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


# --- Blok 3.2: Gizli Kusur İnceleme Sistemi ---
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


# --- Blok 3.3: Olay Tabanlı Puanlama (Sabır ve Güven: 0-100) ---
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


# --- Blok 3.4: Tek Tur Çalıştırma ve Karar Doğrulama Motoru ---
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


# --- Blok 3.5: Konuşma Sonu Nihai Karar (Al/Alma veya Sat/Vazgeç) ---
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


# --- Blok 3.6: Yedi Oyun Sonu Öncelik Sırası ---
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


# --- Blok 3.7: Oyun Sonu Performans Özeti ---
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
