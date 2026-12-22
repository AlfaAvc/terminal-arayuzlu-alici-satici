"""AI Pazarlık Arenası — Harici paket gerektirmeyen basit terminal arayüzü (TUI)."""

from __future__ import annotations

import argparse
import os
import re
import textwrap
from typing import Optional

from dialogue_templates import format_tl
from game_engine import GameEngine
from models import (
    BuyerStrategy,
    Difficulty,
    GameState,
    InspectionType,
    PlayerIntervention,
    PlayerRole,
    SellerPersonality,
)
from product_data import get_product_catalog

GENISLIK = 76
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
RENKLI = True

# Terminal renk kodları (ANSI)
SIFIRLA = "\033[0m"
KALIN = "\033[1m"
SOLUK = "\033[2m"
MAVI = "\033[94m"
MOR = "\033[95m"
CAMGOBEGI = "\033[96m"
YESIL = "\033[92m"
SARI = "\033[93m"
KIRMIZI = "\033[91m"

ALICI_MUDAHALELERI: list[tuple[Optional[PlayerIntervention], str]] = [
    (None, "Normal devam et (bir tur oynat)"),
    (PlayerIntervention.MORE_AGGRESSIVE, "Daha agresif pazarlık yap"),
    (PlayerIntervention.BE_PATIENT, "Sabırlı ol"),
    (PlayerIntervention.PERSUADE_SELLER, "Satıcıyı ikna etmeye çalış"),
    (PlayerIntervention.INSPECT_DETAILED, "Ürünü detaylı incele"),
    (PlayerIntervention.ACCEPT_CURRENT, "Mevcut teklifi kabul et"),
    (PlayerIntervention.WALK_AWAY, "Pazarlıktan çekil"),
]

SATICI_MUDAHALELERI: list[tuple[Optional[PlayerIntervention], str]] = [
    (None, "Normal devam et (bir tur oynat)"),
    (PlayerIntervention.SELLER_HOLD_FIRM, "Fiyatta diret (indirim yapma)"),
    (PlayerIntervention.SELLER_OFFER_CONCESSION, "İndirim teklif et"),
    (PlayerIntervention.SELLER_JUSTIFY_VALUE, "Ürün değerini savun"),
    (PlayerIntervention.SELLER_DISCLOSE_DEFECT, "Kusuru şeffafça paylaş"),
    (PlayerIntervention.SELLER_ACCEPT_OFFER, "Alıcının teklifini kabul et"),
    (PlayerIntervention.SELLER_WALK_AWAY, "Satıştan çekil"),
]

SEVIYE_ETIKETI = {"gold": "ALTIN", "silver": "GÜMÜŞ", "bronze": "BRONZ"}


def renk(metin: str, kod: str) -> str:
    """Renk modu açıksa metne ANSI renk kodu ekler."""
    if not RENKLI or not kod:
        return metin
    return f"{kod}{metin}{SIFIRLA}"


def gorunur_uzunluk(metin: str) -> int:
    """ANSI kodlarını saymadan metnin ekrandaki gerçek karakter uzunluğunu döndürür."""
    return len(ANSI_RE.sub("", metin))


def satir_sar(metin: str, maks_genislik: int) -> list[str]:
    """Uzun metni kutu içine sığacak satırlara böler."""
    satirlar: list[str] = []
    for parca in metin.split("\n"):
        if not parca.strip():
            satirlar.append("")
        else:
            satirlar.extend(textwrap.wrap(parca, width=maks_genislik) or [""])
    return satirlar


def kutu_yazdir(baslik: str, satirlar: list[str], kenar_renk: str = CAMGOBEGI) -> None:
    """Sabit genişlikli, düzgün hizalanmış Unicode çerçeveli panel çizer."""
    # İPUCU: Renk kodları karakter sayısını bozmasın diye gorunur_uzunluk() ile hizalama yapılır.
    ic = GENISLIK - 4
    if baslik:
        baslik_duz = f" {baslik} "
        kalan = max(0, (GENISLIK - 2) - len(baslik_duz) - 2)
        ust = f"┌──{baslik_duz}{'─' * kalan}┐"
    else:
        ust = f"┌{'─' * (GENISLIK - 2)}┐"
    print(renk(ust, kenar_renk))

    for ham in satirlar:
        if ham == "---":
            print(renk(f"├{'─' * (GENISLIK - 2)}┤", kenar_renk))
            continue
        if gorunur_uzunluk(ham) <= ic:
            parcalar = [ham]
        else:
            duz = ANSI_RE.sub("", ham)
            parcalar = satir_sar(duz, ic)
        for p in parcalar:
            bosluk = max(0, ic - gorunur_uzunluk(p))
            print(f"{renk('│', kenar_renk)} {p}{' ' * bosluk} {renk('│', kenar_renk)}")

    print(renk(f"└{'─' * (GENISLIK - 2)}┘", kenar_renk))


