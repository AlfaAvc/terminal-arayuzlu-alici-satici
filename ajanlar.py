"""BÖLÜM 2 (2. KİŞİ): ALICI VE SATICI AJAN KARARLARI.

Bu dosya yalnızca 'veri' modülünü kullanır.
Alıcı ajan bütçeyi aşmadan en düşük fiyata almaya çalışır.
Satıcı ajan taban fiyatın altına inmeden en yüksek fiyata satmaya çalışır.
İki ajan da oyun durumunu doğrudan değiştirmez; yalnızca karar sözlüğü döndürür.
"""

from veri import ALICI_STRATEJILERI, SATICI_KISILIKLERI, ZORLUKLAR, tl, yuvarla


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
