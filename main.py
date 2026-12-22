"""BÖLÜM 4 (4. KİŞİ): TERMİNAL ÇALIŞTIRMA, KULLANICI ETKİLEŞİMİ VE TESTLER.

Programın giriş noktasıdır; arayüz veya harici paket gerektirmez.
Sade print()/input() ile terminalde çalışır ve '--test' ile 7 temel kuralı doğrular.
"""

import argparse
import sys

from ajanlar import satici_karar_ver
from oyun import (
    ozet_olustur,
    puan_guncelle,
    son_karar_ver,
    sonuc_belirle,
    tur_oynat,
    urun_incele,
    yeni_oyun,
)
from veri import ALICI_STRATEJILERI, SATICI_KISILIKLERI, URUNLER, ZORLUKLAR, tl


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


# --- Blok 4.4: Dahili Doğrulama Testleri (python3 main.py --test) ---
# Ek test dosyası gerektirmeden 7 temel kuralı doğrudan doğrular.
def testleri_calistir():
    """Temel pazarlık kurallarını test eder ve çıkış kodunu (0/1) döndürür."""
    def test_butce_ve_taban():
        durum = yeni_oyun(urun_id="telefon", zorluk="kolay", strateji="agresif", seed=42)
        while not durum["bitti"]:
            if durum["karar_bekliyor"]:
                assert durum["bekleyen_fiyat"] >= durum["urun"]["taban"]
                assert durum["bekleyen_fiyat"] <= durum["baslangic_butce"]
                son_karar_ver(durum, True)
                break
            kayit = tur_oynat(durum)
            if kayit["alici_teklif"] is not None:
                assert kayit["alici_teklif"] <= durum["baslangic_butce"]
            assert kayit["satici_fiyat"] >= durum["urun"]["taban"]

    def test_tur_guveni_artirmaz():
        durum = yeni_oyun(seed=1)
        baslangic_guven = durum["guven"]
        puan_guncelle(durum, "tur_gecti")
        assert durum["guven"] == baslangic_guven
        assert durum["sabir"] < 100

    def test_min_alici_satici_kurali():
        durum = yeni_oyun(urun_id="telefon", seed=2)
        durum["satici_fiyat"] = 20000
        durum["alici_teklif"] = 20500
        alici = {
            "ajan": "alici",
            "aksiyon": "kabul",
            "fiyat": 20500,
            "strateji": "dengeli",
            "mod": "test",
            "mesaj": "",
            "gerekce": "",
        }
        satici = satici_karar_ver(durum, alici)
        assert satici["aksiyon"] == "kabul" and satici["fiyat"] == 20000

    def test_kisasa_kisas_aynalama():
        durum = yeni_oyun(rol="satici", strateji="kisasa_kisas", kisilik="profesyonel", seed=42)
        tur1 = tur_oynat(durum, mudahale="diret")
        assert tur1["alici"]["mod"] == "yapici_acilis"
        assert durum["son_satici_aksiyon"] == "reddet" and durum["son_satici_indirim"] == 0
        tur2 = tur_oynat(durum, mudahale="indirim")
        assert tur2["alici"]["mod"] == "siki" and durum["son_satici_indirim"] > 0
        tur3 = tur_oynat(durum)
        assert tur3["alici"]["mod"] == "isbirlikci"

    def test_kusur_sabit_ve_son_karar():
        bulunan_seed = next(
            s for s in range(1, 30)
            if yeni_oyun(rol="satici", strateji="kisasa_kisas", kisilik="profesyonel", seed=s)["gercek_kusur"] is not None
        )
        durum = yeni_oyun(rol="satici", strateji="kisasa_kisas", kisilik="profesyonel", seed=bulunan_seed)
        ilk_kusur = dict(durum["gercek_kusur"])
        tur_oynat(durum, mudahale="kusur_paylas")
        assert durum["gercek_kusur"] == ilk_kusur and durum["bulunan_kusur"] == ilk_kusur
        assert durum["seffaf_paylasildi"] is True
        guven_once = durum["guven"]
        urun_incele(durum, "seffaf_paylas")
        assert durum["guven"] == guven_once
        durum["karar_bekliyor"] = True
        durum["bekleyen_fiyat"] = 21000
        son_karar_ver(durum, False)
        assert durum["bitti"] is True and durum["satin_alindi"] is False

    def test_yedi_oyun_sonu():
        d = yeni_oyun(seed=1)
        d["gercek_kusur"] = {"ad": "Ekran çizik", "seviye": "orta", "indirim": 0.14}
        d["bulunan_kusur"] = None
        d["satin_alindi"] = True
        d["teklif_sayisi"] = 0
        d["final_fiyat"] = d["urun"]["hedef"]
        assert sonuc_belirle(d) == "hidden_defect"
        d["gercek_kusur"] = None
        assert sonuc_belirle(d) == "impatient_purchase"
        d["teklif_sayisi"] = 3
        assert sonuc_belirle(d) == "perfect_bargain"
        d["gercek_kusur"] = {"ad": "Pil zayıf", "seviye": "dusuk", "indirim": 0.12}
        d["bulunan_kusur"] = d["gercek_kusur"]
        d["final_fiyat"] = 22000
        assert sonuc_belirle(d) == "smart_shopping"
        d["gercek_kusur"] = None
        d["bulunan_kusur"] = None
        d["final_fiyat"] = d["urun"]["hedef"] + 1500
        assert sonuc_belirle(d) == "win_win"
        d["satin_alindi"] = False
        d["sabir"] = 0
        assert sonuc_belirle(d) == "negotiation_crisis"
        d["sabir"] = 50
        d["cekildi"] = True
        d["bulunan_kusur"] = {"ad": "Pil zayıf", "seviye": "dusuk", "indirim": 0.12}
        assert sonuc_belirle(d) == "smart_shopping"
        d["bulunan_kusur"] = None
        d["cekildi"] = False
        d["tur"] = d["maks_tur"]
        assert sonuc_belirle(d) == "no_agreement"

    def test_zorluk_taviz_farki():
        kolay = yeni_oyun(urun_id="telefon", zorluk="kolay", kisilik="profesyonel", seed=2)
        zor = yeni_oyun(urun_id="telefon", zorluk="zor", kisilik="profesyonel", seed=2)
        k_tur = tur_oynat(kolay)
        z_tur = tur_oynat(zor)
        assert (kolay["urun"]["baslangic"] - k_tur["satici_fiyat"]) > (zor["urun"]["baslangic"] - z_tur["satici_fiyat"])

    testler = [
        ("Bütçe ve taban sınırları korunur", test_butce_ve_taban),
        ("Normal tur geçişi güveni artırmaz", test_tur_guveni_artirmaz),
        ("Anlaşma fiyatı min(alıcı, satıcı) ile sınırlanır", test_min_alici_satici_kurali),
        ("Kısasa Kısas satıcıyı aynalar", test_kisasa_kisas_aynalama),
        ("Kusur sabitliği, şeffaf paylaşım ve son karar", test_kusur_sabit_ve_son_karar),
        ("7 oyun sonu öncelik ve erişilebilirlik", test_yedi_oyun_sonu),
        ("Kolay zorlukta taviz zordan büyüktür", test_zorluk_taviz_farki),
    ]

    gecen = 0
    for ad, fn in testler:
        try:
            fn()
            print(f"[OK]   {ad}")
            gecen += 1
        except AssertionError as exc:
            print(f"[HATA] {ad}: {exc}")

    print(f"\nToplam: {gecen}/{len(testler)} test geçti.")
    return 0 if gecen == len(testler) else 1


# --- Blok 4.5: Komut Satırı Argümanları ve Program Giriş Noktası ---
def main():
    parser = argparse.ArgumentParser(description="Sade terminal AI pazarlık simülasyonu")
    parser.add_argument("--test", action="store_true", help="7 temel doğrulama testini çalıştırır.")
    parser.add_argument("--oto", action="store_true", help="Kullanıcı sormadan otomatik oynatır.")
    parser.add_argument("--rol", choices=["alici", "satici"], default=None)
    parser.add_argument("--urun", choices=list(URUNLER.keys()), default=None)
    parser.add_argument("--zorluk", choices=list(ZORLUKLAR.keys()), default=None)
    parser.add_argument("--strateji", choices=list(ALICI_STRATEJILERI.keys()), default=None)
    parser.add_argument("--kisilik", choices=list(SATICI_KISILIKLERI.keys()), default=None)
    parser.add_argument("--inceleme", choices=["yok", "hizli", "detayli"], default=None)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.test:
        sys.exit(testleri_calistir())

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
