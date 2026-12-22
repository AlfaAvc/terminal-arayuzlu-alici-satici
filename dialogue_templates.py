"""Türkçe pazarlık diyalogları ve karar gerekçesi şablonları."""

from __future__ import annotations

import random
from typing import Optional, Sequence

from models import (
    AgentAction,
    BuyerStrategy,
    Defect,
    DefectSeverity,
    PlayerIntervention,
    SellerPersonality,
)


def format_tl(amount: Optional[int]) -> str:
    """Tutarı '21.500 TL' biçiminde formatlar."""
    return "-" if amount is None else f"{amount:,}".replace(",", ".") + " TL"


def _pick(rng: random.Random, options: Sequence[str]) -> str:
    return options[0] if len(options) == 1 else options[rng.randrange(len(options))]


def _defects_text(defects: Sequence[Defect]) -> str:
    return ", ".join(f"{d.name} ({d.severity.display_name.lower()} seviye)" for d in defects)


def _severity_label(defects: Sequence[Defect]) -> str:
    sevs = {d.severity for d in defects}
    if DefectSeverity.HIGH in sevs:
        return "yüksek"
    if DefectSeverity.MEDIUM in sevs:
        return "orta"
    return "düşük" if defects else "yok"


_TFT_LABELS = {
    "opening": "Yapıcı Açılış",
    "cooperative": "Yapıcı Karşılık",
    "firm": "Sert Karşılık",
    "balanced": "Orantılı Karşılık",
}