def cubuk(deger: int, en_fazla: int = 100, uzunluk: int = 18, renk_kodu: str = YESIL) -> str:
    """Sabır, güven ve bütçe için doluluk çubuğu oluşturur."""
    oran = 0.0 if en_fazla <= 0 else max(0.0, min(1.0, deger / en_fazla))
    dolu = int(round(oran * uzunluk))
    return f"{renk('█' * dolu, renk_kodu)}{renk('░' * (uzunluk - dolu), SOLUK)}"


def ekran_temizle(aktif: bool) -> None:
    if aktif:
        os.system("cls" if os.name == "nt" else "clear")


def menu_sec(baslik: str, secenekler: list[tuple[object, str]], varsayilan_idx: int = 0) -> object:
    """Çerçeveli numaralı menüden kullanıcı seçimi alır."""
    satirlar = [f"  {renk(f'[{i}]', CAMGOBEGI + KALIN)} {etiket}" for i, (_, etiket) in enumerate(secenekler, start=1)]
    kutu_yazdir(baslik, satirlar, MAVI)
    while True:
        girdi = input(renk(f"  Seçiminiz (Enter = {varsayilan_idx + 1}): ", KALIN)).strip()
        if not girdi:
            return secenekler[varsayilan_idx][0]
        if girdi.isdigit():
            idx = int(girdi) - 1
            if 0 <= idx < len(secenekler):
                return secenekler[idx][0]
        print(renk(f"  Geçersiz seçim. Lütfen 1-{len(secenekler)} arasında bir sayı girin.", KIRMIZI))


def fiyat_grafigi_satirlari(state: GameState, yukseklik: int = 7) -> list[str]:
    """Fiyat geçmişini sade Unicode/ASCII karakterlerle grafiğe döker."""
    # İPUCU: Matplotlib yerine sıfır bağımlılıkla S (Satıcı), A (Alıcı) ve * (Anlaşma) ızgaraya ölçeklenir.
    noktalar = state.price_history
    if len(noktalar) <= 1:
        return [renk("Grafik ilk teklif geldiğinde çizilecek.", SOLUK)]

    fiyatlar = [p.seller_offer for p in noktalar if p.seller_offer > 0]
    fiyatlar.extend(p.buyer_offer for p in noktalar if p.buyer_offer is not None and p.buyer_offer > 0)
    if state.product:
        fiyatlar.append(state.product.buyer_target_price)
        fiyatlar.append(state.product.seller_min_price)

    en_dusuk = min(fiyatlar)
    en_yuksek = max(fiyatlar)
    if en_yuksek == en_dusuk:
        en_yuksek += 100

    sutun_genisligi = 4
    genis = len(noktalar) * sutun_genisligi
    izgara = [[" " for _ in range(genis)] for _ in range(yukseklik)]

    def satir_bul(fiyat: int) -> int:
        oran = (fiyat - en_dusuk) / (en_yuksek - en_dusuk)
        return max(0, min(yukseklik - 1, yukseklik - 1 - int(round(oran * (yukseklik - 1)))))

    for i, pt in enumerate(noktalar):
        x = i * sutun_genisligi + 1
        s_y = satir_bul(pt.seller_offer)
        b_y = satir_bul(pt.buyer_offer) if pt.buyer_offer is not None else None
        if pt.deal_price is not None:
            izgara[satir_bul(pt.deal_price)][x] = "*"
        elif b_y is not None and b_y == s_y:
            izgara[s_y][x] = "*"
        else:
            izgara[s_y][x] = "S"
            if b_y is not None:
                izgara[b_y][x] = "A"

    satirlar: list[str] = []
    for r in range(yukseklik):
        deger = en_yuksek - (r / max(1, yukseklik - 1)) * (en_yuksek - en_dusuk)
        etiket = f"{int(round(deger)):>6,}".replace(",", ".")
        parcalar = []
        for ch in izgara[r]:
            if ch == "S":
                parcalar.append(renk("S", MOR + KALIN))
            elif ch == "A":
                parcalar.append(renk("A", MAVI + KALIN))
            elif ch == "*":
                parcalar.append(renk("*", YESIL + KALIN))
            else:
                parcalar.append(ch)
        satirlar.append(f"{renk(etiket, SOLUK)} │ {''.join(parcalar)}")

    alt_eksen = "       └" + "─" * (genis + 1)
    tur_etiket = "         " + "".join(f"{pt.round_number:<{sutun_genisligi}}" for pt in noktalar)
    satirlar.append(renk(alt_eksen, SOLUK))
    satirlar.append(renk(tur_etiket, SOLUK))
    satirlar.append(
        f"  {renk('S', MOR + KALIN)} Satıcı Fiyatı   "
        f"{renk('A', MAVI + KALIN)} Alıcı Teklifi   "
        f"{renk('*', YESIL + KALIN)} Anlaşma"
    )
    return satirlar


