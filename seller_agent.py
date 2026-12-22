"""Satıcı (Seller) yapay zekâ karar ajanı."""

from __future__ import annotations

import random
from typing import Any, Optional

from dialogue_templates import render_seller_dialogue
from models import (
    AgentAction,
    AgentDecision,
    BuyerStrategy,
    DIFFICULTY_PROFILES,
    PlayerIntervention,
    SellerObservation,
    SellerPersonality,
)

# Kişilik katsayıları (ikna etkisi, kusur indirimi etkisi)
_PERSUASION_SCALE = {
    SellerPersonality.STUBBORN: 0.50,
    SellerPersonality.HELPFUL: 1.65,
    SellerPersonality.CUNNING: 0.70,
    SellerPersonality.PROFESSIONAL: 1.10,
}
_DEFECT_BONUS = {
    SellerPersonality.HELPFUL: 0.22,
    SellerPersonality.PROFESSIONAL: 0.19,
    SellerPersonality.CUNNING: 0.08,
    SellerPersonality.STUBBORN: 0.05,
}
_MANUAL_CONCESSION_IVS = (
    PlayerIntervention.SELLER_OFFER_CONCESSION,
    PlayerIntervention.SELLER_JUSTIFY_VALUE,
    PlayerIntervention.SELLER_DISCLOSE_DEFECT,
)