def render_buyer_dialogue(
    action: AgentAction,
    strategy: BuyerStrategy | str,
    *,
    product_name: str = "ürün",
    round_number: int = 1,
    max_rounds: int = 10,
    price: Optional[int] = None,
    target_price: Optional[int] = None,
    effective_target: Optional[int] = None,
    seller_price: Optional[int] = None,
    buyer_budget: Optional[int] = None,
    detected_defects: Sequence[Defect] = (),
    seller_trust: int = 50,
    buyer_patience: int = 100,
    seller_personality: Optional[SellerPersonality] = None,
    player_intervention: Optional[PlayerIntervention] = None,
    fair_defect_ceiling: Optional[int] = None,
    at_budget_limit: bool = False,
    defect_walkaway: bool = False,
    patience_walkaway: bool = False,
    tft_mode: str = "",
    rng: Optional[random.Random] = None,
    seed: Optional[int] = None,
    extra_note: str = "",
) -> tuple[str, str]:
    """Alıcı için Türkçe sohbet mesajı ve gerekçe üretir."""
    active_rng = rng or random.Random(seed if seed is not None else round_number)
    try:
        strat = strategy if isinstance(strategy, BuyerStrategy) else BuyerStrategy(strategy)
    except ValueError:
        strat = BuyerStrategy.BALANCED

    p_str, s_str = format_tl(price), format_tl(seller_price)
    eff_t = effective_target if effective_target is not None else target_price
    eff_str, b_str = format_tl(eff_t), format_tl(buyer_budget)
    d_text = _defects_text(detected_defects)

    # 1) Mesaj seçimi
    if action == AgentAction.WALK_AWAY:
        if defect_walkaway and d_text:
            msg = _pick(active_rng, (
                f"{product_name} üzerinde {d_text} tespit edildi ancak {s_str} bu durumu yansıtmıyor. Risk almadan çekiliyorum.",
                f"Tespit edilen {d_text} kusuruna rağmen fiyatınız makul seviyeye inmedi. Görüşmeyi sonlandırıyorum.",
            ))
        elif patience_walkaway or buyer_patience <= 25:
            msg = _pick(active_rng, (
                f"Uzun süredir ortak noktaya gelemedik ve sabrım tükendi. {s_str} seviyesinden devam edemem, ayrılıyorum.",
                "Görüşme çok uzadı ancak beklediğim esnekliği göremedim. Pazarlıktan çekiliyorum, iyi günler.",
            ))
        else:
            msg = _pick(active_rng, (
                f"{product_name} için bu koşullar bütçem ve hedefimle örtüşmüyor. Şimdilik pazarlıktan çekiliyorum.",
                "Fiyat beklentimin üzerinde kaldı, anlaşamayacağımız görülüyor. İyi günler dilerim.",
            ))
    elif action == AgentAction.ACCEPT:
        if player_intervention == PlayerIntervention.ACCEPT_CURRENT:
            msg = f"Tamamdır, {p_str} üzerinden mevcut teklifinizi kabul ediyorum. Hayırlı olsun!"
        elif detected_defects:
            msg = f"Tespit edilen {d_text} durumunu dengeleyen {p_str} adil görünüyor. Teklifinizi kabul ediyorum!"
        else:
            accept_msgs = {
                BuyerStrategy.AGGRESSIVE: f"Sonunda mantıklı bir fiyata geldik. {p_str} üzerinden el sıkışalım!",
                BuyerStrategy.PATIENT: f"Sabırlı görüşmemizin sonunda doğru noktada buluştuk. {p_str} benim için tamam.",
                BuyerStrategy.PERSUASIVE: f"Yapıcı yaklaşımınız için teşekkürler. {p_str} üzerinden anlaştık!",
                BuyerStrategy.TIT_FOR_TAT: f"Yapıcı tutumunuza aynı şekilde karşılık veriyorum; {p_str} üzerinden anlaştık!",
            }
            msg = accept_msgs.get(strat, f"Ortak noktada buluştuk! {p_str} teklifinizi kabul ediyorum.")
    elif action == AgentAction.PERSUADE:
        if strat == BuyerStrategy.TIT_FOR_TAT:
            base = _pick(active_rng, (
                f"Yaptığınız makul indirimi takdir ediyorum; aynı yapıcı tavırla teklifimi {p_str} seviyesine çıkardım.",
                f"İndirim adımınıza olumlu karşılık veriyorum; {p_str} teklif ediyorum.",
            ))
        elif round_number == 1:
            base = f"Merhaba, {product_name} ile ilgileniyorum. Hızlı teslimat için {p_str} teklifimi değerlendirmenizi rica ederim."
        elif seller_trust >= 65:
            base = f"Aramızdaki yapıcı iletişime güvenerek {p_str} öneriyorum, gelin burada anlaşalım."
        else:
            base = f"Piyasa koşullarını düşünürsek {p_str} dengeli bir rakam. Gelin bu seviyede uzlaşalım."
        extras = []
        if d_text:
            extras.append(f"Özellikle tespit edilen {d_text} masrafını da hesaba katınca bu rakam daha gerçekçi kalıyor.")
        if at_budget_limit:
            extras.append(f"Ayrıca bütçemin son sınırı olan {p_str} noktasına kadar esnedim.")
        msg = " ".join([base, *extras])
    else:
        is_open = action == AgentAction.MAKE_OFFER
        if strat == BuyerStrategy.AGGRESSIVE:
            base = f"İstenen {s_str} piyasanın üzerinde. Açılış teklifim net {p_str}." if is_open else f"Başka ilanları da takip ediyorum, {s_str} yüksek. En fazla {p_str} verebilirim."
        elif strat == BuyerStrategy.PATIENT:
            base = f"Merhaba, acelem yok ama {product_name} ilgimi çekti. Açılışım {p_str}." if is_open else f"Acelemiz yok, adım adım ilerleyelim. Teklifim {p_str}."
        elif strat == BuyerStrategy.TIT_FOR_TAT:
            tft_msgs = {
                "opening": f"Merhaba, {product_name} için yapıcı bir başlangıç yapıyorum: {p_str}. Yaklaşımınıza göre karşılık vereceğim.",
                "firm": f"Önceki turda fiyatta esneklik göstermediğiniz için sert çizgiye geçiyorum; en fazla {p_str} verebilirim.",
                "cooperative": f"İndirim adımınıza olumlu karşılık veriyorum; ortak noktaya yaklaşmak için {p_str} teklif ediyorum.",
            }
            base = tft_msgs.get(tft_mode, f"Önceki hamlenize orantılı bir adımla karşılık veriyorum; güncel teklifim {p_str}.")
        else:
            base = f"Merhaba, {product_name} için makul bir başlangıç yapmak istiyorum. İlk teklifim {p_str}." if is_open else f"Orta yolu bulmak adına teklifimi {p_str} seviyesine yükselttim."
        extras = []
        if d_text:
            extras.append(f"Ancak tespit edilen {d_text} kusuru nedeniyle fiyatı buna göre düşmek durumundayım.")
        if at_budget_limit:
            extras.append(f"Bütçe sınırım tam olarak {p_str}; üzerine çıkamam.")
        elif buyer_patience <= 30 and round_number >= 2:
            extras.append("Süre uzuyor, lütfen son kararı netleştirelim.")
        msg = " ".join([base, *extras])

    # 2) Analitik gerekçe
    parts = [f"Tur {round_number}/{max_rounds}", f"Strateji: {strat.display_name}", f"Sabır: {buyer_patience}/100", f"Güven: {seller_trust}/100"]
    if strat == BuyerStrategy.TIT_FOR_TAT and tft_mode:
        parts.append(f"Kısasa Kısas Modu: {_TFT_LABELS.get(tft_mode, tft_mode)}")
    if seller_personality:
        parts.append(f"Satıcı Kişiliği: {seller_personality.display_name}")
    if player_intervention:
        parts.append(f"Müdahale: {player_intervention.display_name}")
    if detected_defects:
        c_info = f", kusur tavanı {format_tl(fair_defect_ceiling)}" if fair_defect_ceiling is not None else ""
        parts.append(f"Kusur Etkisi ({_severity_label(detected_defects)}): etkin hedef {eff_str}{c_info}")
    elif eff_t is not None:
        parts.append(f"Etkin Hedef: {eff_str}")
    if buyer_budget is not None:
        parts.append(f"Bütçe Limiti: {b_str}")
    if extra_note:
        parts.append(extra_note)

    if action == AgentAction.WALK_AWAY:
        summary = "Kusur tavanı aşıldığı için çekilindi." if defect_walkaway else ("Sabır kritik eşiğin altında olduğu için çekilindi." if patience_walkaway else "Pazarlıktan çekilme kararı verildi.")
    elif action == AgentAction.ACCEPT:
        summary = f"Satıcı teklifi ({p_str}) bütçe limiti ({b_str}) içinde ve kabul kriterini karşıladı."
    elif at_budget_limit:
        summary = f"Satıcı fiyatı ({s_str}) bütçeyi ({b_str}) aştığı için azami bütçe ({p_str}) teklif edildi."
    elif action == AgentAction.PERSUADE:
        summary = f"İkna odaklı yaklaşımla bütçe içinde {p_str} teklifi sunuldu."
    else:
        summary = f"{strat.display_name} stratejisiyle {s_str} fiyatına karşı {p_str} teklif hesaplandı."

    return msg, f"{' | '.join(parts)} — {summary}"


