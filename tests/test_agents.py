"""Birim ve entegrasyon testleri: BuyerAgent, SellerAgent ve NegotiationSystem."""

from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from buyer_agent import BuyerAgent
from models import (
    AgentAction,
    AgentDecision,
    BuyerObservation,
    BuyerStrategy,
    Defect,
    DefectSeverity,
    Difficulty,
    GameState,
    InspectionType,
    PlayerIntervention,
    Product,
    ProductCategory,
    SellerObservation,
    SellerPersonality,
)
from negotiation import NegotiationSystem
from product_data import get_product_template
from seller_agent import SellerAgent


def _make_buyer_obs(**overrides: object) -> BuyerObservation:
    product = get_product_template("smartphone_pro14")
    defaults: dict[str, object] = {
        "product_name": product.name,
        "product_category": product.category,
        "product_condition": product.condition,
        "initial_price": product.initial_price,
        "current_price": product.initial_price,
        "buyer_budget": product.buyer_max_budget,
        "target_price": product.buyer_target_price,
        "buyer_patience": 90,
        "seller_trust": 50,
        "negotiation_round": 1,
        "max_rounds": 10,
        "buyer_offer": None,
        "seller_offer": product.initial_price,
        "detected_defects": (),
        "selected_strategy": BuyerStrategy.BALANCED,
        "player_intervention": None,
        "difficulty": Difficulty.MEDIUM,
        "seller_personality": SellerPersonality.PROFESSIONAL,
        "buyer_offers_count": 0,
        "consecutive_rejections": 0,
        "inspection_status": InspectionType.NONE,
        "seed": 42,
    }
    defaults.update(overrides)
    return BuyerObservation(**defaults)  # type: ignore[arg-type]


def _make_seller_obs(**overrides: object) -> SellerObservation:
    product = get_product_template("smartphone_pro14")
    defaults: dict[str, object] = {
        "product_name": product.name,
        "product_category": product.category,
        "product_condition": product.condition,
        "initial_price": product.initial_price,
        "seller_min_price": product.seller_min_price,
        "current_seller_offer": product.initial_price,
        "buyer_offer": 19500,
        "buyer_action": AgentAction.MAKE_OFFER,
        "buyer_strategy": BuyerStrategy.BALANCED,
        "buyer_budget": product.buyer_max_budget,
        "seller_trust": 50,
        "negotiation_round": 1,
        "max_rounds": 10,
        "detected_defects": (),
        "personality": SellerPersonality.PROFESSIONAL,
        "difficulty": Difficulty.MEDIUM,
        "consecutive_rejections": 0,
        "persuasion_active": False,
        "seed": 42,
    }
    defaults.update(overrides)
    return SellerObservation(**defaults)  # type: ignore[arg-type]


def _make_game_state(
    *,
    budget: int = 26500,
    seller_offer: int = 26000,
    buyer_offer: int | None = None,
    seller_min_price: int = 19500,
) -> GameState:
    base = get_product_template("smartphone_pro14")
    product = Product(
        id=base.id,
        name=base.name,
        category=ProductCategory.SMARTPHONE,
        specs=base.specs,
        condition=base.condition,
        initial_price=base.initial_price,
        seller_min_price=seller_min_price,
        buyer_max_budget=budget,
        buyer_target_price=min(budget, base.buyer_target_price),
        possible_defects=base.possible_defects,
        actual_defect=None,
        icon_key=base.icon_key,
    )
    return GameState(
        buyer_budget=budget,
        current_price=seller_offer,
        buyer_offer=buyer_offer,
        seller_offer=seller_offer,
        initial_price=base.initial_price,
        initial_budget=budget,
        product=product,
    )