class SellerAgent:
    """4 satıcı kişiliğini, taban fiyat korumasını ve satıcı müdahalelerini yöneten ajan."""

    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)

    def _get_rng(self, obs: SellerObservation) -> random.Random:
        if obs.seed is None:
            return self._rng
        mixed = obs.seed * 1000003 + obs.negotiation_round * 2017 + (obs.buyer_offer or 0) * 13 + obs.consecutive_rejections * 29
        return random.Random(mixed)

    @staticmethod
    def _round_price(value: float, reference_price: int) -> int:
        step = 50 if reference_price >= 10000 else (10 if reference_price >= 2000 else 1)
        return int(round(round(value) / float(step)) * step)

    @staticmethod
    def _condition_multiplier(condition: str) -> float:
        text = condition.lower()
        if any(k in text for k in ("orta", "çizik", "hasar", "yıpran", "kullanıl", "eski", "kusur", "darbe", "fair", "used")):
            return 1.08
        if any(k in text for k in ("sıfır", "mükemmel", "kusursuz", "çok iyi", "mint", "new", "garantili")):
            return 0.94
        return 1.0

    @staticmethod
    def _bounded_trust_multiplier(trust: int, personality: SellerPersonality) -> float:
        # İPUCU: Güven arttıkça satıcı biraz daha esner ama çarpan [0.75, 1.25] ile sınırlıdır (fiyat kontrolsüz düşmez).
        clamped = max(0, min(100, trust))
        mult = max(0.75, min(1.25, 1.0 + 0.25 * ((clamped - 50) / 50.0)))
        if personality == SellerPersonality.STUBBORN:
            if clamped < 40:
                return min(mult, 0.70)
            if clamped < 60:
                return min(mult, 0.85)
            if clamped >= 75:
                return min(1.18, mult)
        return mult

    def _build_decision(
        self,
        obs: SellerObservation,
        action: AgentAction,
        price: Optional[int],
        *,
        buyer_offer: Optional[int],
        persuasion_active: bool,
        rng: random.Random,
        extra_meta: Optional[dict[str, Any]] = None,
        **dialogue_flags: Any,
    ) -> AgentDecision:
        """Tek noktadan Türkçe diyalog, gerekçe ve AgentDecision üretir."""
        msg, reason = render_seller_dialogue(
            action, obs.personality,
            product_name=obs.product_name, round_number=obs.negotiation_round, max_rounds=obs.max_rounds,
            price=price, min_price=obs.seller_min_price, buyer_offer=buyer_offer,
            current_seller_offer=obs.current_seller_offer, buyer_budget=obs.buyer_budget,
            detected_defects=obs.detected_defects, seller_trust=obs.seller_trust,
            persuasion_active=persuasion_active, product_condition=obs.product_condition,
            seller_intervention=obs.seller_intervention, rng=rng, **dialogue_flags,
        )
        meta: dict[str, Any] = dict(extra_meta) if extra_meta else {}
        if obs.seller_intervention is not None and "seller_intervention" not in meta:
            meta["seller_intervention"] = obs.seller_intervention.value
        return AgentDecision("seller", action, price, obs.personality.value, reason, msg, meta)

    def decide(self, obs: SellerObservation) -> AgentDecision:
        rng = self._get_rng(obs)
        profile = DIFFICULTY_PROFILES[obs.difficulty]
        safe_ask = max(obs.seller_min_price, obs.current_seller_offer)
        iv = obs.seller_intervention
        is_persuading = obs.persuasion_active or obs.buyer_action == AgentAction.PERSUADE
        base = dict(persuasion_active=is_persuading, rng=rng)

        # 1) Satıcı oyuncu müdahaleleri
        if iv == PlayerIntervention.SELLER_WALK_AWAY:
            return self._build_decision(obs, AgentAction.WALK_AWAY, None, buyer_offer=obs.buyer_offer, **base)

        if iv == PlayerIntervention.SELLER_ACCEPT_OFFER and obs.buyer_action != AgentAction.WALK_AWAY:
            offer = obs.buyer_offer
            if offer is not None and offer >= obs.seller_min_price:
                return self._build_decision(obs, AgentAction.ACCEPT, min(offer, safe_ask), buyer_offer=offer, **base)
            note = (
                f"Alıcı teklifi taban fiyatın ({obs.seller_min_price} TL) altında olduğu için kabul edilemedi"
                if offer is not None else "Henüz kabul edilecek bir alıcı teklifi bulunmadığı için mevcut fiyat korundu"
            )
            return self._build_decision(
                obs, AgentAction.REJECT, safe_ask, buyer_offer=offer,
                at_min_price=offer is not None and offer < obs.seller_min_price, extra_note=note, **base,
            )

        if iv == PlayerIntervention.SELLER_HOLD_FIRM and obs.buyer_action != AgentAction.WALK_AWAY:
            if not (obs.buyer_offer is not None and obs.buyer_offer >= safe_ask and obs.buyer_offer >= obs.seller_min_price):
                return self._build_decision(
                    obs, AgentAction.REJECT, safe_ask, buyer_offer=obs.buyer_offer,
                    extra_meta={"seller_intervention": "hold_firm"}, **base,
                )

        # 2) Alıcı çekilme, kabul veya teklifsizlik durumları
        if obs.buyer_action == AgentAction.WALK_AWAY:
            return self._build_decision(obs, AgentAction.REJECT, safe_ask, buyer_offer=obs.buyer_offer, buyer_walked_away=True, **base)

        if obs.buyer_action == AgentAction.ACCEPT:
            cand = obs.buyer_offer if obs.buyer_offer is not None else obs.current_seller_offer
            if cand >= obs.seller_min_price:
                return self._build_decision(obs, AgentAction.ACCEPT, cand, buyer_offer=cand, **base)
            return self._build_decision(obs, AgentAction.REJECT, safe_ask, buyer_offer=cand, at_min_price=safe_ask <= obs.seller_min_price, **base)

        if obs.buyer_offer is None:
            return self._build_decision(
                obs, AgentAction.REJECT, safe_ask, buyer_offer=None,
                extra_note="Geçerli alıcı teklifi bulunmadığı için fiyat sabit tutuldu", **base,
            )

        buyer_offer = obs.buyer_offer
        if buyer_offer >= safe_ask and buyer_offer >= obs.seller_min_price:
            return self._build_decision(obs, AgentAction.ACCEPT, buyer_offer, buyer_offer=buyer_offer, **base)

        # 3) Aşırı düşük teklif reddi ve mutlak taban koruması
        manual_talk = iv in _MANUAL_CONCESSION_IVS
        if obs.personality == SellerPersonality.STUBBORN and buyer_offer < 0.82 * obs.seller_min_price and not manual_talk:
            return self._build_decision(obs, AgentAction.REJECT, safe_ask, buyer_offer=buyer_offer, lowball=True, extra_meta={"lowball_rejected": True}, **base)

        headroom = safe_ask - obs.seller_min_price
        if headroom <= 0:
            if buyer_offer >= obs.seller_min_price:
                return self._build_decision(obs, AgentAction.ACCEPT, buyer_offer, buyer_offer=buyer_offer, **base)
            return self._build_decision(obs, AgentAction.REJECT, obs.seller_min_price, buyer_offer=buyer_offer, at_min_price=True, extra_meta={"at_min_price": True}, **base)

        if (
            obs.personality in (SellerPersonality.CUNNING, SellerPersonality.PROFESSIONAL)
            and buyer_offer < 0.62 * obs.seller_min_price and not is_persuading and not obs.detected_defects and not manual_talk
        ):
            return self._build_decision(obs, AgentAction.REJECT, safe_ask, buyer_offer=buyer_offer, lowball=True, extra_meta={"lowball_rejected": True}, **base)

        # 4) Kişilik, zorluk, güven, ikna, kondisyon ve kusura göre indirim oranı
        # İPUCU: İnatçı (0.16) en az, Yardımsever (0.34) en çok taviz verir; Kurnaz ise alıcı bütçesine bakar.
        progress = min(1.0, max(0.0, obs.negotiation_round / max(1, obs.max_rounds)))
        cunning_mode = ""

        if obs.personality == SellerPersonality.STUBBORN:
            base_rate = 0.16 + 0.06 * progress
        elif obs.personality == SellerPersonality.HELPFUL:
            base_rate = 0.34 + 0.14 * progress
        elif obs.personality == SellerPersonality.CUNNING:
            base_rate = 0.26 + 0.10 * progress
            if obs.buyer_budget >= safe_ask * 0.96:
                cunning_mode = "firm"
                base_rate *= 0.42
            else:
                cunning_mode = "close_deal"
                base_rate *= (1.45 if obs.buyer_budget < safe_ask * 0.88 else 1.25) if obs.buyer_budget >= obs.seller_min_price else 0.90
        else:
            base_rate = 0.26 + 0.12 * progress

        # İPUCU: Zorluk taviz çarpanı burada uygulanır (Kolay: 1.35x, Orta: 1.00x, Zor: 0.68x).
        rate = base_rate * profile.seller_concession_mult * self._bounded_trust_multiplier(obs.seller_trust, obs.personality) * self._condition_multiplier(obs.product_condition)
        if is_persuading:
            rate += profile.persuasion_bonus * _PERSUASION_SCALE[obs.personality]
        if obs.detected_defects:
            max_disc = max(d.fair_discount_ratio for d in obs.detected_defects)
            if safe_ask > max(obs.seller_min_price, int(round(obs.initial_price * (1.0 - max_disc)))):
                rate += _DEFECT_BONUS[obs.personality]

        if obs.buyer_strategy == BuyerStrategy.AGGRESSIVE and obs.personality == SellerPersonality.STUBBORN:
            rate *= 0.85
        elif obs.consecutive_rejections >= 2 and obs.seller_trust >= 45 and cunning_mode != "firm":
            rate *= 1.08

        rate *= rng.uniform(0.95, 1.05)
        if iv == PlayerIntervention.SELLER_OFFER_CONCESSION:
            rate = max(rate * 1.55, 0.34)
        elif iv == PlayerIntervention.SELLER_JUSTIFY_VALUE:
            rate *= 0.60
        elif iv == PlayerIntervention.SELLER_DISCLOSE_DEFECT:
            rate *= 1.25 if obs.detected_defects else 0.78
        rate = max(0.03, min(0.68, rate))

        # 5) Yeni karşı teklifi hesapla (taban ve eski fiyat sınırları içinde)
        # İPUCU: Satıcı asla seller_min_price altına inemez ve önceki fiyatının üstüne çıkamaz.
        concession = max(1, int(round(headroom * rate)))
        if iv == PlayerIntervention.SELLER_OFFER_CONCESSION:
            concession = max(concession, min(headroom, max(200, int(round(obs.initial_price * 0.035)))))
        counter = max(obs.seller_min_price, min(safe_ask, self._round_price(safe_ask - concession, obs.initial_price)))
        if counter == safe_ask and safe_ask > obs.seller_min_price:
            step = 50 if obs.initial_price >= 10000 else (10 if obs.initial_price >= 2000 else 1)
            counter = max(obs.seller_min_price, safe_ask - min(headroom, step))

        # 6) Karşı teklif alıcı teklifine ulaştıysa veya kabul marjındaysa kabul et
        margin_limit = int(round(counter * (1.0 - profile.seller_accept_margin_ratio)))
        allow_margin = (
            profile.seller_accept_margin_ratio > 0 and buyer_offer >= margin_limit
            and not (obs.personality == SellerPersonality.STUBBORN and obs.seller_trust < 50 and obs.negotiation_round == 1)
            and not (cunning_mode == "firm" and obs.negotiation_round <= 2)
        )
        if buyer_offer >= obs.seller_min_price and (counter <= buyer_offer or allow_margin):
            return self._build_decision(
                obs, AgentAction.ACCEPT, buyer_offer, buyer_offer=buyer_offer,
                cunning_mode=cunning_mode, extra_meta={"cunning_mode": cunning_mode} if cunning_mode else None, **base,
            )

        return self._build_decision(
            obs, AgentAction.COUNTER_OFFER, counter, buyer_offer=buyer_offer,
            cunning_mode=cunning_mode, extra_meta={"concession_rate": round(rate, 4), "cunning_mode": cunning_mode}, **base,
        )