def render_seller_dialogue(
    action: AgentAction,
    personality: SellerPersonality | str,
    *,
    product_name: str = "ürün",
    round_number: int = 1,
    max_rounds: int = 10,
    price: Optional[int] = None,
    min_price: Optional[int] = None,
    buyer_offer: Optional[int] = None,
    current_seller_offer: Optional[int] = None,
    buyer_budget: Optional[int] = None,
    detected_defects: Sequence[Defect] = (),
    seller_trust: int = 50,
    persuasion_active: bool = False,
    product_condition: str = "",
    lowball: bool = False,
    buyer_walked_away: bool = False,
    at_min_price: bool = False,
    cunning_mode: str = "",
    seller_intervention: Optional[PlayerIntervention] = None,
    rng: Optional[random.Random] = None,
    seed: Optional[int] = None,
    extra_note: str = "",
) -> tuple[str, str]:
    """Satıcı için Türkçe sohbet mesajı ve gerekçe üretir."""
    active_rng = rng or random.Random(seed if seed is not None else round_number)
    try:
        pers = personality if isinstance(personality, SellerPersonality) else SellerPersonality(personality)
    except ValueError:
        pers = SellerPersonality.PROFESSIONAL

    p_str, b_str, c_str = format_tl(price), format_tl(buyer_offer), format_tl(current_seller_offer)
    d_text = _defects_text(detected_defects)

    # 1) Mesaj seçimi
    if action == AgentAction.WALK_AWAY:
        msg = "Bu şartlarda satış yapmam mümkün değil, masadan çekiliyorum. İyi günler."
    elif action == AgentAction.ACCEPT:
        if seller_intervention == PlayerIntervention.SELLER_ACCEPT_OFFER:
            msg = f"Teklifiniz benim için uygun; {p_str} üzerinden satışı onaylıyorum, hayırlı olsun!"
        else:
            accept_msgs = {
                SellerPersonality.STUBBORN: f"Kolay kolay inmezdim ama {p_str} teklifinizi kabul ediyorum. Hayırlı olsun.",
                SellerPersonality.HELPFUL: f"Sizi geri çevirmek istemem, {p_str} ile seve seve anlaşalım!",
                SellerPersonality.CUNNING: f"Sıkı pazarlık ettiniz; hızlı kapanış hatırına {p_str} kabul ediyorum.",
            }
            msg = accept_msgs.get(pers, f"{product_name} için {p_str} değerleme aralığıma uygun. Satışı onaylıyorum.")
    elif action == AgentAction.REJECT:
        if buyer_walked_away:
            msg = f"Görüşme için teşekkürler, {p_str} altındaki satış mümkün değildi. İyi günler."
        elif seller_intervention == PlayerIntervention.SELLER_HOLD_FIRM:
            msg = f"Ürünün kondisyonu ve piyasa değeri ortada; {p_str} fiyatımı kararlılıkla koruyorum."
        elif seller_intervention == PlayerIntervention.SELLER_JUSTIFY_VALUE:
            msg = f"Ürünün donanımı ve piyasa emsallerine göre {p_str} oldukça adil bir değer."
        elif seller_intervention == PlayerIntervention.SELLER_DISCLOSE_DEFECT:
            msg = f"Şeffaf ilerlemek isterim; cihazın durumunu paylaştım ve {p_str} seviyesini koruyorum."
        elif lowball:
            msg = f"{b_str} piyasa gerçeklerinin çok altında kalıyor, bu teklifi reddetmek zorundayım. Fiyatım {p_str}."
        elif at_min_price:
            msg = f"{p_str} benim için mutlak maliyet sınırı; bunun altına inemem."
        else:
            msg = f"{b_str} teklifinizi kabul edemiyorum, şimdilik {p_str} fiyatımı koruyorum."
    else:
        if seller_intervention == PlayerIntervention.SELLER_OFFER_CONCESSION:
            base = f"Orta yolu bulmak adına sizin için anlamlı bir indirim yaptım; yeni fiyatım {p_str}."
        elif seller_intervention == PlayerIntervention.SELLER_JUSTIFY_VALUE:
            base = f"Ürünün donanımı, temizliği ve emsallerine göre {p_str} hak edilen seviye."
        elif seller_intervention == PlayerIntervention.SELLER_DISCLOSE_DEFECT:
            base = f"Şeffaf ilerlemek isterim; her detayı paylaştım, buna göre dürüst fiyatım {p_str}."
        elif pers == SellerPersonality.STUBBORN:
            base = f"{product_name} sağlam bir ürün, kolay düşmem ama sizin için {p_str} diyebilirim."
        elif pers == SellerPersonality.HELPFUL:
            base = f"Orta yolu bulmak adına fiyatı {p_str} seviyesine çekiyorum, nasıl olur?"
        elif pers == SellerPersonality.CUNNING:
            base = f"İndirim yapacak yerim dar; küçük bir adımla {p_str} sunuyorum." if cunning_mode == "firm" else f"Bugün satışı kapatmak adına güçlü indirim yaptım: {p_str}."
        else:
            base = f"Ürünün durumu ve piyasa verileri ışığında fiyatı {p_str} olarak güncelliyorum."
        extras = []
        if d_text:
            extras.append(f"Belirttiğiniz {d_text} durumunu fiyata yansıttım." if pers in (SellerPersonality.HELPFUL, SellerPersonality.PROFESSIONAL) else f"{d_text} detayını dikkate alarak küçük bir pay düştüm.")
        if persuasion_active and pers in (SellerPersonality.HELPFUL, SellerPersonality.PROFESSIONAL):
            extras.append("Yapıcı yaklaşımınız fiyat esnekliğime olumlu yansıdı.")
        if seller_trust <= 30 and not persuasion_active:
            extras.append("Karşılıklı güveni korumak için şimdilik temkinli ilerliyorum.")
        elif seller_trust >= 75 and pers != SellerPersonality.STUBBORN:
            extras.append("Size güvendiğim için elimden gelen kolaylığı gösteriyorum.")
        msg = " ".join([base, *extras])

    # 2) Analitik gerekçe
    parts = [f"Tur {round_number}/{max_rounds}", f"Kişilik: {pers.display_name}", f"Güven: {seller_trust}/100"]
    if seller_intervention:
        parts.append(f"Satıcı Müdahalesi: {seller_intervention.display_name}")
    if product_condition:
        parts.append(f"Kondisyon: {product_condition}")
    if persuasion_active:
        parts.append("İkna Etkisi: Aktif")
    if detected_defects:
        parts.append(f"Tespit Edilen Kusur: {d_text}")
    if pers == SellerPersonality.CUNNING and buyer_budget is not None and cunning_mode:
        note = "sıkı tutuldu" if cunning_mode == "firm" else "hızlandırıldı"
        parts.append(f"Kurnaz Analizi: Alıcı bütçesi ({format_tl(buyer_budget)}) nedeniyle indirim {note}")
    if extra_note:
        parts.append(extra_note)

    margin = f" (alt sınırın %{((price - min_price) / min_price) * 100.0:.1f} üzerinde)" if (min_price and price is not None) else ""
    if action == AgentAction.WALK_AWAY:
        summary = "Oyuncu (Satıcı) müdahalesiyle satıştan vazgeçildi."
    elif action == AgentAction.ACCEPT:
        summary = f"Alıcı teklifi ({b_str}) alt sınırı karşıladığı için kabul edildi{margin}."
    elif action == AgentAction.REJECT:
        summary = f"Alıcı çekildiği için {c_str} ile reddedildi." if buyer_walked_away else (f"Aşırı düşük teklif ({b_str}) reddedildi; {c_str} korundu." if lowball else f"Taban fiyat korunarak {b_str} reddedildi; fiyat {p_str}.")
    else:
        summary = f"{c_str} seviyesinden {p_str} karşı teklifine inildi{margin}."

    return msg, f"{' | '.join(parts)} — {summary}"