class TestBuyerAgent(unittest.TestCase):
    def test_budget_ceiling_invariant_across_strategies_and_budgets(self) -> None:
        agent = BuyerAgent(seed=42)
        budgets = [26500, 20000, 15000, 5000, 1, 0]

        for budget in budgets:
            for strategy in BuyerStrategy:
                for round_no in (1, 5, 9):
                    obs = _make_buyer_obs(
                        buyer_budget=budget,
                        negotiation_round=round_no,
                        buyer_offers_count=0 if round_no == 1 else 2,
                        buyer_offer=None if round_no == 1 else min(budget, 15000),
                        seller_offer=25000,
                        current_price=25000,
                        selected_strategy=strategy,
                        buyer_patience=80 if round_no < 9 else 35,
                    )
                    decision = agent.decide(obs)
                    if decision.price is not None:
                        self.assertLessEqual(
                            decision.price,
                            budget,
                            f"Buyer offered {decision.price} > budget {budget} ({strategy})",
                        )
                        self.assertGreaterEqual(decision.price, 0)
                    if decision.action == AgentAction.ACCEPT:
                        self.assertIsNotNone(decision.price)
                        self.assertLessEqual(decision.price, budget)  # type: ignore[arg-type]

    def test_accept_current_never_accepts_above_budget(self) -> None:
        agent = BuyerAgent(seed=42)

        over_budget_obs = _make_buyer_obs(
            buyer_budget=21000,
            seller_offer=24500,
            current_price=24500,
            buyer_offers_count=1,
            buyer_offer=19000,
            player_intervention=PlayerIntervention.ACCEPT_CURRENT,
        )
        decision = agent.decide(over_budget_obs)
        self.assertNotEqual(decision.action, AgentAction.ACCEPT)
        self.assertIn(decision.action, (AgentAction.MAKE_OFFER, AgentAction.COUNTER_OFFER))
        self.assertIsNotNone(decision.price)
        self.assertLessEqual(decision.price, 21000)  # type: ignore[arg-type]
        self.assertEqual(decision.price, 21000)
        self.assertTrue(decision.metadata.get("budget_capped"))

        within_budget_obs = _make_buyer_obs(
            buyer_budget=25000,
            seller_offer=24500,
            current_price=24500,
            buyer_offers_count=1,
            buyer_offer=21000,
            player_intervention=PlayerIntervention.ACCEPT_CURRENT,
        )
        ok_decision = agent.decide(within_budget_obs)
        self.assertEqual(ok_decision.action, AgentAction.ACCEPT)
        self.assertEqual(ok_decision.price, 24500)

    def test_all_five_strategies_produce_distinct_behaviors(self) -> None:
        agent = BuyerAgent(seed=42)
        opening_decisions: dict[BuyerStrategy, AgentDecision] = {}
        counter_decisions: dict[BuyerStrategy, AgentDecision] = {}

        for strategy in BuyerStrategy:
            opening_decisions[strategy] = agent.decide(
                _make_buyer_obs(
                    selected_strategy=strategy,
                    negotiation_round=1,
                    buyer_offers_count=0,
                    buyer_offer=None,
                    seller_offer=26000,
                    current_price=26000,
                )
            )
            counter_decisions[strategy] = agent.decide(
                _make_buyer_obs(
                    selected_strategy=strategy,
                    negotiation_round=2,
                    buyer_offers_count=1,
                    buyer_offer=18000,
                    seller_offer=24500,
                    current_price=24500,
                )
            )

        # WALK_AWAY hemen çekilir
        self.assertEqual(opening_decisions[BuyerStrategy.WALK_AWAY].action, AgentAction.WALK_AWAY)
        self.assertIsNone(opening_decisions[BuyerStrategy.WALK_AWAY].price)

        # PERSUASIVE PERSUADE aksiyonunu seçer
        self.assertEqual(opening_decisions[BuyerStrategy.PERSUASIVE].action, AgentAction.PERSUADE)
        self.assertEqual(counter_decisions[BuyerStrategy.PERSUASIVE].action, AgentAction.PERSUADE)

        # Aktif 4 teklif stratejisinin açılış ve karşı teklif davranışları belirgin şekilde ayrışır
        opening_prices = {
            s: opening_decisions[s].price
            for s in (
                BuyerStrategy.AGGRESSIVE,
                BuyerStrategy.PATIENT,
                BuyerStrategy.BALANCED,
                BuyerStrategy.PERSUASIVE,
            )
        }
        self.assertEqual(len(set(opening_prices.values())), 4)
        self.assertLess(
            opening_prices[BuyerStrategy.AGGRESSIVE],  # type: ignore[arg-type]
            opening_prices[BuyerStrategy.PATIENT],  # type: ignore[arg-type]
        )
        self.assertLess(
            opening_prices[BuyerStrategy.PATIENT],  # type: ignore[arg-type]
            opening_prices[BuyerStrategy.BALANCED],  # type: ignore[arg-type]
        )

        # Karşı teklif adımı sıralaması: AGGRESSIVE < PATIENT < BALANCED
        counter_prices = {
            s: counter_decisions[s].price
            for s in (
                BuyerStrategy.AGGRESSIVE,
                BuyerStrategy.PATIENT,
                BuyerStrategy.BALANCED,
                BuyerStrategy.PERSUASIVE,
            )
        }
        self.assertLess(
            counter_prices[BuyerStrategy.AGGRESSIVE],  # type: ignore[arg-type]
            counter_prices[BuyerStrategy.PATIENT],  # type: ignore[arg-type]
        )
        self.assertLess(
            counter_prices[BuyerStrategy.PATIENT],  # type: ignore[arg-type]
            counter_prices[BuyerStrategy.BALANCED],  # type: ignore[arg-type]
        )

        # Strateji alanları ve mesajları birbirinden farklı
        strategies_recorded = {d.strategy for d in opening_decisions.values()}
        self.assertEqual(len(strategies_recorded), len(BuyerStrategy))

    def test_defect_detection_reduces_target_and_offer(self) -> None:
        agent = BuyerAgent(seed=42)
        severe_defect = Defect(
            code="smartphone_charging_port_loose",
            name="Şarj Soketinde Gevşeklik",
            description="Şarj soketi gevşek.",
            severity=DefectSeverity.HIGH,
            fair_discount_ratio=0.22,
            quick_hint="Sokette boşluk var.",
        )

        clean_open = agent.decide(_make_buyer_obs(detected_defects=()))
        defect_open = agent.decide(_make_buyer_obs(detected_defects=(severe_defect,)))

        self.assertLess(
            defect_open.metadata["effective_target"],
            clean_open.metadata["effective_target"],
        )
        self.assertIsNotNone(defect_open.metadata["fair_defect_ceiling"])
        self.assertLess(defect_open.price, clean_open.price)  # type: ignore[arg-type]

        # Pazarlık ortasında kusur tespit edildiğinde mevcut teklif de aşağı revize edilir
        clean_counter = agent.decide(
            _make_buyer_obs(
                negotiation_round=3,
                buyer_offers_count=2,
                buyer_offer=20500,
                seller_offer=24000,
                current_price=24000,
                detected_defects=(),
            )
        )
        defect_counter = agent.decide(
            _make_buyer_obs(
                negotiation_round=3,
                buyer_offers_count=2,
                buyer_offer=20500,
                seller_offer=24000,
                current_price=24000,
                detected_defects=(severe_defect,),
            )
        )
        self.assertLess(defect_counter.price, 20500)  # type: ignore[operator]
        self.assertLess(defect_counter.price, clean_counter.price)  # type: ignore[arg-type]

    def test_decision_to_dict_schema_and_turkish_dialogue(self) -> None:
        agent = BuyerAgent(seed=7)
        cases = [
            _make_buyer_obs(selected_strategy=BuyerStrategy.BALANCED),
            _make_buyer_obs(selected_strategy=BuyerStrategy.PERSUASIVE),
            _make_buyer_obs(selected_strategy=BuyerStrategy.WALK_AWAY),
            _make_buyer_obs(
                buyer_offers_count=1,
                buyer_offer=20000,
                seller_offer=21000,
                current_price=21000,
                player_intervention=PlayerIntervention.ACCEPT_CURRENT,
            ),
        ]
        for obs in cases:
            decision = agent.decide(obs)
            payload = decision.to_dict()
            self.assertEqual(
                set(payload.keys()),
                {"agent", "action", "price", "strategy", "reason"},
            )
            self.assertEqual(payload["agent"], "buyer")
            self.assertIsInstance(payload["action"], str)
            self.assertIsInstance(payload["strategy"], str)
            self.assertIsInstance(payload["reason"], str)
            self.assertTrue(payload["reason"].strip())
            self.assertIsInstance(decision.message, str)
            self.assertTrue(decision.message.strip())

    def test_tit_for_tat_opens_cooperatively_and_mirrors_seller_behavior(self) -> None:
        agent = BuyerAgent(seed=42)

        # Tur 1: Yapıcı açılış
        opening = agent.decide(
            _make_buyer_obs(
                selected_strategy=BuyerStrategy.TIT_FOR_TAT,
                negotiation_round=1,
                buyer_offers_count=0,
                buyer_offer=None,
                seller_offer=26000,
                current_price=26000,
            )
        )
        self.assertEqual(opening.action, AgentAction.MAKE_OFFER)
        self.assertEqual(opening.metadata.get("tft_mode"), "opening")
        self.assertIsNotNone(opening.price)
        self.assertLessEqual(opening.price, 26500)  # type: ignore[arg-type]
        self.assertIn("Kısasa Kısas", opening.reason)

        # Tur 2A: Satıcı cömert indirim yaptı -> cooperative + PERSUADE
        coop_reply = agent.decide(
            _make_buyer_obs(
                selected_strategy=BuyerStrategy.TIT_FOR_TAT,
                negotiation_round=2,
                buyer_offers_count=1,
                buyer_offer=opening.price,
                seller_offer=24500,
                current_price=24500,
                last_seller_action=AgentAction.COUNTER_OFFER,
                last_seller_concession=1500,
                last_seller_concession_ratio=1500 / 26000.0,
                consecutive_rejections=0,
                seller_trust=55,
            )
        )
        self.assertEqual(coop_reply.metadata.get("tft_mode"), "cooperative")
        self.assertEqual(coop_reply.action, AgentAction.PERSUADE)
        self.assertIsNotNone(coop_reply.price)
        self.assertLessEqual(coop_reply.price, 26500)  # type: ignore[arg-type]

        # Tur 2B: Satıcı sert reddetti -> firm + COUNTER_OFFER + kesinlikle daha düşük teklif
        firm_reply = agent.decide(
            _make_buyer_obs(
                selected_strategy=BuyerStrategy.TIT_FOR_TAT,
                negotiation_round=2,
                buyer_offers_count=1,
                buyer_offer=opening.price,
                seller_offer=26000,
                current_price=26000,
                seller_personality=SellerPersonality.STUBBORN,
                last_seller_action=AgentAction.REJECT,
                last_seller_concession=0,
                last_seller_concession_ratio=0.0,
                consecutive_rejections=1,
            )
        )
        self.assertEqual(firm_reply.metadata.get("tft_mode"), "firm")
        self.assertEqual(firm_reply.action, AgentAction.COUNTER_OFFER)
        self.assertIsNotNone(firm_reply.price)
        self.assertGreater(coop_reply.price, firm_reply.price)  # type: ignore[arg-type]
        self.assertIn("Kısasa Kısas", coop_reply.reason)
        self.assertIn("Kısasa Kısas", firm_reply.reason)


