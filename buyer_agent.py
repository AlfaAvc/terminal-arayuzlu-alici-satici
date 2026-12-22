"""Alıcı (Buyer) yapay zekâ karar ajanı."""

from __future__ import annotations

import random
from typing import Any, Optional

from dialogue_templates import render_buyer_dialogue
from models import (
    AgentAction,
    AgentDecision,
    BuyerObservation,
    BuyerStrategy,
    DIFFICULTY_PROFILES,
    DefectSeverity,
    PlayerIntervention,
    SellerPersonality,
)

# Müdahale -> strateji eşlemesi
_INTERVENTION_STRATEGY = {
    PlayerIntervention.WALK_AWAY: BuyerStrategy.WALK_AWAY,
    PlayerIntervention.MORE_AGGRESSIVE: BuyerStrategy.AGGRESSIVE,
    PlayerIntervention.BE_PATIENT: BuyerStrategy.PATIENT,
    PlayerIntervention.PERSUADE_SELLER: BuyerStrategy.PERSUASIVE,
}


class BuyerAgent:
    """Alıcı stratejilerini (Kısasa Kısas dahil), bütçe ve kusur kurallarını yöneten ajan."""

    def __init__(self, seed: Optional[int] = None) -> None:
        self._rng = random.Random(seed)

    def _get_rng(self, obs: BuyerObservation) -> random.Random:
        if obs.seed is None:
            return self._rng
        mixed = obs.seed * 1000003 + obs.negotiation_round * 1009 + obs.buyer_offers_count * 37 + obs.consecutive_rejections * 17
        return random.Random(mixed)

    @staticmethod
    def _round_price(value: float, reference_price: int) -> int:
        step = 50 if reference_price >= 10000 else (10 if reference_price >= 2000 else 1)
        return int(round(round(value) / float(step)) * step)

    @staticmethod
    def _resolve_strategy(obs: BuyerObservation) -> BuyerStrategy:
        return _INTERVENTION_STRATEGY.get(obs.player_intervention, obs.selected_strategy)

    @staticmethod
    def _compute_targets(obs: BuyerObservation) -> tuple[int, Optional[int]]:
        """Kusurlara göre etkin hedef fiyatı ve adil kusur tavanını döndürür."""
        # İPUCU: Gizli kusur tespit edildiyse alıcı hedefini kusur indirimine göre aşağı çeker.
        budget_cap = max(0, obs.buyer_budget)
        min_floor = min(budget_cap, max(0, int(obs.initial_price * 0.45)))

        if obs.detected_defects:
            max_disc = max(d.fair_discount_ratio for d in obs.detected_defects)
            ceiling = max(0, int(round(obs.initial_price * (1.0 - max_disc))))
            target = min(budget_cap, max(min_floor, min(obs.target_price, int(round(ceiling * 0.96)))))
            return target, ceiling

        return min(budget_cap, max(1 if budget_cap >= 1 else 0, obs.target_price)), None

    @staticmethod
    def _classify_tit_for_tat_mode(obs: BuyerObservation) -> str:
        """Satıcının son turdaki tavrına göre Kısasa Kısas modunu seçer."""
        # İPUCU (Kısasa Kısas): Satıcı indirim yaparsa 'cooperative' (yumuşar), diretirse 'firm' (sertleşir).
        if obs.buyer_offers_count == 0 or obs.buyer_offer is None:
            return "opening"
        if obs.last_seller_action is None:
            return "balanced"
        if (
            obs.last_seller_action in (AgentAction.REJECT, AgentAction.WALK_AWAY)
            or obs.consecutive_rejections >= 1
            or obs.last_seller_concession <= 0
            or obs.last_seller_concession_ratio < 0.015
        ):
            return "firm"
        if obs.last_seller_action == AgentAction.COUNTER_OFFER and (
            obs.last_seller_concession_ratio >= 0.03
            or (obs.last_seller_concession_ratio >= 0.025 and obs.seller_trust >= 55)
        ):
            return "cooperative"
        return "balanced"

    def _build_decision(
        self,
        obs: BuyerObservation,
        action: AgentAction,
        strategy: BuyerStrategy,
        price: Optional[int],
        *,
        effective_target: int,
        fair_defect_ceiling: Optional[int],
        seller_price: int,
        rng: random.Random,
        tft_mode: str = "",
        extra_meta: Optional[dict[str, Any]] = None,
        **dialogue_flags: Any,
    ) -> AgentDecision:
        """Tek noktadan Türkçe diyalog, gerekçe ve AgentDecision üretir."""
        msg, reason = render_buyer_dialogue(
            action, strategy,
            product_name=obs.product_name, round_number=obs.negotiation_round, max_rounds=obs.max_rounds,
            price=price, target_price=obs.target_price, effective_target=effective_target,
            seller_price=seller_price, buyer_budget=obs.buyer_budget, detected_defects=obs.detected_defects,
            seller_trust=obs.seller_trust, buyer_patience=obs.buyer_patience,
            seller_personality=obs.seller_personality, player_intervention=obs.player_intervention,
            fair_defect_ceiling=fair_defect_ceiling, tft_mode=tft_mode, rng=rng, **dialogue_flags,
        )
        meta: dict[str, Any] = {"effective_target": effective_target, "fair_defect_ceiling": fair_defect_ceiling}
        if tft_mode:
            meta["tft_mode"] = tft_mode
        if extra_meta:
            meta.update(extra_meta)
        return AgentDecision("buyer", action, price, strategy.value, reason, msg, meta)

    def decide(self, obs: BuyerObservation) -> AgentDecision:
        rng = self._get_rng(obs)
        profile = DIFFICULTY_PROFILES[obs.difficulty]
        seller_price = obs.seller_offer if obs.seller_offer is not None else obs.current_price
        eff_target, defect_ceiling = self._compute_targets(obs)
        strategy = self._resolve_strategy(obs)
        tft_mode = self._classify_tit_for_tat_mode(obs) if strategy == BuyerStrategy.TIT_FOR_TAT else ""

        has_high = any(d.severity == DefectSeverity.HIGH for d in obs.detected_defects)
        has_med_high = any(d.severity in (DefectSeverity.MEDIUM, DefectSeverity.HIGH) for d in obs.detected_defects)
        common = dict(effective_target=eff_target, fair_defect_ceiling=defect_ceiling, seller_price=seller_price, rng=rng)

        # İPUCU: Alıcı karar sırası → (1) Çekilme → (2) Oyuncu kabul → (3) Otomatik çekilme → (4) Otomatik kabul → (5) Yeni teklif.
        # 1) Çekilme kararı
        if obs.player_intervention == PlayerIntervention.WALK_AWAY or strategy == BuyerStrategy.WALK_AWAY:
            return self._build_decision(obs, AgentAction.WALK_AWAY, BuyerStrategy.WALK_AWAY, None, **common)

        # 2) Oyuncunun 'Mevcut Teklifi Kabul Et' komutu (bütçe üstüne asla çıkmaz)
        if obs.player_intervention == PlayerIntervention.ACCEPT_CURRENT:
            if seller_price <= obs.buyer_budget:
                return self._build_decision(obs, AgentAction.ACCEPT, strategy, seller_price, tft_mode=tft_mode, **common)
            fb = AgentAction.COUNTER_OFFER if obs.buyer_offers_count > 0 else AgentAction.MAKE_OFFER
            return self._build_decision(
                obs, fb, strategy, max(0, obs.buyer_budget), tft_mode=tft_mode,
                at_budget_limit=True, extra_meta={"budget_capped": True}, **common,
            )

        # 3) Otomatik çekilme (sabır kritik veya ciddi kusura rağmen yüksek fiyat)
        patience_out = obs.buyer_offers_count > 0 and obs.buyer_patience <= profile.walkaway_patience_threshold and seller_price > eff_target
        defect_out = (
            has_med_high and defect_ceiling is not None and obs.negotiation_round >= 4
            and obs.consecutive_rejections >= 2 and seller_price > int(round(defect_ceiling * (1.05 if has_high else 1.08)))
        )
        if patience_out or defect_out:
            return self._build_decision(
                obs, AgentAction.WALK_AWAY, strategy, None, tft_mode=tft_mode,
                patience_walkaway=patience_out, defect_walkaway=defect_out,
                extra_meta={"patience_walkaway": patience_out, "defect_walkaway": defect_out}, **common,
            )

        # 4) Otomatik kabul (ilk teklif verilmişse ve hedef/kusur tavanı uygunsa)
        defect_safe = defect_ceiling is None or not has_med_high or seller_price <= int(round(defect_ceiling * 1.03))
        if obs.buyer_offers_count >= 1 and seller_price <= obs.buyer_budget:
            meets_target = seller_price <= eff_target
            meets_defect = defect_ceiling is not None and seller_price <= defect_ceiling
            near_limit = min(obs.buyer_budget, int(round(eff_target * (1.07 if obs.buyer_patience <= 40 else 1.04))))
            allow_near = (
                obs.negotiation_round >= max(2, obs.max_rounds - 1) and defect_safe
                and obs.player_intervention not in (PlayerIntervention.MORE_AGGRESSIVE, PlayerIntervention.PERSUADE_SELLER)
                and seller_price <= near_limit
            )
            if meets_target or meets_defect or allow_near:
                note = "Son turlarda hedefe yakın kabul" if (allow_near and not meets_target and not meets_defect) else ""
                return self._build_decision(obs, AgentAction.ACCEPT, strategy, seller_price, tft_mode=tft_mode, extra_note=note, **common)

        # 5) Stratejiye göre teklif hesapla
        offer, max_will = self._calculate_offer(
            obs=obs, strategy=strategy, effective_target=eff_target,
            fair_defect_ceiling=defect_ceiling, active_seller_price=seller_price, rng=rng, tft_mode=tft_mode,
        )

        # Teklif satıcı fiyatına ulaştıysa güvenli kabul
        if obs.buyer_offers_count >= 1 and offer >= seller_price and seller_price <= min(obs.buyer_budget, max_will) and defect_safe:
            return self._build_decision(obs, AgentAction.ACCEPT, strategy, seller_price, tft_mode=tft_mode, **common)

        if seller_price > 1 and offer >= seller_price:
            offer = min(obs.buyer_budget, seller_price - 1)
        offer = max(0, min(obs.buyer_budget, offer))

        if strategy == BuyerStrategy.PERSUASIVE or (strategy == BuyerStrategy.TIT_FOR_TAT and tft_mode == "cooperative"):
            action = AgentAction.PERSUADE
        else:
            action = AgentAction.MAKE_OFFER if (obs.buyer_offers_count == 0 or obs.buyer_offer is None) else AgentAction.COUNTER_OFFER

        at_limit = obs.buyer_budget > 0 and offer >= obs.buyer_budget
        return self._build_decision(
            obs, action, strategy, offer, tft_mode=tft_mode,
            at_budget_limit=at_limit, extra_meta={"at_budget_limit": at_limit}, **common,
        )

    def _calculate_offer(
        self, *, obs: BuyerObservation, strategy: BuyerStrategy, effective_target: int,
        fair_defect_ceiling: Optional[int], active_seller_price: int, rng: random.Random, tft_mode: str = "",
    ) -> tuple[int, int]:
        budget = max(0, obs.buyer_budget)
        min_anchor = min(budget, max(1 if budget >= 1 else 0, int(obs.initial_price * 0.45)))
        progress = min(1.0, max(0.0, obs.negotiation_round / max(1, obs.max_rounds)))

        # Azami ödeme isteği (her zaman bütçe içinde)
        if obs.detected_defects and fair_defect_ceiling is not None:
            max_will = min(budget, max(effective_target, fair_defect_ceiling))
        elif strategy == BuyerStrategy.AGGRESSIVE:
            max_will = min(budget, int(round(effective_target * 1.03)))
        elif strategy == BuyerStrategy.TIT_FOR_TAT and tft_mode == "firm":
            max_will = min(budget, int(round(effective_target * 1.02)))
        elif strategy == BuyerStrategy.TIT_FOR_TAT and tft_mode == "cooperative":
            max_will = min(budget, int(round(effective_target * (1.02 + 0.07 * progress))))
        else:
            grow = {BuyerStrategy.PATIENT: 0.06, BuyerStrategy.PERSUASIVE: 0.05, BuyerStrategy.TIT_FOR_TAT: 0.06}.get(strategy, 0.08)
            max_will = min(budget, int(round(effective_target * (1.0 + grow * progress))))

        # İlk tur açılış teklifi
        if obs.buyer_offers_count == 0 or obs.buyer_offer is None:
            base, lo, hi = {
                BuyerStrategy.AGGRESSIVE: (0.81, -0.02, 0.015),
                BuyerStrategy.PATIENT: (0.88, -0.01, 0.01),
                BuyerStrategy.PERSUASIVE: (0.92, -0.01, 0.015),
                BuyerStrategy.TIT_FOR_TAT: (0.90, -0.01, 0.01),
            }.get(strategy, (0.90, -0.015, 0.015))
            ratio = base + rng.uniform(lo, hi) + (0.01 if obs.seller_trust >= 65 else 0.0)
            if obs.seller_personality == SellerPersonality.STUBBORN and strategy != BuyerStrategy.AGGRESSIVE:
                ratio += 0.015

            raw = self._round_price(effective_target * ratio, obs.initial_price)
            if active_seller_price > min_anchor:
                raw = min(raw, active_seller_price - max(1, int(round(active_seller_price * 0.03))))
            elif active_seller_price > 1:
                raw = min(raw, active_seller_price - 1)
            return max(min_anchor, min(budget, raw)), max_will

        # Karşı teklif turları
        prev = obs.buyer_offer
        if obs.detected_defects and prev > effective_target:
            revised = self._round_price(effective_target * 0.97, obs.initial_price)
            return max(min_anchor, min(budget, min(prev, revised))), max_will

        ceiling = min(max_will, active_seller_price)
        if prev >= ceiling:
            return min(budget, prev), max_will

        gap = ceiling - prev
        # İPUCU: Stratejiye göre aradaki fiyat farkının (gap) yüzde kaçı kadar yukarı çıkılacağı belirlenir.
        if strategy == BuyerStrategy.AGGRESSIVE:
            step_ratio = 0.20 + (0.07 if obs.consecutive_rejections >= 2 else 0.0) - (0.04 if obs.seller_trust < 35 else 0.0)
        elif strategy == BuyerStrategy.PATIENT:
            step_ratio = 0.26 + 0.08 * progress
        elif strategy == BuyerStrategy.PERSUASIVE:
            step_ratio = 0.31 + (0.04 if obs.seller_trust >= 60 else 0.0) + 0.06 * progress
        elif strategy == BuyerStrategy.TIT_FOR_TAT:
            step_ratio = 0.14 if tft_mode == "firm" else ((0.42 if tft_mode == "cooperative" else 0.28) + 0.08 * progress)
        else:
            step_ratio = 0.36 + 0.10 * progress

        step_ratio += 0.08 if obs.buyer_patience <= 40 else (-0.03 if obs.buyer_patience >= 80 else 0.0)
        if obs.seller_personality == SellerPersonality.HELPFUL:
            step_ratio -= 0.03
        elif obs.seller_personality == SellerPersonality.STUBBORN and obs.consecutive_rejections >= 1 and not (strategy == BuyerStrategy.TIT_FOR_TAT and tft_mode == "firm"):
            step_ratio += 0.03

        step_ratio = max(0.12, min(0.58, step_ratio * rng.uniform(0.95, 1.05)))
        min_step = max(1, int(round(obs.initial_price * 0.005)))
        raw = self._round_price(prev + max(min_step, int(round(gap * step_ratio))), obs.initial_price)
        if raw <= prev:
            raw = min(ceiling, prev + min_step)
        return max(prev, min(budget, raw)), max_will
