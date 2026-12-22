"""Birim testleri: ScoringSystem, skor sınırlama, idempotency ve teklif sınıflandırma."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from game_engine import GameEngine
from models import (
    Defect,
    DefectSeverity,
    Difficulty,
    GameState,
    ScoringEventType,
)
from product_data import get_product_template
from scoring import ScoringSystem, clamp_score


class TestScoringSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.scoring = ScoringSystem()

    def test_initial_state_defaults(self) -> None:
        direct_state = GameState(buyer_budget=25000)
        self.assertEqual(direct_state.buyer_patience, 100)
        self.assertEqual(direct_state.seller_trust, 50)
        self.assertEqual(direct_state.max_rounds, 10)

        engine = GameEngine(seed=42, forced_defect=None)
        self.assertEqual(engine.state.buyer_patience, 100)
        self.assertEqual(engine.state.seller_trust, 50)
        self.assertEqual(engine.state.max_rounds, 10)

    def test_clamp_score_and_apply_event_strictly_bounded(self) -> None:
        self.assertEqual(clamp_score(-150), 0)
        self.assertEqual(clamp_score(-1), 0)
        self.assertEqual(clamp_score(0), 0)
        self.assertEqual(clamp_score(50), 50)
        self.assertEqual(clamp_score(100), 100)
        self.assertEqual(clamp_score(175), 100)

        # Üst sınır testi (100'ü aşmamalı)
        high_state = GameState(buyer_budget=25000, seller_trust=98, buyer_patience=99)
        for i in range(15):
            self.scoring.apply_event(
                high_state,
                ScoringEventType.RESPECTFUL_PERSUASION,
                ("high_trust", i),
            )
            self.scoring.apply_event(
                high_state,
                ScoringEventType.PATIENT_APPROACH,
                ("high_patience", i),
            )
            self.assertGreaterEqual(high_state.seller_trust, 0)
            self.assertLessEqual(high_state.seller_trust, 100)
            self.assertGreaterEqual(high_state.buyer_patience, 0)
            self.assertLessEqual(high_state.buyer_patience, 100)
        self.assertEqual(high_state.seller_trust, 100)
        self.assertEqual(high_state.buyer_patience, 100)

        # Alt sınır testi (0'ın altına düşmemeli)
        low_state = GameState(buyer_budget=25000, seller_trust=4, buyer_patience=5)
        for i in range(15):
            self.scoring.apply_event(
                low_state,
                ScoringEventType.LOWBALL_OFFER,
                ("low_trust", i),
            )
            self.scoring.apply_event(
                low_state,
                ScoringEventType.SELLER_STUBBORN_REFUSAL,
                ("low_patience", i),
            )
            self.assertGreaterEqual(low_state.seller_trust, 0)
            self.assertLessEqual(low_state.seller_trust, 100)
            self.assertGreaterEqual(low_state.buyer_patience, 0)
            self.assertLessEqual(low_state.buyer_patience, 100)
        self.assertEqual(low_state.seller_trust, 0)
        self.assertEqual(low_state.buyer_patience, 0)

    def test_round_elapsed_strictly_has_zero_trust_delta(self) -> None:
        for difficulty in Difficulty:
            trust_delta, patience_delta = self.scoring.compute_deltas(
                ScoringEventType.ROUND_ELAPSED, difficulty
            )
            self.assertEqual(trust_delta, 0)
            self.assertLess(patience_delta, 0)

            state = GameState(buyer_budget=25000, difficulty=difficulty)
            initial_trust = state.seller_trust
            applied = self.scoring.apply_event(
                state,
                ScoringEventType.ROUND_ELAPSED,
                (1, ScoringEventType.ROUND_ELAPSED, "round"),
            )
            self.assertTrue(applied)
            self.assertEqual(state.seller_trust, initial_trust)
            self.assertLess(state.buyer_patience, 100)

    def test_duplicate_event_keys_are_idempotent(self) -> None:
        state = GameState(buyer_budget=25000, difficulty=Difficulty.MEDIUM)
        key = (1, ScoringEventType.RESPECTFUL_PERSUASION, "buyer")

        first = self.scoring.apply_event(state, ScoringEventType.RESPECTFUL_PERSUASION, key)
        self.assertTrue(first)
        trust_after_first = state.seller_trust
        patience_after_first = state.buyer_patience
        self.assertEqual(trust_after_first, 57)
        self.assertEqual(patience_after_first, 100)  # 100 + 2 clamped at 100

        # Aynı anahtar tekrar uygulandığında hiçbir değişiklik yapmamalı
        second = self.scoring.apply_event(state, ScoringEventType.RESPECTFUL_PERSUASION, key)
        self.assertFalse(second)
        self.assertEqual(state.seller_trust, trust_after_first)
        self.assertEqual(state.buyer_patience, patience_after_first)

        # Farklı tur anahtarı tekrar uygulanabilmeli
        other_key = (2, ScoringEventType.LOWBALL_OFFER, "buyer")
        third = self.scoring.apply_event(state, ScoringEventType.LOWBALL_OFFER, other_key)
        self.assertTrue(third)
        self.assertEqual(state.seller_trust, 47)
        self.assertEqual(state.buyer_patience, 96)

    def test_difficulty_multipliers_produce_measurable_differences(self) -> None:
        # Pozitif güven artışı: EASY > MEDIUM > HARD
        easy_gain, _ = self.scoring.compute_deltas(ScoringEventType.REASONABLE_OFFER, Difficulty.EASY)
        med_gain, _ = self.scoring.compute_deltas(ScoringEventType.REASONABLE_OFFER, Difficulty.MEDIUM)
        hard_gain, _ = self.scoring.compute_deltas(ScoringEventType.REASONABLE_OFFER, Difficulty.HARD)
        self.assertGreater(easy_gain, med_gain)
        self.assertGreater(med_gain, hard_gain)

        # Negatif güven ve sabır kaybı: HARD kaybı > EASY kaybı
        easy_loss, easy_pat = self.scoring.compute_deltas(ScoringEventType.LOWBALL_OFFER, Difficulty.EASY)
        hard_loss, hard_pat = self.scoring.compute_deltas(ScoringEventType.LOWBALL_OFFER, Difficulty.HARD)
        self.assertGreater(abs(hard_loss), abs(easy_loss))
        self.assertGreater(abs(hard_pat), abs(easy_pat))

        # Aynı olay dizisini EASY ve HARD durumlarına uygulayarak ölçülebilir farkı doğrula
        easy_state = GameState(buyer_budget=25000, difficulty=Difficulty.EASY)
        hard_state = GameState(buyer_budget=25000, difficulty=Difficulty.HARD)
        events = [
            (ScoringEventType.ROUND_ELAPSED, (1, "round")),
            (ScoringEventType.REASONABLE_OFFER, (1, "offer")),
            (ScoringEventType.AGGRESSIVE_PRESSURE, (2, "pressure")),
            (ScoringEventType.ROUND_ELAPSED, (2, "round")),
        ]
        for evt, key in events:
            self.scoring.apply_event(easy_state, evt, key)
            self.scoring.apply_event(hard_state, evt, key)

        self.assertGreater(easy_state.seller_trust, hard_state.seller_trust)
        self.assertGreater(easy_state.buyer_patience, hard_state.buyer_patience)

    def test_classify_buyer_offer_distinguishes_lowball_neutral_and_reasonable(self) -> None:
        product = get_product_template("smartphone_pro14")
        # initial_price=26000, seller_min_price=19500
        clean_state = GameState(
            buyer_budget=product.buyer_max_budget,
            current_price=product.initial_price,
            seller_offer=product.initial_price,
            initial_price=product.initial_price,
            product=product,
        )

        # Sıfır veya aşırı düşük teklif -> LOWBALL_OFFER
        self.assertEqual(
            self.scoring.classify_buyer_offer(0, clean_state),
            ScoringEventType.LOWBALL_OFFER,
        )
        self.assertEqual(
            self.scoring.classify_buyer_offer(14000, clean_state),
            ScoringEventType.LOWBALL_OFFER,
        )
        # Orta aralık (18330..20799) -> nötr (None)
        self.assertIsNone(self.scoring.classify_buyer_offer(19500, clean_state))
        # Makul teklif (>= 20800) ve mevcut satış fiyatının üstü -> REASONABLE_OFFER
        self.assertEqual(
            self.scoring.classify_buyer_offer(22000, clean_state),
            ScoringEventType.REASONABLE_OFFER,
        )
        self.assertEqual(
            self.scoring.classify_buyer_offer(26000, clean_state),
            ScoringEventType.REASONABLE_OFFER,
        )

        # Kusur tespit edildiğinde daha düşük teklif adil kabul edilip REASONABLE_OFFER sayılabilir
        defect = Defect(
            code="smartphone_charging_port_loose",
            name="Şarj Soketinde Gevşeklik",
            description="Şarj soketi gevşek.",
            severity=DefectSeverity.HIGH,
            fair_discount_ratio=0.22,
            quick_hint="Sokette boşluk var.",
        )
        defect_state = GameState(
            buyer_budget=product.buyer_max_budget,
            current_price=product.initial_price,
            seller_offer=product.initial_price,
            initial_price=product.initial_price,
            product=product.clone_with_defect(defect),
            detected_defects=[defect],
        )
        # Temiz üründe nötr (None) olan 19500 TL, %22 kusur indirimi ile REASONABLE_OFFER olur
        self.assertEqual(
            self.scoring.classify_buyer_offer(19500, defect_state),
            ScoringEventType.REASONABLE_OFFER,
        )


if __name__ == "__main__":
    unittest.main()
