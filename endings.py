"""7 oyun sonunu öncelik sırasıyla belirleyen modül."""

from __future__ import annotations

from typing import Optional

from models import DefectSeverity, EndingType, GameState

_ENDING_METADATA: dict[EndingType, dict[str, str]] = {
    EndingType.PERFECT_BARGAIN: {
        "title": "Mükemmel Pazarlık",
        "subtitle": "Kusursuz ürün, hedef fiyatın altında kapanış",
        "description": "Ürünün kusursuz olduğunu doğrulayıp satıcıyla dengeli bir pazarlık yürüterek hedef fiyatında veya daha altında harika bir anlaşmaya ulaştın.",
        "color": "#10B981",
        "badge": "USTA PAZARLIKÇI",
    },
    EndingType.WIN_WIN: {
        "title": "Kazan-Kazan Anlaşması",
        "subtitle": "İki taraf için de makul ve sürdürülebilir uzlaşı",
        "description": "Karşılıklı güveni koruyarak hem satıcının taban sınırına saygı duyan hem de bütçeni koruyan dengeli bir fiyat üzerinde el sıkıştınız.",
        "color": "#3B82F6",
        "badge": "KAZAN-KAZAN",
    },
    EndingType.IMPATIENT_PURCHASE: {
        "title": "Sabırsız Satın Alma",
        "subtitle": "Hiç karşı teklif vermeden hızlı kapanış",
        "description": "Pazarlık masasında tek bir fiyat teklifi bile sunmadan satıcının ilk veya mevcut fiyatını hemen kabul ederek önemli indirim fırsatını kaçırdın.",
        "color": "#F59E0B",
        "badge": "ACELE KARAR",
    },
    EndingType.HIDDEN_DEFECT: {
        "title": "Gizli Kusur Tuzağı",
        "subtitle": "Tespit edilmemiş arızalı ürün satın alındı",
        "description": "Ürünü yeterli derinlikte incelemeden satın aldın ve teslimat sonrası önceden fark edilmemiş gerçek bir donanım/kozmetik kusur ortaya çıktı.",
        "color": "#EF4444",
        "badge": "GİZLİ KUSUR",
    },
    EndingType.NEGOTIATION_CRISIS: {
        "title": "Pazarlık Krizi",
        "subtitle": "Alıcı sabrı tükendi ve görüşme çöktü",
        "description": "Uzayan gerilim, sert çıkışlar veya sonuçsuz turlar alıcının sabrını sıfıra indirdi; pazarlık masası anlaşma sağlanamadan dağıldı.",
        "color": "#DC2626",
        "badge": "PAZARLIK KRİZİ",
    },
    EndingType.NO_AGREEMENT: {
        "title": "Anlaşma Sağlanamadı",
        "subtitle": "Taraflar ortak fiyatta buluşamadan masa kapandı",
        "description": "Tur limiti doldu ya da taraflardan biri masadan kalkmayı seçti; bütçe korunsa da bu turda satın alma gerçekleşmedi.",
        "color": "#64748B",
        "badge": "ANLAŞMA YOK",
    },
    EndingType.SMART_SHOPPING: {
        "title": "Akıllı Alışveriş",
        "subtitle": "Kusur kanıtına dayalı bilinçli hamle",
        "description": "Üründeki gerçek kusuru başarıyla tespit ettin; ya kusura uygun adil indirimli fiyattan aldın ya da aşırı yüksek fiyat karşısında masadan akıllıca kalktın.",
        "color": "#14B8A6",
        "badge": "AKILLI SEÇİM",
    },
}


class EndingManager:
    """Her oyunun çakışmadan tek bir sonuçla bitmesini sağlar."""

    def evaluate(self, state: GameState) -> Optional[EndingType]:
        product = state.product
        init_price = state.initial_price or (product.initial_price if product else 0)

        # 1) Satın alma gerçekleştiyse öncelik sırası
        # İPUCU: Sıra kritik! Gizli kusurlu ürün ucuza alınsa bile önce HIDDEN_DEFECT döner.
        if state.purchased:
            final_price = state.final_price if state.final_price is not None else (state.current_price or state.seller_offer)
            actual = product.actual_defect if product else None
            detected = actual is not None and any(d.code == actual.code for d in state.detected_defects)

            if actual is not None and not detected:
                return EndingType.HIDDEN_DEFECT
            if state.buyer_offers_count == 0:
                return EndingType.IMPATIENT_PURCHASE
            if product and actual is None and final_price <= product.buyer_target_price:
                return EndingType.PERFECT_BARGAIN
            if product and actual is not None and detected:
                if final_price <= int(round(init_price * (1.0 - actual.fair_discount_ratio))):
                    return EndingType.SMART_SHOPPING
            return EndingType.WIN_WIN

        # 2) Satın alma gerçekleşmediyse öncelik sırası
        # İPUCU: Sabır 0 ise kriz; kusur tespit edip bilerek çekildiyse SMART_SHOPPING; aksi halde NO_AGREEMENT.
        if state.buyer_patience <= 0:
            return EndingType.NEGOTIATION_CRISIS
        if state.walked_away and state.detected_defects:
            max_disc = max(d.fair_discount_ratio for d in state.detected_defects)
            fair_ceiling = int(round(init_price * (1.0 - max_disc)))
            serious = any(d.severity in (DefectSeverity.MEDIUM, DefectSeverity.HIGH) for d in state.detected_defects)
            if serious or state.seller_offer > fair_ceiling:
                return EndingType.SMART_SHOPPING
        if state.negotiation_round >= state.max_rounds or state.walked_away or state.seller_walked_away:
            return EndingType.NO_AGREEMENT
        return None

    def get_ending_metadata(self, ending: EndingType) -> dict[str, str]:
        if ending not in _ENDING_METADATA:
            raise ValueError(f"Bilinmeyen sonlanma türü: {ending!r}")
        return dict(_ENDING_METADATA[ending])
