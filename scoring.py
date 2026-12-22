"""Pazarlık puanlama sistemi: satıcı güveni ve alıcı sabrı (0-100)."""

from __future__ import annotations

from typing import Any, Optional

from models import DIFFICULTY_PROFILES, Difficulty, GameState, ScoringEventType

# Her olay için (taban güven değişimi, taban sabır değişimi)
BASE_EVENT_DELTAS: dict[ScoringEventType, tuple[int, int]] = {
    ScoringEventType.REASONABLE_OFFER: (6, 1),
    ScoringEventType.LOWBALL_OFFER: (-10, -4),
    ScoringEventType.RESPECTFUL_PERSUASION: (7, 2),
    ScoringEventType.AGGRESSIVE_PRESSURE: (-8, -6),
    ScoringEventType.DEFECT_EVIDENCE: (3, -3),
    ScoringEventType.PATIENT_APPROACH: (4, 6),
    ScoringEventType.INSPECTION_QUICK: (0, -2),
    ScoringEventType.INSPECTION_DETAILED: (0, -5),
    ScoringEventType.ROUND_ELAPSED: (0, -6),  # Normal tur güveni artırmaz
    ScoringEventType.SELLER_FAIR_CONCESSION: (2, 3),
    ScoringEventType.SELLER_STUBBORN_REFUSAL: (-2, -9),
}


def clamp_score(value: int) -> int:
    """Puanı [0, 100] aralığında tutar."""
    return max(0, min(100, int(round(value))))


class ScoringSystem:
    """Olay tabanlı, zorluk çarpanlı ve tekrar korumalı puanlama motoru."""

    BASE_EVENT_DELTAS = BASE_EVENT_DELTAS

    def compute_deltas(self, event_type: ScoringEventType, difficulty: Difficulty) -> tuple[int, int]:
        """Olay ve zorluğa göre (güven_değişimi, sabır_değişimi) hesaplar."""
        if event_type not in BASE_EVENT_DELTAS:
            raise ValueError(f"Desteklenmeyen puanlama olayı: {event_type!r}")
        base_trust, base_patience = BASE_EVENT_DELTAS[event_type]
        p = DIFFICULTY_PROFILES[difficulty]

        trust_mult = p.seller_trust_gain_mult if base_trust > 0 else p.seller_trust_loss_mult
        trust_delta = int(round(base_trust * trust_mult)) if base_trust != 0 else 0
        patience_delta = (
            int(round(base_patience * p.buyer_patience_decay_mult))
            if base_patience < 0
            else base_patience
        )
        return trust_delta, patience_delta

    def apply_event(self, state: GameState, event_type: ScoringEventType, event_key: tuple[Any, ...]) -> bool:
        """Olayı daha önce uygulanmadıysa duruma işler."""
        # İPUCU (Tekrar Koruması): Aynı event_key daha önce işlendiyse puan iki kez değiştirilmez.
        if event_key in state.applied_scoring_events:
            return False
        trust_d, patience_d = self.compute_deltas(event_type, state.difficulty)
        state.applied_scoring_events.add(event_key)
        state.seller_trust = clamp_score(state.seller_trust + trust_d)
        state.buyer_patience = clamp_score(state.buyer_patience + patience_d)
        return True

    def classify_buyer_offer(self, offer: int, state: GameState) -> Optional[ScoringEventType]:
        """Teklifi aşırı düşük, makul veya nötr olarak sınıflandırır."""
        if offer <= 0:
            return ScoringEventType.LOWBALL_OFFER

        product = state.product
        ask = state.seller_offer or state.initial_price or (product.initial_price if product else 0)
        if ask <= 0:
            return None
        if offer >= ask:
            return ScoringEventType.REASONABLE_OFFER

        init = state.initial_price or (product.initial_price if product else ask)
        seller_min = product.seller_min_price if product else max(1, int(round(ask * 0.75)))
        discount = min(0.45, max((d.fair_discount_ratio for d in state.detected_defects), default=0.0))

        # Bilinen kusur varsa makul/düşük eşikleri kusur oranına göre aşağı çekilir
        if discount > 0.0:
            fair = max(seller_min, min(ask, int(round(init * (1.0 - discount)))))
            low_limit = min(int(round(fair * 0.78)), int(round(seller_min * 0.88)))
            good_limit = max(seller_min, int(round(fair * 0.90)))
        else:
            fair = max(seller_min, ask)
            low_limit = min(int(round(fair * 0.72)), int(round(seller_min * 0.94)))
            good_limit = max(seller_min, int(round(fair * 0.80)))

        if offer < low_limit:
            return ScoringEventType.LOWBALL_OFFER
        if offer >= good_limit:
            return ScoringEventType.REASONABLE_OFFER
        return None
