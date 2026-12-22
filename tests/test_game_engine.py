"""Entegrasyon testleri: GameEngine yaşam döngüsü, müdahaleler, seed ve sıfırlama."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from game_engine import GameEngine
from models import (
    AgentAction,
    AgentDecision,
    BuyerStrategy,
    Difficulty,
    EndingType,
    InspectionType,
    PlayerIntervention,
    PlayerRole,
    ScoringEventType,
    SellerPersonality,
)


class TestGameEngine(unittest.TestCase):
    def test_actual_defect_immutable_from_turn_zero_to_end(self) -> None:
        scenarios = [
            ("smartphone_pro14", None, InspectionType.NONE),
            ("smartphone_pro14", None, InspectionType.DETAILED),
            ("laptop_ultrabook", "laptop_thermal_throttling", InspectionType.NONE),
            ("laptop_ultrabook", "laptop_thermal_throttling", InspectionType.QUICK),
            ("laptop_ultrabook", "laptop_thermal_throttling", InspectionType.DETAILED),
        ]
        for product_id, forced_defect, inspection_type in scenarios:
            engine = GameEngine(
                product_id=product_id,
                difficulty=Difficulty.MEDIUM,
                inspection_type=inspection_type,
                seller_personality=SellerPersonality.PROFESSIONAL,
                buyer_strategy=BuyerStrategy.BALANCED,
                seed=77,
                forced_defect=forced_defect,
            )
            assert engine.state.product is not None
            initial_defect = copy.deepcopy(engine.state.product.actual_defect)

            # Oyun ortasında inceleme ve strateji değişimleri gerçek kusuru asla değiştirmemeli
            engine.step_round()
            self.assertEqual(engine.state.product.actual_defect, initial_defect)

            if not engine.state.game_over:
                engine.perform_inspection(InspectionType.QUICK)
                self.assertEqual(engine.state.product.actual_defect, initial_defect)
                engine.set_strategy(BuyerStrategy.AGGRESSIVE)
                engine.step_round(intervention=PlayerIntervention.PERSUADE_SELLER)
                self.assertEqual(engine.state.product.actual_defect, initial_defect)

            if not engine.state.game_over:
                engine.perform_inspection(InspectionType.DETAILED)
                self.assertEqual(engine.state.product.actual_defect, initial_defect)

            engine.run_auto_simulation()
            self.assertEqual(engine.state.product.actual_defect, initial_defect)

    def test_max_rounds_enforced_and_no_infinite_loops(self) -> None:
        configs = [
            ("smartphone_pro14", Difficulty.HARD, SellerPersonality.STUBBORN, BuyerStrategy.PATIENT, 11),
            ("laptop_ultrabook", Difficulty.MEDIUM, SellerPersonality.CUNNING, BuyerStrategy.AGGRESSIVE, 22),
            ("headphones_anc", Difficulty.EASY, SellerPersonality.HELPFUL, BuyerStrategy.BALANCED, 33),
            ("console_ps5", Difficulty.HARD, SellerPersonality.PROFESSIONAL, BuyerStrategy.PERSUASIVE, 44),
        ]
        for prod, diff, pers, strat, seed in configs:
            engine = GameEngine(
                product_id=prod,
                difficulty=diff,
                inspection_type=InspectionType.NONE,
                seller_personality=pers,
                buyer_strategy=strat,
                seed=seed,
            )
            self.assertEqual(engine.state.max_rounds, 10)
            # Güvenlik tavanı ile sonsuz döngü olmadığını doğrula
            state = engine.run_auto_simulation(max_steps=25)
            self.assertTrue(state.game_over)
            self.assertIsNotNone(state.ending_type)
            self.assertLessEqual(state.negotiation_round, 10)
            self.assertLessEqual(len(state.turn_history), 10)

    def test_seed_reproducibility(self) -> None:
        # Açık ve örtülü (seed'e bağlı kişilik + kusur) kurulumların ikisini de test et
        for personality, forced in (
            (SellerPersonality.PROFESSIONAL, None),
            (None, None),
        ):
            kwargs = {
                "product_id": "laptop_ultrabook",
                "difficulty": Difficulty.MEDIUM,
                "inspection_type": InspectionType.QUICK,
                "seller_personality": personality,
                "buyer_strategy": BuyerStrategy.BALANCED,
                "seed": 2025,
            }
            if forced is not None:
                kwargs["forced_defect"] = forced

            engine_a = GameEngine(**kwargs)  # type: ignore[arg-type]
            engine_b = GameEngine(**kwargs)  # type: ignore[arg-type]

            state_a = engine_a.run_auto_simulation()
            state_b = engine_b.run_auto_simulation()

            self.assertEqual(state_a.seller_personality, state_b.seller_personality)
            assert state_a.product is not None and state_b.product is not None
            self.assertEqual(state_a.product.actual_defect, state_b.product.actual_defect)
            self.assertEqual(state_a.initial_price, state_b.initial_price)
            self.assertEqual(state_a.final_price, state_b.final_price)
            self.assertEqual(state_a.ending_type, state_b.ending_type)
            self.assertEqual(state_a.buyer_patience, state_b.buyer_patience)
            self.assertEqual(state_a.seller_trust, state_b.seller_trust)
            self.assertEqual(state_a.price_history, state_b.price_history)
            self.assertEqual(state_a.chat_log, state_b.chat_log)
            assert state_a.analysis is not None and state_b.analysis is not None
            self.assertEqual(
                state_a.analysis.performance_score,
                state_b.analysis.performance_score,
            )

    def test_player_interventions_visibly_affect_decisions_and_flow(self) -> None:
        def _new_engine(
            inspection: InspectionType = InspectionType.NONE,
            forced_defect: str | None = None,
        ) -> GameEngine:
            return GameEngine(
                product_id="smartphone_pro14",
                difficulty=Difficulty.MEDIUM,
                inspection_type=inspection,
                seller_personality=SellerPersonality.PROFESSIONAL,
                buyer_strategy=BuyerStrategy.BALANCED,
                seed=42,
                forced_defect=forced_defect,
            )

        baseline = _new_engine()
        base_turn = baseline.step_round()
        assert base_turn is not None

        # 1) MORE_AGGRESSIVE
        aggr = _new_engine()
        aggr_turn = aggr.step_round(intervention=PlayerIntervention.MORE_AGGRESSIVE)
        assert aggr_turn is not None
        self.assertEqual(aggr.state.selected_strategy, BuyerStrategy.AGGRESSIVE)
        self.assertEqual(aggr_turn.buyer_decision.strategy, BuyerStrategy.AGGRESSIVE.value)
        self.assertIn(ScoringEventType.AGGRESSIVE_PRESSURE, aggr_turn.scoring_events)
        self.assertLess(aggr_turn.buyer_offer, base_turn.buyer_offer)  # type: ignore[arg-type]
        self.assertLess(aggr_turn.seller_trust_after, base_turn.seller_trust_after)

        # 2) BE_PATIENT
        patient = _new_engine()
        patient_turn = patient.step_round(intervention=PlayerIntervention.BE_PATIENT)
        assert patient_turn is not None
        self.assertEqual(patient.state.selected_strategy, BuyerStrategy.PATIENT)
        self.assertEqual(patient_turn.buyer_decision.strategy, BuyerStrategy.PATIENT.value)
        self.assertIn(ScoringEventType.PATIENT_APPROACH, patient_turn.scoring_events)
        self.assertGreater(patient_turn.buyer_patience_after, base_turn.buyer_patience_after)
        self.assertNotEqual(patient_turn.buyer_offer, base_turn.buyer_offer)

        # 3) PERSUADE_SELLER
        persuade = _new_engine()
        persuade_turn = persuade.step_round(intervention=PlayerIntervention.PERSUADE_SELLER)
        assert persuade_turn is not None
        self.assertEqual(persuade.state.selected_strategy, BuyerStrategy.PERSUASIVE)
        self.assertEqual(persuade_turn.buyer_decision.action, AgentAction.PERSUADE)
        self.assertIn(ScoringEventType.RESPECTFUL_PERSUASION, persuade_turn.scoring_events)
        self.assertGreater(persuade_turn.seller_trust_after, base_turn.seller_trust_after)
        self.assertLess(persuade_turn.seller_offer, base_turn.seller_offer)

        # 4) INSPECT_DETAILED (tur içi ve tur öncesi modlar)
        insp_round = _new_engine(forced_defect="smartphone_charging_port_loose")
        insp_turn = insp_round.step_round(intervention=PlayerIntervention.INSPECT_DETAILED)
        assert insp_turn is not None
        self.assertEqual(insp_round.state.inspection_status, InspectionType.DETAILED)
        self.assertEqual(len(insp_round.state.detected_defects), 1)
        self.assertIn(("inspection", "detailed"), insp_round.state.applied_scoring_events)
        self.assertLess(insp_turn.buyer_offer, base_turn.buyer_offer)  # type: ignore[arg-type]

        insp_pre = _new_engine(forced_defect="smartphone_charging_port_loose")
        ret_pre = insp_pre.apply_player_intervention(
            PlayerIntervention.INSPECT_DETAILED, execute_round=False
        )
        self.assertIsNone(ret_pre)
        self.assertEqual(insp_pre.state.negotiation_round, 0)
        self.assertEqual(insp_pre.state.inspection_status, InspectionType.DETAILED)
        self.assertEqual(len(insp_pre.state.detected_defects), 1)

        # 5) ACCEPT_CURRENT
        accept_eng = _new_engine()
        accept_turn = accept_eng.step_round(intervention=PlayerIntervention.ACCEPT_CURRENT)
        assert accept_turn is not None
        self.assertEqual(accept_turn.buyer_decision.action, AgentAction.ACCEPT)
        self.assertTrue(accept_eng.state.purchased)
        self.assertTrue(accept_eng.state.game_over)
        self.assertEqual(accept_eng.state.final_price, accept_eng.state.initial_price)

        # 6) WALK_AWAY
        walk_eng = _new_engine()
        walk_turn = walk_eng.step_round(intervention=PlayerIntervention.WALK_AWAY)
        assert walk_turn is not None
        self.assertEqual(walk_turn.buyer_decision.action, AgentAction.WALK_AWAY)
        self.assertTrue(walk_eng.state.walked_away)
        self.assertTrue(walk_eng.state.game_over)
        self.assertFalse(walk_eng.state.purchased)
        self.assertEqual(walk_eng.state.ending_type, EndingType.NO_AGREEMENT)

    def test_difficulty_comparison_easy_vs_hard(self) -> None:
        easy_engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.PROFESSIONAL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
        )
        hard_engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.HARD,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.PROFESSIONAL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
        )

        easy_r1 = easy_engine.step_round()
        hard_r1 = hard_engine.step_round()
        assert easy_r1 is not None and hard_r1 is not None

        # İlk turda EASY satıcısı daha fazla indirim yapar ve sabır daha yavaş düşer
        self.assertLess(easy_r1.seller_offer, hard_r1.seller_offer)
        self.assertGreater(easy_r1.buyer_patience_after, hard_r1.buyer_patience_after)

        easy_end = easy_engine.run_auto_simulation()
        hard_end = hard_engine.run_auto_simulation()
        self.assertTrue(easy_end.purchased and hard_end.purchased)
        assert easy_end.final_price is not None and hard_end.final_price is not None
        self.assertLess(easy_end.final_price, hard_end.final_price)
        self.assertGreater(easy_end.buyer_patience, hard_end.buyer_patience)

    def test_reset_completely_isolates_new_game_state(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.PROFESSIONAL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
        )
        engine.queue_intervention(PlayerIntervention.PERSUADE_SELLER)
        engine.step_round()
        engine.run_auto_simulation()

        self.assertTrue(engine.state.game_over)
        self.assertIsNotNone(engine.state.analysis)
        self.assertGreater(len(engine.state.turn_history), 0)
        self.assertGreater(len(engine.state.chat_log), 1)
        self.assertGreater(len(engine.state.price_history), 1)
        self.assertGreater(len(engine.state.applied_scoring_events), 0)

        new_state = engine.reset(
            product_id="console_ps5",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.HELPFUL,
            buyer_strategy=BuyerStrategy.PATIENT,
            seed=99,
            forced_defect=None,
        )

        self.assertIs(engine.state, new_state)
        self.assertEqual(new_state.buyer_patience, 100)
        self.assertEqual(new_state.seller_trust, 50)
        self.assertEqual(new_state.negotiation_round, 0)
        self.assertEqual(new_state.max_rounds, 10)
        self.assertFalse(new_state.purchased)
        self.assertFalse(new_state.game_over)
        self.assertIsNone(new_state.ending_type)
        self.assertIsNone(new_state.final_price)
        self.assertFalse(new_state.walked_away)
        self.assertFalse(new_state.seller_walked_away)
        self.assertEqual(new_state.buyer_offers_count, 0)
        self.assertEqual(new_state.consecutive_rejections, 0)
        self.assertEqual(new_state.detected_defects, [])
        self.assertEqual(new_state.inspection_hints, [])
        self.assertEqual(new_state.applied_scoring_events, set())
        self.assertEqual(new_state.applied_interventions, [])
        self.assertIsNone(new_state.pending_intervention)
        self.assertEqual(new_state.turn_history, [])
        self.assertEqual(len(new_state.price_history), 1)
        self.assertEqual(len(new_state.chat_log), 1)
        self.assertIsNone(new_state.last_buyer_decision)
        self.assertIsNone(new_state.last_seller_decision)
        self.assertIsNone(new_state.analysis)
        self.assertIsNone(new_state.buyer_offer)
        assert new_state.product is not None
        self.assertEqual(new_state.product.id, "console_ps5")
        self.assertIsNone(new_state.product.actual_defect)

    def test_post_game_over_calls_safely_noop(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
        )
        engine.run_auto_simulation()
        self.assertTrue(engine.state.game_over)

        snapshot = (
            engine.state.negotiation_round,
            len(engine.state.chat_log),
            len(engine.state.price_history),
            len(engine.state.turn_history),
            engine.state.buyer_patience,
            engine.state.seller_trust,
            engine.state.buyer_budget,
            engine.state.final_price,
            engine.state.ending_type,
            engine.state.inspection_status,
            list(engine.state.detected_defects),
            set(engine.state.applied_scoring_events),
            engine.state.selected_strategy,
            engine.state.pending_intervention,
        )

        self.assertIsNone(engine.step_round())
        self.assertIsNone(engine.step_round(intervention=PlayerIntervention.WALK_AWAY))
        self.assertIsNone(
            engine.apply_player_intervention(PlayerIntervention.MORE_AGGRESSIVE, execute_round=True)
        )
        self.assertIsNone(
            engine.apply_player_intervention(PlayerIntervention.INSPECT_DETAILED, execute_round=False)
        )
        insp_summary = engine.perform_inspection(InspectionType.DETAILED)
        self.assertEqual(insp_summary["status"], snapshot[9])
        engine.set_strategy(BuyerStrategy.AGGRESSIVE)
        engine.queue_intervention(PlayerIntervention.BE_PATIENT)

        after = (
            engine.state.negotiation_round,
            len(engine.state.chat_log),
            len(engine.state.price_history),
            len(engine.state.turn_history),
            engine.state.buyer_patience,
            engine.state.seller_trust,
            engine.state.buyer_budget,
            engine.state.final_price,
            engine.state.ending_type,
            engine.state.inspection_status,
            list(engine.state.detected_defects),
            set(engine.state.applied_scoring_events),
            engine.state.selected_strategy,
            engine.state.pending_intervention,
        )
        self.assertEqual(after, snapshot)

    def test_final_price_never_exceeds_seller_offer_when_buyer_offers_higher(self) -> None:
        from unittest.mock import patch
        from models import AgentDecision

        # Senaryo 1: Seller ACCEPT döndürse bile final_price güncel seller_offer'ı (22.000) aşmaz
        engine_accept = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.PROFESSIONAL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
        )
        engine_accept.state.seller_offer = 22000
        engine_accept.state.current_price = 22000

        high_buyer = AgentDecision(
            agent="buyer",
            action=AgentAction.COUNTER_OFFER,
            price=23500,
            strategy="balanced",
            reason="Test yüksek alıcı teklifi",
            message="23.500 TL teklif ediyorum.",
        )
        seller_accept = AgentDecision(
            agent="seller",
            action=AgentAction.ACCEPT,
            price=23500,
            strategy="professional",
            reason="Test satıcı kabulü",
            message="Kabul ediyorum.",
        )
        with (
            patch.object(engine_accept.buyer_agent, "decide", return_value=high_buyer),
            patch.object(engine_accept.seller_agent, "decide", return_value=seller_accept),
        ):
            engine_accept.step_round()

        self.assertTrue(engine_accept.state.purchased)
        self.assertEqual(engine_accept.state.final_price, 22000)
        assert engine_accept.state.product is not None
        self.assertGreaterEqual(
            engine_accept.state.final_price,  # type: ignore[arg-type]
            engine_accept.state.product.seller_min_price,
        )
        self.assertLessEqual(
            engine_accept.state.final_price,  # type: ignore[arg-type]
            engine_accept.state.initial_budget,
        )

        # Senaryo 2: Seller COUNTER_OFFER ile alıcı teklifinin altına inerse (21.000 < 23.500)
        # check_convergence orta nokta (22.250) değil satıcı teklifini (21.000) seçer
        engine_conv = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.PROFESSIONAL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
        )
        seller_counter = AgentDecision(
            agent="seller",
            action=AgentAction.COUNTER_OFFER,
            price=21000,
            strategy="professional",
            reason="Test satıcı karşı teklifi",
            message="21.000 TL olabilir.",
        )
        with (
            patch.object(engine_conv.buyer_agent, "decide", return_value=high_buyer),
            patch.object(engine_conv.seller_agent, "decide", return_value=seller_counter),
        ):
            engine_conv.step_round()

        self.assertTrue(engine_conv.state.purchased)
        self.assertEqual(engine_conv.state.final_price, 21000)

    def test_purchase_confirmation_pause_and_buy_resolves_deal(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            require_purchase_confirmation=True,
        )
        for _ in range(10):
            if engine.state.awaiting_purchase_decision or engine.state.game_over:
                break
            engine.step_round()

        self.assertTrue(engine.state.awaiting_purchase_decision)
        self.assertFalse(engine.state.game_over)
        self.assertFalse(engine.state.purchased)
        pending_price = engine.state.pending_purchase_price
        self.assertIsNotNone(pending_price)
        assert pending_price is not None
        self.assertIsNone(engine.step_round())

        engine.resolve_purchase_decision(buy=True)
        self.assertFalse(engine.state.awaiting_purchase_decision)
        self.assertTrue(engine.state.purchased)
        self.assertTrue(engine.state.game_over)
        self.assertEqual(engine.state.final_price, pending_price)
        self.assertEqual(
            engine.state.buyer_budget, engine.state.initial_budget - pending_price
        )
        self.assertEqual(engine.state.price_history[-1].deal_price, pending_price)
        self.assertIsNotNone(engine.state.analysis)

    def test_purchase_confirmation_decline_ends_without_purchase(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.DETAILED,
            seller_personality=SellerPersonality.STUBBORN,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            require_purchase_confirmation=True,
        )
        for _ in range(10):
            if engine.state.awaiting_purchase_decision or engine.state.game_over:
                break
            engine.step_round()

        self.assertTrue(engine.state.awaiting_purchase_decision)
        engine.resolve_purchase_decision(buy=False)
        self.assertFalse(engine.state.awaiting_purchase_decision)
        self.assertFalse(engine.state.purchased)
        self.assertTrue(engine.state.walked_away)
        self.assertTrue(engine.state.game_over)
        self.assertEqual(engine.state.buyer_budget, engine.state.initial_budget)
        self.assertIn(
            engine.state.ending_type,
            (EndingType.SMART_SHOPPING, EndingType.NO_AGREEMENT),
        )

    def test_purchase_confirmation_at_max_rounds_without_convergence(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.PROFESSIONAL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
            require_purchase_confirmation=True,
        )
        fixed_buyer = AgentDecision(
            agent="buyer",
            action=AgentAction.COUNTER_OFFER,
            price=20000,
            strategy="balanced",
            reason="Sabit teklif",
            message="20.000 TL veriyorum.",
        )
        def _step_seller(obs):  # type: ignore[no-untyped-def]
            price = 26000 - (250 * obs.negotiation_round)
            return AgentDecision(
                agent="seller",
                action=AgentAction.COUNTER_OFFER,
                price=price,
                strategy="professional",
                reason="Kademeli küçük indirim",
                message=f"{price} TL istiyorum.",
            )

        with (
            patch.object(engine.buyer_agent, "decide", return_value=fixed_buyer),
            patch.object(engine.seller_agent, "decide", side_effect=_step_seller),
        ):
            for _ in range(10):
                engine.step_round()

        self.assertEqual(engine.state.negotiation_round, 10)
        self.assertGreater(engine.state.buyer_patience, 0)
        self.assertTrue(engine.state.awaiting_purchase_decision)
        self.assertEqual(engine.state.pending_purchase_price, 23500)
        self.assertFalse(engine.state.game_over)

        engine.resolve_purchase_decision(buy=False)
        self.assertTrue(engine.state.game_over)
        self.assertFalse(engine.state.purchased)
        self.assertEqual(engine.state.ending_type, EndingType.NO_AGREEMENT)

    def test_seller_role_with_tit_for_tat_buyer_reciprocity(self) -> None:
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.PROFESSIONAL,
            buyer_strategy=BuyerStrategy.TIT_FOR_TAT,
            seed=42,
            forced_defect=None,
            player_role=PlayerRole.SELLER,
        )
        self.assertEqual(engine.state.player_role, PlayerRole.SELLER)
        initial_ask = engine.state.seller_offer

        # Tur 1: Oyuncu (Satıcı) fiyatı sert korur -> REJECT ve sıfır indirim
        t1 = engine.step_round(intervention=PlayerIntervention.SELLER_HOLD_FIRM)
        assert t1 is not None
        self.assertEqual(t1.buyer_decision.metadata.get("tft_mode"), "opening")
        self.assertIsNotNone(t1.seller_decision)
        assert t1.seller_decision is not None
        self.assertEqual(t1.seller_decision.action, AgentAction.REJECT)
        self.assertEqual(t1.seller_offer, initial_ask)
        self.assertEqual(engine.state.last_seller_action, AgentAction.REJECT)
        self.assertEqual(engine.state.last_seller_concession, 0)

        # Tur 2: AI Alıcı Tur 1 direncini sert ("firm") aynalar; Satıcı makul indirim yapar
        t2 = engine.step_round(intervention=PlayerIntervention.SELLER_OFFER_CONCESSION)
        assert t2 is not None
        self.assertEqual(t2.buyer_decision.metadata.get("tft_mode"), "firm")
        self.assertEqual(t2.buyer_decision.action, AgentAction.COUNTER_OFFER)
        self.assertIsNotNone(t2.seller_decision)
        assert t2.seller_decision is not None
        self.assertEqual(t2.seller_decision.action, AgentAction.COUNTER_OFFER)
        self.assertLess(t2.seller_offer, initial_ask)
        self.assertGreater(engine.state.last_seller_concession, 0)

        # Tur 3: AI Alıcı Tur 2'deki makul indirimi yapıcı ("cooperative") aynalar
        t3 = engine.step_round()
        assert t3 is not None
        self.assertEqual(t3.buyer_decision.metadata.get("tft_mode"), "cooperative")
        self.assertEqual(t3.buyer_decision.action, AgentAction.PERSUADE)

    def test_seller_role_disclose_defect_and_final_sell_decline_decision(self) -> None:
        # Kusuru şeffaf paylaşma gerçek kusuru alıcıya açar ve güveni artırır
        engine = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.MEDIUM,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.PROFESSIONAL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect="smartphone_charging_port_loose",
            require_purchase_confirmation=True,
            player_role=PlayerRole.SELLER,
        )
        t1 = engine.step_round(intervention=PlayerIntervention.SELLER_DISCLOSE_DEFECT)
        assert t1 is not None
        self.assertEqual(engine.state.inspection_status, InspectionType.DETAILED)
        self.assertEqual(len(engine.state.detected_defects), 1)
        self.assertEqual(
            engine.state.detected_defects[0].code, "smartphone_charging_port_loose"
        )
        self.assertGreater(engine.state.seller_trust, 50)

        # Satıcı rolünde konuşma sonu onay beklemesi -> Satıştan Vazgeç (buy=False)
        engine_decline = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.HELPFUL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
            require_purchase_confirmation=True,
            player_role=PlayerRole.SELLER,
        )
        for _ in range(10):
            if engine_decline.state.awaiting_purchase_decision or engine_decline.state.game_over:
                break
            engine_decline.step_round()

        self.assertTrue(engine_decline.state.awaiting_purchase_decision)
        engine_decline.resolve_purchase_decision(buy=False)
        self.assertTrue(engine_decline.state.game_over)
        self.assertFalse(engine_decline.state.purchased)
        self.assertTrue(engine_decline.state.seller_walked_away)
        self.assertEqual(engine_decline.state.ending_type, EndingType.NO_AGREEMENT)

        # Satıcı rolünde konuşma sonu onay -> Ürünü Sat (buy=True)
        engine_sell = GameEngine(
            product_id="smartphone_pro14",
            difficulty=Difficulty.EASY,
            inspection_type=InspectionType.NONE,
            seller_personality=SellerPersonality.HELPFUL,
            buyer_strategy=BuyerStrategy.BALANCED,
            seed=42,
            forced_defect=None,
            require_purchase_confirmation=True,
            player_role=PlayerRole.SELLER,
        )
        for _ in range(10):
            if engine_sell.state.awaiting_purchase_decision or engine_sell.state.game_over:
                break
            engine_sell.step_round()

        self.assertTrue(engine_sell.state.awaiting_purchase_decision)
        expected_price = engine_sell.state.pending_purchase_price
        engine_sell.resolve_purchase_decision(buy=True)
        self.assertTrue(engine_sell.state.game_over)
        self.assertTrue(engine_sell.state.purchased)
        self.assertEqual(engine_sell.state.final_price, expected_price)


if __name__ == "__main__":
    unittest.main()