def durum_paneli(state: GameState) -> None:
    """Üst özet durum panelini (ürün, rol, bütçe/sabır/güven ve fiyat grafiği) çizer."""
    urun = state.product
    rol_yazi = "Satıcı" if state.player_role == PlayerRole.SELLER else "Alıcı"
    kusur_yazi = (
        ", ".join(d.name for d in state.detected_defects)
        if state.detected_defects
        else ("Kusursuz doğrulandı" if state.inspection_status == InspectionType.DETAILED else "Tespit edilen yok")
    )

    sabir_renk = YESIL if state.buyer_patience >= 55 else (SARI if state.buyer_patience >= 30 else KIRMIZI)
    guven_renk = YESIL if state.seller_trust >= 60 else (SARI if state.seller_trust >= 35 else KIRMIZI)
    fiyat_satiri = f"Alıcı: {format_tl(state.buyer_offer)}   |   Satıcı: {format_tl(state.seller_offer)}"
    if state.player_role == PlayerRole.SELLER and urun:
        fiyat_satiri += f"   |   Taban: {format_tl(urun.seller_min_price)}"

    satirlar = [
        f"Ürün: {renk(urun.name if urun else '-', KALIN)}  |  Rol: {renk(rol_yazi, CAMGOBEGI + KALIN)}  |  Tur: {renk(f'{state.negotiation_round}/{state.max_rounds}', KALIN)}",
        f"Zorluk: {state.difficulty.display_name}  |  Alıcı: {state.selected_strategy.display_name}  |  Satıcı: {state.seller_personality.display_name}",
        f"{fiyat_satiri}",
        f"İnceleme: {state.inspection_status.display_name}  |  Kusur: {kusur_yazi}",
        "---",
        f"Sabır : {cubuk(state.buyer_patience, 100, 18, sabir_renk)} {state.buyer_patience:>3}/100",
        f"Güven : {cubuk(state.seller_trust, 100, 18, guven_renk)} {state.seller_trust:>3}/100",
        f"Bütçe : {cubuk(state.buyer_budget, state.initial_budget, 18, MAVI)} {format_tl(state.buyer_budget)}",
        "---",
        *fiyat_grafigi_satirlari(state),
    ]
    kutu_yazdir("AI PAZARLIK ARENASI — CANLI DURUM", satirlar, CAMGOBEGI)


def son_tur_kartlarini_yazdir(state: GameState) -> None:
    """Son turun mesajlarını ve gerekçelerini renkli konuşma kutularında gösterir."""
    if not state.chat_log:
        return
    son_tur = state.negotiation_round
    mesajlar = [m for m in state.chat_log if m.round_number == son_tur]
    for m in mesajlar:
        if m.sender == "buyer":
            renk_k = MAVI
        elif m.sender == "seller":
            renk_k = MOR
        elif m.sender == "player":
            renk_k = SARI
        else:
            renk_k = YESIL if m.badge in ("KARAR BEKLENİYOR", "DETAYLI İNCELEME") else CAMGOBEGI

        fiyat_ek = f" — {format_tl(m.price)}" if m.price is not None else ""
        baslik = f"Tur {m.round_number} • {m.sender_title} [{m.badge}]{fiyat_ek}"
        icerik = [m.text]
        if m.reason:
            icerik.append(f"Gerekçe: {m.reason}")
        kutu_yazdir(baslik, icerik, renk_k)


