"""Birim ve uçtan uca testler: EndingManager öncelik kuralları ve 7 oyun sonunun tamamı."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from endings import EndingManager
from game_engine import GameEngine
from models import (
    BuyerStrategy,
    Defect,
    DefectSeverity,
    Difficulty,
    EndingType,
    GameState,
    InspectionType,
    PlayerIntervention,
    SellerPersonality,
)
from product_data import get_product_template


def _make_state_with_product(
    *,
    defect: Defect | None = None,
    detected_defects: list[Defect] | None = None,
    purchased: bool = False,
    final_price: int | None = None,
    buyer_offers_count: int = 1,
    buyer_patience: int = 80,
    negotiation_round: int = 3,
    max_rounds: int = 10,
    walked_away: bool = False,
    seller_walked_away: bool = False,
    seller_offer: int = 23000,
) -> GameState:
    product = get_product_template("smartphone_pro14").clone_with_defect(defect)
    return GameState(
        buyer_budget=product.buyer_max_budget,
        buyer_patience=buyer_patience,
        seller_trust=50,
        current_price=final_price or seller_offer,
        seller_offer=seller_offer,
        negotiation_round=negotiation_round,
        max_rounds=max_rounds,
        detected_defects=list(detected_defects or []),
        purchased=purchased,
        product=product,
        initial_price=product.initial_price,
        initial_budget=product.buyer_max_budget,
        final_price=final_price,
        walked_away=walked_away,
        seller_walked_away=seller_walked_away,
        buyer_offers_count=buyer_offers_count,
    )


class TestEndingManagerUnit(unittest.TestCase):
    def setUp(self) -> None:
        self.manager = EndingManager()
        self.high_defect = Defect(
            code="smartphone_charging_port_loose",
            name="Şarj Soketinde Gevşeklik",
            description="Şarj soketi gevşek.",
            severity=DefectSeverity.HIGH,
            fair_discount_ratio=0.22,
            quick_hint="Sokette boşluk var.",
        )
        self.low_defect = Defect(
            code="smartphone_battery_low",
            name="Pil Sağlığı Düşük (%76)",
            description="Pil zayıf.",
            severity=DefectSeverity.LOW,
            fair_discount_ratio=0.12,
            quick_hint="Pil uyarısı var.",
        )

    def test_evaluate_returns_single_ending_or_none_and_metadata(self) -> None:
        ongoing = _make_state_with_product(purchased=False, negotiation_round=2, buyer_patience=70)
        self.assertIsNone(self.manager.evaluate(ongoing))

        for ending in EndingType:
            meta = self.manager.get_ending_metadata(ending)
            self.assertEqual(
                set(meta.keys()),
                {"title", "subtitle", "description", "color", "badge"},
            )
            for value in meta.values():
                self.assertTrue(value.strip())

    def test_hidden_defect_priority_over_impatient_purchase_and_perfect_bargain(self) -> None:
        # Kusur gizli kaldıysa; buyer_offers_count == 0 VE final_price <= target olsa bile HIDDEN_DEFECT döner
        state = _make_state_with_product(
            defect=self.high_defect,
            detected_defects=[],
            purchased=True,
            final_price=20000,  # <= buyer_target_price (21500)
            buyer_offers_count=0,
        )
        self.assertEqual(self.manager.evaluate(state), EndingType.HIDDEN_DEFECT)

    def test_impatient_purchase_priority_over_perfect_bargain(self) -> None:
        # Kusur yok ama hiç teklif verilmemiş -> fiyat hedef altında olsa bile IMPATIENT_PURCHASE
        state = _make_state_with_product(
            defect=None,
            purchased=True,
            final_price=20500,  # <= buyer_target_price (21500)
            buyer_offers_count=0,
        )
        self.assertEqual(self.manager.evaluate(state), EndingType.IMPATIENT_PURCHASE)

    def test_perfect_bargain_smart_shopping_and_win_win_purchased_rules(self) -> None:
        perfect = _make_state_with_product(
            defect=None,
            purchased=True,
            final_price=21500,
            buyer_offers_count=3,
        )
        self.assertEqual(self.manager.evaluate(perfect), EndingType.PERFECT_BARGAIN)

        # Kusur tespit edilmiş ve adil tavan (26000 * 0.78 = 20280) altında alınmış -> SMART_SHOPPING
        smart_buy = _make_state_with_product(
            defect=self.high_defect,
            detected_defects=[self.high_defect],
            purchased=True,
            final_price=20200,
            buyer_offers_count=3,
        )
        self.assertEqual(self.manager.evaluate(smart_buy), EndingType.SMART_SHOPPING)

        # Kusur tespit edilmiş ama adil tavanın üstünde alınmış -> WIN_WIN
        over_fair_buy = _make_state_with_product(
            defect=self.high_defect,
            detected_defects=[self.high_defect],
            purchased=True,
            final_price=21500,
            buyer_offers_count=3,
        )
        self.assertEqual(self.manager.evaluate(over_fair_buy), EndingType.WIN_WIN)

        # Kusursuz ürün ama hedef fiyat (21500) üstü -> WIN_WIN
        win_win = _make_state_with_product(
            defect=None,
            purchased=True,
            final_price=22200,
            buyer_offers_count=3,
        )
        self.assertEqual(self.manager.evaluate(win_win), EndingType.WIN_WIN)

    def test_negotiation_crisis_priority_over_smart_shopping_and_no_agreement(self) -> None:
        # Sabır <= 0 ise walked_away + detected_defects + max_rounds olsa bile NEGOTIATION_CRISIS önceliklidir
        state = _make_state_with_product(
            defect=self.high_defect,
            detected_defects=[self.high_defect],
            purchased=False,
            buyer_patience=0,
            walked_away=True,
            seller_walked_away=True,
            negotiation_round=10,
            max_rounds=10,
            seller_offer=25000,
        )
        self.assertEqual(self.manager.evaluate(state), EndingType.NEGOTIATION_CRISIS)

    def test_smart_shopping_walkaway_priority_over_no_agreement(self) -> None:
        # Sabır > 0 ve orta/yüksek kusur tespit edilip çekilinmiş -> tur limiti dolsa bile SMART_SHOPPING
        smart_walk = _make_state_with_product(
            defect=self.high_defect,
            detected_defects=[self.high_defect],
            purchased=False,
            buyer_patience=25,
            walked_away=True,
            negotiation_round=10,
            max_rounds=10,
            seller_offer=20000,
        )
        self.assertEqual(self.manager.evaluate(smart_walk), EndingType.SMART_SHOPPING)

        # Düşük seviye kusurda satıcı fiyatı adil tavanın (26000 * 0.88 = 22880) altındaysa çekilme NO_AGREEMENT olur
        low_walk_fair_price = _make_state_with_product(
            defect=self.low_defect,
            detected_defects=[self.low_defect],
            purchased=False,
            buyer_patience=50,
            walked_away=True,
            negotiation_round=4,
            seller_offer=22000,
        )
        self.assertEqual(self.manager.evaluate(low_walk_fair_price), EndingType.NO_AGREEMENT)

    def test_defect_free_product_never_yields_hidden_defect(self) -> None:
        for purchased in (True, False):
            for offers_count in (0, 2):
                for final_price in (20000, 23000):
                    for patience in (0, 50):
                        for walked_away in (True, False):
                            state = _make_state_with_product(
                                defect=None,
                                detected_defects=[],
                                purchased=purchased,
                                final_price=final_price if purchased else None,
                                buyer_offers_count=offers_count,
                                buyer_patience=patience,
                                walked_away=walked_away,
                                negotiation_round=10 if not purchased else 3,
                            )
                            ending = self.manager.evaluate(state)
                            self.assertNotEqual(ending, EndingType.HIDDEN_DEFECT)


class TestEndingsEndToEnd(unittest.TestCase):
    def test_e2e_perfect_bargain(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
        )
        state = engine.run_auto_simulation()
        self.assertTrue(state.game_over)
        self.assertTrue(state.purchased)
        self.assertEqual(state.ending_type, EndingType.PERFECT_BARGAIN)
        self.assertIsNotNone(state.final_price)
        assert state.product is not None and state.final_price is not None
        self.assertLessEqual(state.final_price, state.product.buyer_target_price)

    def test_e2e_win_win(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.CUNNING,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
        )
        state = engine.run_auto_simulation()
        self.assertTrue(state.game_over)
        self.assertTrue(state.purchased)
        self.assertEqual(state.ending_type, EndingType.WIN_WIN)
        self.assertIsNotNone(state.final_price)
        assert state.product is not None and state.final_price is not None
        self.assertGreater(state.final_price, state.product.buyer_target_price)

    def test_e2e_impatient_purchase(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.PROFESSIONAL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
        )
        turn = engine.step_round(intervention=PlayerIntervention.ACCEPT_CURRENT)
        self.assertIsNotNone(turn)
        self.assertTrue(engine.state.game_over)
        self.assertTrue(engine.state.purchased)
        self.assertEqual(engine.state.buyer_offers_count, 0)
        self.assertEqual(engine.state.ending_type, EndingType.IMPATIENT_PURCHASE)
        self.assertEqual(engine.state.final_price, engine.state.initial_price)

    def test_e2e_hidden_defect(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        state = engine.run_auto_simulation()
        self.assertTrue(state.game_over)
        self.assertTrue(state.purchased)
        self.assertEqual(state.detected_defects, [])
        self.assertEqual(state.ending_type, EndingType.HIDDEN_DEFECT)

    def test_e2e_negotiation_crisis(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.AGGRESSIVE,
            seed=42,
            forced_defect=None,
        )
        state = engine.run_auto_simulation()
        self.assertTrue(state.game_over)
        self.assertFalse(state.purchased)
        self.assertEqual(state.buyer_patience, 0)
        self.assertEqual(state.ending_type, EndingType.NEGOTIATION_CRISIS)

    def test_e2e_no_agreement(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.CUNNING,
            buyer_strategy=BuyerStrategy.AGGRESSIVE,
            seed=42,
            forced_defect=None,
        )
        state = engine.run_auto_simulation()
        self.assertTrue(state.game_over)
        self.assertFalse(state.purchased)
        self.assertGreater(state.buyer_patience, 0)
        self.assertEqual(state.ending_type, EndingType.NO_AGREEMENT)

    def test_e2e_smart_shopping_both_variants(self) -> None:
        # Varyant 1: Kusur tespit edilerek adil indirimli fiyattan satın alma
        purchase_engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        buy_state = purchase_engine.run_auto_simulation()
        self.assertTrue(buy_state.game_over)
        self.assertTrue(buy_state.purchased)
        self.assertTrue(buy_state.detected_defects)
        self.assertEqual(buy_state.ending_type, EndingType.SMART_SHOPPING)
        assert buy_state.final_price is not None
        fair_ceiling = int(round(buy_state.initial_price * (1.0 - 0.22)))
        self.assertLessEqual(buy_state.final_price, fair_ceiling)

        # Varyant 2a: Otomatik simülasyonda kusur sonrası aşırı fiyat nedeniyle masadan çekilme
        auto_walk_engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.CUNNING,
            buyer_strategy=BuyerStrategy.AGGRESSIVE,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        walk_state = auto_walk_engine.run_auto_simulation()
        self.assertTrue(walk_state.game_over)
        self.assertFalse(walk_state.purchased)
        self.assertTrue(walk_state.walked_away)
        self.assertTrue(walk_state.detected_defects)
        self.assertEqual(walk_state.ending_type, EndingType.SMART_SHOPPING)

        # Varyant 2b: Oyuncunun kusur tespiti sonrası bilinçli WALK_AWAY müdahalesi
        manual_walk_engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        manual_walk_engine.step_round()
        manual_walk_engine.step_round(intervention=PlayerIntervention.WALK_AWAY)
        self.assertTrue(manual_walk_engine.state.game_over)
        self.assertFalse(manual_walk_engine.state.purchased)
        self.assertTrue(manual_walk_engine.state.walked_away)
        self.assertEqual(manual_walk_engine.state.ending_type, EndingType.SMART_SHOPPING)

    def test_e2e_defect_free_product_never_yields_hidden_defect(self) -> None:
        for inspection in (InspectionType.NONE, InspectionType.QUICK, InspectionType.DETAILED):
            for difficulty in Difficulty:
                for strategy in (
                    BuyerStrategy.BALANCED,
                    BuyerStrategy.AGGRESSIVE,
                    BuyerStrategy.PATIENT,
                    BuyerStrategy.PERSUASIVE,
                ):
                    engine = GameEngine(
                        product_id="smartphone_pro14",
                        difficulty=difficulty,
                        inspection_type=inspection,
                        buyer_strategy=strategy,
                        seed=101,
                        forced_defect=None,
                    )
                    state = engine.run_auto_simulation()
                    assert state.product is not None
                    self.assertIsNone(state.product.actual_defect)
                    self.assertNotEqual(
                        state.ending_type,
                        EndingType.HIDDEN_DEFECT,
                        f"Unexpected HIDDEN_DEFECT for {inspection}, {difficulty}, {strategy}",
                    )


if __name__ == "__main__":
    unittest.main()