class TestSellerAgent(unittest.TestCase):
    def test_min_price_floor_invariant(self) -> None:
        agent = SellerAgent(seed=42)
        severe_defect = Defect(
            code="smartphone_charging_port_loose",
            name="Şarj Soketinde Gevşeklik",
            description="Şarj soketi gevşek.",
            severity=DefectSeverity.HIGH,
            fair_discount_ratio=0.22,
            quick_hint="Sokette boşluk var.",
        )

        for personality in SellerPersonality:
            for difficulty in Difficulty:
                # Taban fiyatın çok altında teklifler + yüksek güven + ikna + kusur
                obs = _make_seller_obs(
                    personality=personality,
                    difficulty=difficulty,
                    current_seller_offer=19800,
                    seller_min_price=19500,
                    buyer_offer=12000,
                    buyer_action=AgentAction.PERSUADE,
                    seller_trust=100,
                    persuasion_active=True,
                    detected_defects=(severe_defect,),
                    negotiation_round=9,
                )
                decision = agent.decide(obs)
                self.assertNotEqual(decision.action, AgentAction.ACCEPT)
                self.assertIsNotNone(decision.price)
                self.assertGreaterEqual(decision.price, 19500)  # type: ignore[arg-type]

                # Taban fiyatın altında hatalı ACCEPT talebi bile reddedilir
                bad_accept_obs = _make_seller_obs(
                    personality=personality,
                    difficulty=difficulty,
                    current_seller_offer=20000,
                    seller_min_price=19500,
                    buyer_offer=18000,
                    buyer_action=AgentAction.ACCEPT,
                )
                bad_accept_decision = agent.decide(bad_accept_obs)
                self.assertEqual(bad_accept_decision.action, AgentAction.REJECT)
                self.assertGreaterEqual(bad_accept_decision.price, 19500)  # type: ignore[arg-type]

    def test_asking_price_monotonically_non_increasing(self) -> None:
        agent = SellerAgent(seed=99)
        for personality in SellerPersonality:
            current_ask = 26000
            for round_no in range(1, 9):
                obs = _make_seller_obs(
                    personality=personality,
                    current_seller_offer=current_ask,
                    seller_min_price=19500,
                    buyer_offer=18500,
                    buyer_action=AgentAction.COUNTER_OFFER,
                    negotiation_round=round_no,
                )
                decision = agent.decide(obs)
                if decision.price is not None:
                    self.assertLessEqual(
                        decision.price,
                        current_ask,
                        f"{personality.value} increased price from {current_ask} to {decision.price}",
                    )
                    self.assertGreaterEqual(decision.price, 19500)
                    current_ask = decision.price

    def test_all_four_personalities_behave_distinctly_and_cunning_reacts_to_budget(self) -> None:
        agent = SellerAgent(seed=42)
        decisions: dict[SellerPersonality, AgentDecision] = {}

        for personality in SellerPersonality:
            decisions[personality] = agent.decide(
                _make_seller_obs(
                    personality=personality,
                    buyer_offer=19500,
                    buyer_budget=26500,
                )
            )
            payload = decisions[personality].to_dict()
            self.assertEqual(
                set(payload.keys()),
                {"agent", "action", "price", "strategy", "reason"},
            )
            self.assertEqual(payload["agent"], "seller")
            self.assertTrue(decisions[personality].message.strip())
            self.assertTrue(decisions[personality].reason.strip())

        prices = {p: d.price for p, d in decisions.items()}
        self.assertEqual(len(set(prices.values())), 4)
        # HELPFUL en cömert indirimi yapar
        self.assertLess(prices[SellerPersonality.HELPFUL], prices[SellerPersonality.PROFESSIONAL])  # type: ignore[arg-type]
        self.assertLess(prices[SellerPersonality.PROFESSIONAL], prices[SellerPersonality.STUBBORN])  # type: ignore[arg-type]

        # STUBBORN < 0.82 * min_price teklifi doğrudan reddeder
        stubborn_lowball = agent.decide(
            _make_seller_obs(
                personality=SellerPersonality.STUBBORN,
                buyer_offer=15000,
                seller_min_price=19500,
            )
        )
        self.assertEqual(stubborn_lowball.action, AgentAction.REJECT)
        self.assertEqual(stubborn_lowball.price, 26000)
        self.assertTrue(stubborn_lowball.metadata.get("lowball_rejected"))

        # CUNNING alıcı bütçesine tepki verir: yüksek bütçede sıkı ("firm"), dar bütçede hızlı ("close_deal")
        cunning_rich = agent.decide(
            _make_seller_obs(
                personality=SellerPersonality.CUNNING,
                buyer_offer=19500,
                buyer_budget=26500,
                current_seller_offer=26000,
            )
        )
        cunning_tight = agent.decide(
            _make_seller_obs(
                personality=SellerPersonality.CUNNING,
                buyer_offer=19500,
                buyer_budget=22000,
                current_seller_offer=26000,
            )
        )
        self.assertEqual(cunning_rich.metadata.get("cunning_mode"), "firm")
        self.assertEqual(cunning_tight.metadata.get("cunning_mode"), "close_deal")
        self.assertGreater(cunning_rich.price, cunning_tight.price)  # type: ignore[arg-type]

    def test_trust_alone_without_valid_buyer_offer_does_not_drop_price(self) -> None:
        agent = SellerAgent(seed=42)
        severe_defect = Defect(
            code="smartphone_charging_port_loose",
            name="Şarj Soketinde Gevşeklik",
            description="Şarj soketi gevşek.",
            severity=DefectSeverity.HIGH,
            fair_discount_ratio=0.22,
            quick_hint="Sokette boşluk var.",
        )

        for personality in SellerPersonality:
            obs = _make_seller_obs(
                personality=personality,
                difficulty=Difficulty.EASY,
                current_seller_offer=25000,
                buyer_offer=None,
                buyer_action=AgentAction.PERSUADE,
                seller_trust=100,
                persuasion_active=True,
                detected_defects=(severe_defect,),
                negotiation_round=5,
            )
            decision = agent.decide(obs)
            self.assertEqual(decision.action, AgentAction.REJECT)
            self.assertEqual(decision.price, 25000)

    def test_seller_interventions_hold_firm_concession_accept_walkaway(self) -> None:
        agent = SellerAgent(seed=42)

        # 1) SELLER_HOLD_FIRM: fiyatı düşürmeden korur
        hold_dec = agent.decide(
            _make_seller_obs(
                current_seller_offer=25000,
                buyer_offer=20500,
                seller_min_price=19500,
                seller_intervention=PlayerIntervention.SELLER_HOLD_FIRM,
            )
        )
        self.assertEqual(hold_dec.action, AgentAction.REJECT)
        self.assertEqual(hold_dec.price, 25000)

        # 2) SELLER_OFFER_CONCESSION: taban fiyatı koruyarak anlamlı indirim yapar
        conc_dec = agent.decide(
            _make_seller_obs(
                current_seller_offer=25000,
                buyer_offer=19500,
                seller_min_price=19500,
                seller_intervention=PlayerIntervention.SELLER_OFFER_CONCESSION,
            )
        )
        self.assertEqual(conc_dec.action, AgentAction.COUNTER_OFFER)
        self.assertIsNotNone(conc_dec.price)
        self.assertLess(conc_dec.price, 25000)  # type: ignore[arg-type]
        self.assertGreaterEqual(conc_dec.price, 19500)  # type: ignore[arg-type]

        # 3) SELLER_ACCEPT_OFFER: taban üstündeyse kabul, altındaysa ret
        accept_ok = agent.decide(
            _make_seller_obs(
                current_seller_offer=25000,
                buyer_offer=20000,
                seller_min_price=19500,
                seller_intervention=PlayerIntervention.SELLER_ACCEPT_OFFER,
            )
        )
        self.assertEqual(accept_ok.action, AgentAction.ACCEPT)
        self.assertEqual(accept_ok.price, 20000)

        accept_low = agent.decide(
            _make_seller_obs(
                current_seller_offer=25000,
                buyer_offer=18000,
                seller_min_price=19500,
                seller_intervention=PlayerIntervention.SELLER_ACCEPT_OFFER,
            )
        )
        self.assertEqual(accept_low.action, AgentAction.REJECT)
        self.assertEqual(accept_low.price, 25000)

        # 4) SELLER_WALK_AWAY: satıştan çekilir
        walk_dec = agent.decide(
            _make_seller_obs(
                current_seller_offer=25000,
                buyer_offer=20000,
                seller_min_price=19500,
                seller_intervention=PlayerIntervention.SELLER_WALK_AWAY,
            )
        )
        self.assertEqual(walk_dec.action, AgentAction.WALK_AWAY)
        self.assertIsNone(walk_dec.price)