def sonuc_paneli(state: GameState) -> None:
    """Oyun sonu analiz kartını, başarımları ve öneriyi çizer."""
    a = state.analysis
    if a is None:
        return
    is_seller = state.player_role == PlayerRole.SELLER
    urun = state.product
    kenar = YESIL if state.purchased else (KIRMIZI if a.ending_type.value == "negotiation_crisis" else SARI)

    satirlar = [
        renk(f"{a.ending_title}  ({a.ending_type.value})", kenar + KALIN),
        a.ending_description,
        "---",
        f"Rol               : {'Satıcı' if is_seller else 'Alıcı'}",
        f"Başlangıç Fiyatı  : {format_tl(a.initial_price)}",
        f"Son Fiyat         : {format_tl(a.final_price)}",
    ]
    if is_seller and urun is not None:
        kar = (a.final_price - urun.seller_min_price) if (state.purchased and a.final_price is not None) else 0
        satirlar.append(f"Satıcı Taban      : {format_tl(urun.seller_min_price)}")
        satirlar.append(f"Taban Üstü Kâr    : {format_tl(kar)}")
    else:
        satirlar.append(f"Toplam Tasarruf   : {format_tl(a.total_savings)} (%{a.savings_percentage:.2f})")
        satirlar.append(f"Kalan Bütçe       : {format_tl(a.remaining_budget)}")

    satirlar.extend([
        f"Sabır / Güven     : {a.final_patience}/100  |  {a.final_trust}/100",
        f"Tur Sayısı        : {a.rounds_played}/{a.max_rounds}",
        f"Performans Puanı  : {cubuk(a.performance_score, 100, 18, kenar)} {a.performance_score}/100",
        f"Kazanılan Unvan   : {renk(a.earned_title, MOR + KALIN)}",
        f"İnceleme Özeti    : {a.inspection_summary}",
        "---",
    ])

    if a.achievements:
        rozetler = ", ".join(f"[{SEVIYE_ETIKETI.get(b.tier, b.tier.upper())}] {b.title}" for b in a.achievements)
        satirlar.append(f"Başarımlar ({len(a.achievements)}): {rozetler}")
    else:
        satirlar.append("Başarımlar        : Bu oturumda rozet kazanılmadı.")

    satirlar.extend([
        "---",
        f"En İyi Karar      : {a.best_decision}",
        f"En Büyük Hata     : {a.biggest_mistake}",
        f"Strateji Önerisi  : {a.strategy_recommendation}",
    ])
    kutu_yazdir("OYUN SONU ANALİZ RAPORU", satirlar, kenar)


def kurulum_menusu(varsayilan_seed: Optional[int], temizle: bool) -> dict[str, object]:
    """Oyun öncesi rol, ürün, zorluk, strateji, kişilik ve inceleme seçimleri."""
    ekran_temizle(temizle)
    kutu_yazdir(
        "HOŞ GELDİNİZ",
        [
            renk("AI PAZARLIK ARENASI — TERMİNAL ARAYÜZÜ", KALIN + CAMGOBEGI),
            "Kural tabanlı iki ajanın canlı pazarlık simülasyonu (API gerekmez).",
            "Rolünü seç, strateji belirle ve her turda pazarlığa yön ver!",
        ],
        MOR,
    )

    rol = menu_sec("1. Rolünüzü Seçin", [(PlayerRole.BUYER, "Alıcı (en uygun fiyata al)"), (PlayerRole.SELLER, "Satıcı (taban üstünde en yüksek fiyata sat)")])
    katalog = get_product_catalog()
    urun = menu_sec(
        "2. Ürün Seçin",
        [(p.id, f"{p.name}  —  Açılış: {format_tl(p.initial_price)} | Hedef: {format_tl(p.buyer_target_price)}") for p in katalog],
    )
    zorluk = menu_sec("3. Zorluk Seviyesi", [(d, f"{d.display_name}") for d in Difficulty], varsayilan_idx=1)
    stratejiler = [s for s in BuyerStrategy if s != BuyerStrategy.WALK_AWAY]
    strateji = menu_sec("4. Alıcı Ajan Stratejisi", [(s, s.display_name) for s in stratejiler], varsayilan_idx=4 if rol == PlayerRole.SELLER else 1)
    kisilik = menu_sec("5. Satıcı Kişiliği", [(None, "Rastgele (seed ile seç)")] + [(p, p.display_name) for p in SellerPersonality], varsayilan_idx=0)
    inceleme = menu_sec("6. Başlangıç Ürün İncelemesi", [(i, i.display_name) for i in InspectionType], varsayilan_idx=2)

    return {
        "player_role": rol,
        "product_id": urun,
        "difficulty": zorluk,
        "buyer_strategy": strateji,
        "seller_personality": kisilik,
        "inspection_type": inceleme,
        "seed": varsayilan_seed,
    }


