"""main.py içindeki temel pazarlık kurallarını doğrulayan sade unittest testleri."""

import unittest

from main import (
    puan_guncelle,
    satici_karar_ver,
    son_karar_ver,
    sonuc_belirle,
    tur_oynat,
    yeni_oyun,
)


class TestPazarlik(unittest.TestCase):
    # 1) Alıcı bütçesini aşamaz, satıcı taban fiyatının altına inemez.
    def test_butce_ve_taban_sinirlari_korunur(self):
        durum = yeni_oyun(urun_id="telefon", zorluk="kolay", strateji="agresif", seed=42)
        while not durum["bitti"]:
            if durum["karar_bekliyor"]:
                self.assertGreaterEqual(durum["bekleyen_fiyat"], durum["urun"]["taban"])
                self.assertLessEqual(durum["bekleyen_fiyat"], durum["baslangic_butce"])
                son_karar_ver(durum, True)
                break
            kayit = tur_oynat(durum)
            if kayit["alici_teklif"] is not None:
                self.assertLessEqual(kayit["alici_teklif"], durum["baslangic_butce"])
            self.assertGreaterEqual(kayit["satici_fiyat"], durum["urun"]["taban"])

    # 2) Normal tur geçişi güven puanını otomatik artırmaz, yalnızca sabrı azaltır.
    def test_tur_gecisi_guveni_artirmaz(self):
        durum = yeni_oyun(seed=1)
        baslangic_guven = durum["guven"]
        puan_guncelle(durum, "tur_gecti")
        self.assertEqual(durum["guven"], baslangic_guven)
        self.assertLess(durum["sabir"], 100)

    # 3) Alıcı teklifi satıcı fiyatından yüksekse ortalama alınmaz, min(alıcı, satıcı) seçilir.
    def test_anlasma_fiyati_satici_fiyatini_asmaz(self):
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
        self.assertEqual(satici["aksiyon"], "kabul")
        self.assertEqual(satici["fiyat"], 20000)

    # 4) Kısasa Kısas stratejisi satıcının bir önceki turdaki tavrını aynalar.
    def test_kisasa_kisas_saticiyi_aynalama(self):
        durum = yeni_oyun(rol="satici", strateji="kisasa_kisas", kisilik="profesyonel", seed=42)
        tur1 = tur_oynat(durum, mudahale="diret")
        self.assertEqual(tur1["alici"]["mod"], "yapici_acilis")
        self.assertEqual(durum["son_satici_aksiyon"], "reddet")
        self.assertEqual(durum["son_satici_indirim"], 0)

        tur2 = tur_oynat(durum, mudahale="indirim")
        self.assertEqual(tur2["alici"]["mod"], "siki")
        self.assertGreater(durum["son_satici_indirim"], 0)

        tur3 = tur_oynat(durum)
        self.assertEqual(tur3["alici"]["mod"], "isbirlikci")

    # 5) Gerçek kusur oyun boyunca sabit kalır, şeffaf paylaşım tekrar puan vermez ve son kararda vazgeçilebilir.
    def test_satici_kusur_paylas_ve_son_karar(self):
        bulunan_seed = None
        for s in range(1, 30):
            d = yeni_oyun(rol="satici", strateji="kisasa_kisas", kisilik="profesyonel", seed=s)
            if d["gercek_kusur"] is not None:
                bulunan_seed = s
                break
        self.assertIsNotNone(bulunan_seed)

        durum = yeni_oyun(rol="satici", strateji="kisasa_kisas", kisilik="profesyonel", seed=bulunan_seed)
        ilk_kusur = dict(durum["gercek_kusur"])
        tur_oynat(durum, mudahale="kusur_paylas")
        guven_ilk = durum["guven"]
        self.assertEqual(durum["gercek_kusur"], ilk_kusur)
        self.assertEqual(durum["bulunan_kusur"], ilk_kusur)

        # İkinci kez şeffaf paylaşım yapılınca güven tekrar artmamalı
        tur_oynat(durum, mudahale="kusur_paylas")
        self.assertTrue(durum["seffaf_paylasildi"])
        # (İkinci turda başka olay puanları eklenebilir; doğrudan urun_incele çağrısı güveni değiştirmemeli)
        guven_once = durum["guven"]
        from main import urun_incele
        urun_incele(durum, "seffaf_paylas")
        self.assertEqual(durum["guven"], guven_once)
        self.assertGreater(guven_ilk, 50)

        durum["karar_bekliyor"] = True
        durum["bekleyen_fiyat"] = 21000
        son_karar_ver(durum, False)
        self.assertTrue(durum["bitti"])
        self.assertFalse(durum["satin_alindi"])

    # 6) 7 oyun sonunun tamamı erişilebilir ve öncelik sırası korunur.
    def test_tum_yedi_oyun_sonu_ulasilabilir(self):
        # Satın alma varsa: hidden_defect -> impatient_purchase -> perfect_bargain -> smart_shopping -> win_win
        d = yeni_oyun(seed=1)
        d["gercek_kusur"] = {"ad": "Ekran çizik", "seviye": "orta", "indirim": 0.14}
        d["bulunan_kusur"] = None
        d["satin_alindi"] = True
        d["teklif_sayisi"] = 0
        d["final_fiyat"] = d["urun"]["hedef"]
        self.assertEqual(sonuc_belirle(d), "hidden_defect")

        d["gercek_kusur"] = None
        self.assertEqual(sonuc_belirle(d), "impatient_purchase")

        d["teklif_sayisi"] = 3
        self.assertEqual(sonuc_belirle(d), "perfect_bargain")

        d["gercek_kusur"] = {"ad": "Pil zayıf", "seviye": "dusuk", "indirim": 0.12}
        d["bulunan_kusur"] = d["gercek_kusur"]
        d["final_fiyat"] = 22000
        self.assertEqual(sonuc_belirle(d), "smart_shopping")

        d["gercek_kusur"] = None
        d["bulunan_kusur"] = None
        d["final_fiyat"] = d["urun"]["hedef"] + 1500
        self.assertEqual(sonuc_belirle(d), "win_win")

        # Satın alma yoksa: negotiation_crisis -> smart_shopping -> no_agreement
        d["satin_alindi"] = False
        d["sabir"] = 0
        self.assertEqual(sonuc_belirle(d), "negotiation_crisis")

        d["sabir"] = 50
        d["cekildi"] = True
        d["bulunan_kusur"] = {"ad": "Pil zayıf", "seviye": "dusuk", "indirim": 0.12}
        self.assertEqual(sonuc_belirle(d), "smart_shopping")

        d["bulunan_kusur"] = None
        d["cekildi"] = False
        d["tur"] = d["maks_tur"]
        self.assertEqual(sonuc_belirle(d), "no_agreement")

    # 7) Kolay zorlukta satıcı indirimi zor zorluğa göre daha fazla olmalıdır.
    def test_zorluk_taviz_farki(self):
        kolay = yeni_oyun(urun_id="telefon", zorluk="kolay", kisilik="profesyonel", seed=2)
        zor = yeni_oyun(urun_id="telefon", zorluk="zor", kisilik="profesyonel", seed=2)
        k_tur = tur_oynat(kolay)
        z_tur = tur_oynat(zor)
        kolay_indirim = kolay["urun"]["baslangic"] - k_tur["satici_fiyat"]
        zor_indirim = zor["urun"]["baslangic"] - z_tur["satici_fiyat"]
        self.assertGreater(kolay_indirim, zor_indirim)


if __name__ == "__main__":
    unittest.main()