class TestNegotiationSystem(unittest.TestCase):
    def setUp(self) -> None:
        self.negotiation = NegotiationSystem()

    def test_buyer_malformed_prices_corrected(self) -> None:
        state = _make_game_state(budget=26500, seller_offer=26000, buyer_offer=20000)
        malformed_prices: list[object] = [
            -500,
            float("nan"),
            float("inf"),
            "nan",
            None,
            "not_a_number",
            99999,
        ]
        for bad_price in malformed_prices:
            decision = AgentDecision(
                agent="buyer",
                action=AgentAction.COUNTER_OFFER,
                price=bad_price,  # type: ignore[arg-type]
                strategy="balanced",
                reason="Test teklifi",
                message="Test mesajı",
            )
            safe, corrected = self.negotiation.validate_buyer_decision(decision, state)
            self.assertTrue(corrected, f"Expected correction for buyer price={bad_price!r}")
            self.assertIsNotNone(safe.price)
            self.assertGreater(safe.price, 0)  # type: ignore[arg-type]
            self.assertLessEqual(safe.price, state.buyer_budget)  # type: ignore[arg-type]

    def test_buyer_accept_above_budget_corrected(self) -> None:
        # Durum A: satıcı teklifi alıcı bütçesinin üstünde -> ACCEPT reddedilip bütçe limitinde COUNTER_OFFER olur
        state_over = _make_game_state(budget=23000, seller_offer=25000, buyer_offer=20000)
        corrupted_accept = AgentDecision(
            agent="buyer",
            action=AgentAction.ACCEPT,
            price=25000,
            strategy="balanced",
            reason="Hatalı kabul",
            message="Kabul",
        )
        safe_over, corrected_over = self.negotiation.validate_buyer_decision(corrupted_accept, state_over)
        self.assertTrue(corrected_over)
        self.assertEqual(safe_over.action, AgentAction.COUNTER_OFFER)
        self.assertEqual(safe_over.price, 23000)

        # Durum B: satıcı teklifi bütçe içinde ama karar fiyatı bütçe üstünde -> satıcı teklifine düzeltilir
        state_ok = _make_game_state(budget=25000, seller_offer=24000, buyer_offer=20000)
        mismatched_accept = AgentDecision(
            agent="buyer",
            action=AgentAction.ACCEPT,
            price=35000,
            strategy="balanced",
            reason="Yanlış fiyatlı kabul",
            message="Kabul",
        )
        safe_ok, corrected_ok = self.negotiation.validate_buyer_decision(mismatched_accept, state_ok)
        self.assertTrue(corrected_ok)
        self.assertEqual(safe_ok.action, AgentAction.ACCEPT)
        self.assertEqual(safe_ok.price, 24000)
        self.assertLessEqual(safe_ok.price, state_ok.buyer_budget)  # type: ignore[arg-type]

    def test_buyer_invalid_action_and_walk_away_cleanup(self) -> None:
        state = _make_game_state(budget=26500, seller_offer=26000, buyer_offer=None)
        invalid_action = AgentDecision(
            agent="buyer",
            action="fly_away",  # type: ignore[arg-type]
            price=20000,
            strategy="balanced",
            reason="Geçersiz aksiyon",
            message="Mesaj",
        )
        safe, corrected = self.negotiation.validate_buyer_decision(invalid_action, state)
        self.assertTrue(corrected)
        self.assertEqual(safe.action, AgentAction.MAKE_OFFER)
        self.assertEqual(safe.price, 20000)

        walk_with_price = AgentDecision(
            agent="buyer",
            action=AgentAction.WALK_AWAY,
            price=18000,
            strategy="walk_away",
            reason="Çekiliyorum",
            message="Çekiliyorum",
        )
        safe_walk, corrected_walk = self.negotiation.validate_buyer_decision(walk_with_price, state)
        self.assertTrue(corrected_walk)
        self.assertEqual(safe_walk.action, AgentAction.WALK_AWAY)
        self.assertIsNone(safe_walk.price)

    def test_seller_malformed_prices_below_min_and_above_current_ask(self) -> None:
        state = _make_game_state(
            budget=26500,
            seller_offer=24000,
            buyer_offer=21000,
            seller_min_price=19500,
        )
        buyer_decision = AgentDecision(
            agent="buyer",
            action=AgentAction.COUNTER_OFFER,
            price=21000,
            strategy="balanced",
            reason="Alıcı teklifi",
            message="21.000 TL veriyorum",
        )

        # Negatif, NaN, None, taban altı (<19500), mevcut satış fiyatı üstü (>24000)
        bad_seller_prices: list[tuple[object, int]] = [
            (-1000, 24000),
            (float("nan"), 24000),
            (None, 24000),
            (15000, 19500),
            (25500, 24000),
        ]
        for bad_price, expected_price in bad_seller_prices:
            decision = AgentDecision(
                agent="seller",
                action=AgentAction.COUNTER_OFFER,
                price=bad_price,  # type: ignore[arg-type]
                strategy="professional",
                reason="Bozuk satıcı kararı",
                message="Test",
            )
            safe, corrected = self.negotiation.validate_seller_decision(
                decision, state, buyer_decision
            )
            self.assertTrue(corrected, f"Expected correction for seller price={bad_price!r}")
            self.assertEqual(safe.price, expected_price)
            self.assertGreaterEqual(safe.price, 19500)  # type: ignore[arg-type]
            self.assertLessEqual(safe.price, 24000)  # type: ignore[arg-type]

        # REJECT içinde mevcut fiyat üstü veya taban altı da düzeltilir
        reject_above_ask = AgentDecision(
            agent="seller",
            action=AgentAction.REJECT,
            price=28000,
            strategy="stubborn",
            reason="Yüksek ret",
            message="Test",
        )
        safe_rej, corr_rej = self.negotiation.validate_seller_decision(
            reject_above_ask, state, buyer_decision
        )
        self.assertTrue(corr_rej)
        self.assertEqual(safe_rej.price, 24000)

    def test_seller_accept_below_min_price_and_invalid_action_corrected(self) -> None:
        state = _make_game_state(
            budget=26500,
            seller_offer=24000,
            buyer_offer=16000,
            seller_min_price=19500,
        )
        low_buyer_decision = AgentDecision(
            agent="buyer",
            action=AgentAction.COUNTER_OFFER,
            price=16000,
            strategy="aggressive",
            reason="Düşük teklif",
            message="16.000 TL",
        )
        corrupted_seller_accept = AgentDecision(
            agent="seller",
            action=AgentAction.ACCEPT,
            price=16000,
            strategy="helpful",
            reason="Hatalı kabul",
            message="Kabul",
        )
        safe, corrected = self.negotiation.validate_seller_decision(
            corrupted_seller_accept, state, low_buyer_decision
        )
        self.assertTrue(corrected)
        self.assertEqual(safe.action, AgentAction.COUNTER_OFFER)
        self.assertEqual(safe.price, 19500)

        # Geçersiz aksiyon dizesi COUNTER_OFFER'a çevrilir
        bad_action_decision = AgentDecision(
            agent="seller",
            action="INVALID_SELLER_ACTION",  # type: ignore[arg-type]
            price=22000,
            strategy="professional",
            reason="Bozuk aksiyon",
            message="Test",
        )
        safe_act, corr_act = self.negotiation.validate_seller_decision(
            bad_action_decision, state, low_buyer_decision
        )
        self.assertTrue(corr_act)
        self.assertEqual(safe_act.action, AgentAction.COUNTER_OFFER)
        self.assertEqual(safe_act.price, 22000)

    def test_check_convergence_boundaries(self) -> None:
        self.assertIsNone(self.negotiation.check_convergence(None, 22000, 19500, 26500))
        self.assertIsNone(self.negotiation.check_convergence(21000, 22000, 19500, 26500))
        # Alıcı teklifi satıcının güncel fiyatını aşsa bile anlaşma fiyatı satıcı teklifinin üstüne çıkmaz
        self.assertEqual(
            self.negotiation.check_convergence(20000, 19800, 19500, 26500),
            19800,
        )
        self.assertEqual(
            self.negotiation.check_convergence(23000, 21000, 19500, 26500),
            21000,
        )
        # Satıcı teklifi taban fiyat altındaysa veya bütçeyi aşıyorsa uzlaşı oluşmaz
        self.assertIsNone(self.negotiation.check_convergence(20000, 19000, 19500, 26500))
        self.assertIsNone(self.negotiation.check_convergence(27000, 26800, 19500, 26500))
        self.assertIsNone(self.negotiation.check_convergence(23000, 21000, 25000, 24000))
        self.assertFalse(
            math.isnan(float(self.negotiation.check_convergence(22000, 22000, 19500, 26500) or 0))
        )

    def test_seller_accept_capped_at_current_ask_and_budget_protected(self) -> None:
        # Durum A: Alıcı satıcının istediği 19.800 TL'den yüksek (20.000 TL) teklif verirse
        # ACCEPT fiyatı 19.800 TL ile sınırlandırılmalıdır.
        state = _make_game_state(
            budget=26500,
            seller_offer=19800,
            buyer_offer=20000,
            seller_min_price=19500,
        )
        high_buyer_decision = AgentDecision(
            agent="buyer",
            action=AgentAction.COUNTER_OFFER,
            price=20000,
            strategy="balanced",
            reason="Yüksek teklif",
            message="20.000 TL veriyorum",
        )
        seller_accept_high = AgentDecision(
            agent="seller",
            action=AgentAction.ACCEPT,
            price=20000,
            strategy="cunning",
            reason="Alıcı teklifi kabul",
            message="Kabul",
        )
        safe, corrected = self.negotiation.validate_seller_decision(
            seller_accept_high, state, high_buyer_decision
        )
        self.assertTrue(corrected)
        self.assertEqual(safe.action, AgentAction.ACCEPT)
        self.assertEqual(safe.price, 19800)

        # Durum B: min(buyer_price, current_ask) alıcı bütçesini aşıyorsa ACCEPT engellenir
        over_budget_state = _make_game_state(
            budget=22000,
            seller_offer=24000,
            buyer_offer=25000,
            seller_min_price=19500,
        )
        over_buyer_decision = AgentDecision(
            agent="buyer",
            action=AgentAction.COUNTER_OFFER,
            price=25000,
            strategy="balanced",
            reason="Bütçe aşan hatalı teklif",
            message="25.000 TL",
        )
        seller_accept_over = AgentDecision(
            agent="seller",
            action=AgentAction.ACCEPT,
            price=24000,
            strategy="professional",
            reason="Kabul",
            message="Kabul",
        )
        safe_over, corrected_over = self.negotiation.validate_seller_decision(
            seller_accept_over, over_budget_state, over_buyer_decision
        )
        self.assertTrue(corrected_over)
        self.assertEqual(safe_over.action, AgentAction.COUNTER_OFFER)
        self.assertEqual(safe_over.price, 24000)


if __name__ == "__main__":
    unittest.main()