def oyunu_oynat(engine: GameEngine, *, otomatik: bool = False, temizle: bool = True) -> None:
    """Ana terminal oyun döngüsü."""
    while not engine.state.game_over:
        if not otomatik:
            ekran_temizle(temizle)
        durum_paneli(engine.state)
        son_tur_kartlarini_yazdir(engine.state)

        # Konuşma sonu Ürünü Al/Alma veya Ürünü Sat/Vazgeç kararı
        if engine.state.awaiting_purchase_decision and engine.state.pending_purchase_price is not None:
            fiyat_yazi = format_tl(engine.state.pending_purchase_price)
            is_seller = engine.state.player_role == PlayerRole.SELLER
            soru = (
                f"Alıcının son teklifi {fiyat_yazi}. Ürünü satmak istiyor musunuz?"
                if is_seller
                else f"Masadaki son fiyat {fiyat_yazi}. Ürünü satın almak istiyor musunuz?"
            )
            if otomatik:
                print(renk(f"\n  [Otomatik Son Karar] {fiyat_yazi} onaylandı.", YESIL + KALIN))
                engine.resolve_purchase_decision(True)
            else:
                kutu_yazdir("SON KARAR", [soru, f"  [e] {'Ürünü Sat' if is_seller else 'Ürünü Al'}   |   [h] {'Satıştan Vazgeç' if is_seller else 'Ürünü Alma'}"], SARI)
                cevap = input(renk("  Kararınız (e/h): ", KALIN)).strip().lower()
                engine.resolve_purchase_decision(cevap in ("e", "evet", "y", "yes"))
            break

        mudahale: Optional[PlayerIntervention] = None
        if not otomatik:
            menu = SATICI_MUDAHALELERI if engine.state.player_role == PlayerRole.SELLER else ALICI_MUDAHALELERI
            mudahale = menu_sec(
                "Sıradaki Hamle / Müdahale",
                [(iv, yazi) for iv, yazi in menu],
                varsayilan_idx=0,
            )  # type: ignore[assignment]

        if engine.step_round(intervention=mudahale) is None:
            break

    if not otomatik:
        ekran_temizle(temizle)
    durum_paneli(engine.state)
    son_tur_kartlarini_yazdir(engine.state)
    sonuc_paneli(engine.state)


def build_parser() -> argparse.ArgumentParser:
    katalog_idler = [p.id for p in get_product_catalog()]
    parser = argparse.ArgumentParser(description="AI Pazarlık Arenası — Basit Terminal Arayüzü (TUI)")
    parser.add_argument("--oto", action="store_true", help="Otomatik demo çalıştırır.")
    parser.add_argument("--renksiz", action="store_true", help="ANSI renklerini kapatır.")
    parser.add_argument("--temizleme", action="store_true", help="Her turda ekranı temizlemez.")
    parser.add_argument("--rol", choices=[r.value for r in PlayerRole], default=PlayerRole.BUYER.value)
    parser.add_argument("--urun", choices=katalog_idler, default="smartphone_pro14")
    parser.add_argument("--zorluk", choices=[d.value for d in Difficulty], default=Difficulty.MEDIUM.value)
    parser.add_argument("--inceleme", choices=[i.value for i in InspectionType], default=InspectionType.DETAILED.value)
    parser.add_argument("--strateji", choices=[s.value for s in BuyerStrategy if s != BuyerStrategy.WALK_AWAY], default=BuyerStrategy.BALANCED.value)
    parser.add_argument("--kisilik", choices=[p.value for p in SellerPersonality], default=None)
    parser.add_argument("--seed", type=int, default=42)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    global RENKLI
    if os.name == "nt":
        os.system("")  # Windows Terminal / PowerShell'de ANSI renklerini etkinleştir

    args = build_parser().parse_args(argv)
    RENKLI = not args.renksiz
    temizle = (not args.temizleme) and (not args.oto)

    if args.oto:
        engine = GameEngine(
            product_id=args.urun,
            difficulty=Difficulty(args.zorluk),
            inspection_type=InspectionType(args.inceleme),
            seller_personality=SellerPersonality(args.kisilik) if args.kisilik else None,
            buyer_strategy=BuyerStrategy(args.strateji),
            seed=args.seed,
            require_purchase_confirmation=True,
            player_role=PlayerRole(args.rol),
        )
        oyunu_oynat(engine, otomatik=True, temizle=False)
        return 0

    while True:
        ayar = kurulum_menusu(args.seed, temizle=temizle)
        engine = GameEngine(require_purchase_confirmation=True, **ayar)  # type: ignore[arg-type]
        oyunu_oynat(engine, otomatik=False, temizle=temizle)
        tekrar = input(renk("\n  Yeni bir pazarlık başlatmak ister misiniz? (e/h): ", KALIN)).strip().lower()
        if tekrar not in ("e", "evet", "y", "yes"):
            print(renk("  AI Pazarlık Arenası kapatılıyor. İyi günler!\n", CAMGOBEGI))
            break
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
