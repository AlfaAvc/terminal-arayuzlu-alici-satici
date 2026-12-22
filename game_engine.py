"""Ana oyun döngüsü, durum yönetimi ve ajan orkestrasyon motoru."""

from __future__ import annotations

import random
from typing import Any, Optional

from analysis_engine import AnalysisEngine
from buyer_agent import BuyerAgent
from endings import EndingManager
from models import (
    AgentAction,
    BuyerObservation,
    BuyerStrategy,
    ChatMessage,
    Defect,
    DefectSeverity,
    Difficulty,
    EndingType,
    GameAnalysis,
    GameState,
    InspectionType,
    PlayerIntervention,
    PlayerRole,
    PricePoint,
    ScoringEventType,
    SellerObservation,
    SellerPersonality,
    TurnRecord,
)
from negotiation import NegotiationSystem
from product_data import _UNSET, create_product_instance
from scoring import ScoringSystem
from seller_agent import SellerAgent

_INTERVENTION_TEXTS = {
    PlayerIntervention.MORE_AGGRESSIVE: "Oyuncu müdahalesi: Daha agresif bir pazarlık çizgisine geç ve fiyatı aşağı çekmeye zorla.",
    PlayerIntervention.BE_PATIENT: "Oyuncu müdahalesi: Sakin ve sabırlı kal, satıcıyla yapıcı zemini koru.",
    PlayerIntervention.PERSUADE_SELLER: "Oyuncu müdahalesi: Somut gerekçelerle ve nazikçe satıcıyı ikna etmeye çalış.",
    PlayerIntervention.INSPECT_DETAILED: "Oyuncu müdahalesi: Teklif vermeden önce ürüne detaylı teknik inceleme uygula.",
    PlayerIntervention.ACCEPT_CURRENT: "Oyuncu müdahalesi: Bütçe sınırları dahilindeyse mevcut satıcı teklifini kabul et.",
    PlayerIntervention.WALK_AWAY: "Oyuncu müdahalesi: Pazarlığı sonlandırıp masadan çekil.",
    PlayerIntervention.SELLER_HOLD_FIRM: "Oyuncu (Satıcı) müdahalesi: Mevcut satış fiyatını koru ve taviz verme.",
    PlayerIntervention.SELLER_OFFER_CONCESSION: "Oyuncu (Satıcı) müdahalesi: Orta yolu bulmak için alıcıya makul bir indirim sun.",
    PlayerIntervention.SELLER_JUSTIFY_VALUE: "Oyuncu (Satıcı) müdahalesi: Ürünün donanımını, kondisyonunu ve piyasa değerini savun.",
    PlayerIntervention.SELLER_DISCLOSE_DEFECT: "Oyuncu (Satıcı) müdahalesi: Üründeki olası kusur durumunu şeffaf biçimde alıcıyla paylaş.",
    PlayerIntervention.SELLER_ACCEPT_OFFER: "Oyuncu (Satıcı) müdahalesi: Alıcının mevcut teklifini kabul edip satışı onayla.",
    PlayerIntervention.SELLER_WALK_AWAY: "Oyuncu (Satıcı) müdahalesi: Satıştan vazgeçip pazarlık masasından çekil.",
}

_TL = lambda val: f"{val:,} TL".replace(",", ".")


class GameEngine:
    """AI Pazarlık Arenası çekirdek oyun ve ajan orkestrasyon motoru."""

    def __init__(
        self,
        product_id: str = "smartphone_pro14",
        difficulty: Difficulty = Difficulty.MEDIUM,
        inspection_type: InspectionType = InspectionType.NONE,
        seller_personality: Optional[SellerPersonality] = None,
        buyer_strategy: BuyerStrategy = BuyerStrategy.BALANCED,
        seed: Optional[int] = None,
        forced_defect: Any = _UNSET,
        defect_probability: float = 0.65,
        require_purchase_confirmation: bool = False,
        player_role: PlayerRole = PlayerRole.BUYER,
    ) -> None:
        self._defaults = dict(
            product_id=product_id, difficulty=difficulty, inspection_type=inspection_type,
            seller_personality=seller_personality, buyer_strategy=buyer_strategy, seed=seed,
            forced_defect=forced_defect, defect_probability=defect_probability,
            require_purchase_confirmation=require_purchase_confirmation, player_role=player_role,
        )
        self._require_purchase_confirmation = require_purchase_confirmation
        self.scoring_system = ScoringSystem()
        self.ending_manager = EndingManager()
        self.negotiation_system = NegotiationSystem()
        self.analysis_engine = AnalysisEngine()
        self.reset()

    def _add_chat(self, rnd: int, sender: str, title: str, text: str, reason: str, badge: str, price: Optional[int] = None) -> None:
        self.state.chat_log.append(ChatMessage(rnd, sender, title, text, reason, price, badge))

    def _register_defect(self, defect: Defect) -> None:
        if not any(d.code == defect.code for d in self.state.detected_defects):
            self.state.detected_defects.append(defect)
        if defect.quick_hint and defect.quick_hint not in self.state.inspection_hints:
            self.state.inspection_hints.append(defect.quick_hint)

    def _apply_agreed_price(self, price: int, *, confirm: bool) -> None:
        self.state.current_price = price
        self.state.seller_offer = price
        if confirm:
            self.state.awaiting_purchase_decision = True
            self.state.pending_purchase_price = price
        else:
            self.state.purchased = True
            self.state.final_price = price
            self.state.buyer_budget = max(0, self.state.buyer_budget - price)

    def reset(
        self,
        product_id: Optional[str] = None,
        difficulty: Optional[Difficulty] = None,
        inspection_type: Optional[InspectionType] = None,
        seller_personality: Optional[SellerPersonality] = None,
        buyer_strategy: Optional[BuyerStrategy] = None,
        seed: Optional[int] = None,
        forced_defect: Any = _UNSET,
        defect_probability: Optional[float] = None,
        require_purchase_confirmation: Optional[bool] = None,
        player_role: Optional[PlayerRole] = None,
    ) -> GameState:
        """Oyunu önceki tüm verilerden temizleyerek yeniden başlatır."""
        d = self._defaults
        pid = product_id if product_id is not None else d["product_id"]
        diff = difficulty if difficulty is not None else d["difficulty"]
        insp = inspection_type if inspection_type is not None else d["inspection_type"]
        pers = seller_personality if seller_personality is not None else d["seller_personality"]
        strat = buyer_strategy if buyer_strategy is not None else d["buyer_strategy"]
        rseed = seed if seed is not None else d["seed"]
        fdef = forced_defect if forced_defect is not _UNSET else d["forced_defect"]
        dprob = defect_probability if defect_probability is not None else d["defect_probability"]
        role = player_role if player_role is not None else d["player_role"]
        self._require_purchase_confirmation = (
            require_purchase_confirmation if require_purchase_confirmation is not None else d["require_purchase_confirmation"]
        )

        if pers is None:
            pers = random.Random(rseed).choice(list(SellerPersonality))
        product = create_product_instance(pid, seed=rseed, defect_probability=dprob, forced_defect=fdef)
        self.buyer_agent = BuyerAgent(seed=rseed)
        self.seller_agent = SellerAgent(seed=rseed)

        if role == PlayerRole.SELLER:
            welcome = (
                f"AI Pazarlık Arenası'na hoş geldin! Rolünüz: Satıcı ({pers.display_name}) | "
                f"Ürün: {product.name} ({product.condition}) — Açılış fiyatı: {_TL(product.initial_price)} | "
                f"Taban Fiyatınız: {_TL(product.seller_min_price)} | Rakip Alıcı Stratejisi: {strat.display_name} | "
                f"Zorluk: {diff.display_name}."
            )
        else:
            welcome = (
                f"AI Pazarlık Arenası'na hoş geldin! İncelenen ürün: {product.name} ({product.condition}) "
                f"— Açılış fiyatı: {_TL(product.initial_price)}. Karşındaki satıcı profili: {pers.display_name} "
                f"| Zorluk: {diff.display_name}."
            )

        self.state = GameState(
            buyer_budget=product.buyer_max_budget, buyer_patience=100, seller_trust=50,
            current_price=product.initial_price, buyer_offer=None, seller_offer=product.initial_price,
            negotiation_round=0, max_rounds=10, product_condition=product.condition,
            selected_strategy=strat, inspection_status=InspectionType.NONE,
            product=product, difficulty=diff, seller_personality=pers,
            initial_price=product.initial_price, initial_budget=product.buyer_max_budget,
            seed=rseed, player_role=role,
            price_history=[PricePoint(0, None, product.initial_price, None)],
            chat_log=[ChatMessage(0, "system", "Arena Hakemi", welcome, "Oturum başlatıldı", product.initial_price, "BAŞLANGIÇ")],
        )

        if insp != InspectionType.NONE:
            self.perform_inspection(insp)
        else:
            self.state.inspection_report = "İnceleme yapılmadan pazarlığa başlandı."
        return self.state

    def _inspection_summary(self) -> dict[str, Any]:
        return {
            "status": self.state.inspection_status,
            "detected": list(self.state.detected_defects),
            "report": self.state.inspection_report,
            "hints": list(self.state.inspection_hints),
        }

    def perform_inspection(self, inspection_type: InspectionType) -> dict[str, Any]:
        """Ürüne hızlı veya detaylı inceleme uygular (aynı inceleme iki kez puanlanmaz)."""
        if self.state.game_over:
            return self._inspection_summary()
        if inspection_type == InspectionType.NONE:
            if self.state.inspection_status == InspectionType.NONE:
                self.state.inspection_report = "İnceleme yapılmadan pazarlığa başlandı."
            return self._inspection_summary()
        if inspection_type not in (InspectionType.QUICK, InspectionType.DETAILED):
            raise ValueError(f"Geçersiz inceleme tipi: {inspection_type!r}")

        actual = self.state.product.actual_defect if self.state.product else None
        if inspection_type == InspectionType.QUICK:
            if self.state.inspection_status in (InspectionType.QUICK, InspectionType.DETAILED):
                return self._inspection_summary()
            self.state.inspection_status = InspectionType.QUICK
            self.scoring_system.apply_event(self.state, ScoringEventType.INSPECTION_QUICK, ("inspection", "quick"))
            if actual is None:
                self.state.inspection_report = "Hızlı inceleme tamamlandı. İlk gözlemde belirgin bir kusur izine rastlanmadı."
            else:
                chance = {DefectSeverity.HIGH: 0.80, DefectSeverity.MEDIUM: 0.50, DefectSeverity.LOW: 0.25}[actual.severity]
                if random.Random((self.state.seed or 0) + 7919).random() < chance:
                    self._register_defect(actual)
                    pct = int(round(actual.fair_discount_ratio * 100))
                    self.state.inspection_report = f"Hızlı incelemede bir kusur tespit edildi: {actual.name} ({actual.severity.display_name} seviye, yaklaşık %{pct} indirim gerektirir). İpucu: {actual.quick_hint}"
                else:
                    if actual.severity in (DefectSeverity.MEDIUM, DefectSeverity.HIGH) and actual.quick_hint and actual.quick_hint not in self.state.inspection_hints:
                        self.state.inspection_hints.append(actual.quick_hint)
                    self.state.inspection_report = "Hızlı inceleme tamamlandı. İlk bakışta kesin bir arıza doğrulanamadı; ancak yüzeysel kontrolde gizli bir sorun olasılığı tamamen elenemedi."
            self._add_chat(self.state.negotiation_round, "system", "İnceleme Raporu", self.state.inspection_report, "Hızlı inceleme uygulandı", "HIZLI İNCELEME")
            return self._inspection_summary()

        # DETAILED
        if self.state.inspection_status == InspectionType.DETAILED:
            return self._inspection_summary()
        self.state.inspection_status = InspectionType.DETAILED
        self.scoring_system.apply_event(self.state, ScoringEventType.INSPECTION_DETAILED, ("inspection", "detailed"))
        if actual is None:
            self.state.inspection_report = "Detaylı teknik inceleme tamamlandı. Cihaz tüm donanım ve kozmetik testlerden kusursuz geçti; gizli arıza tespit edilmedi."
        else:
            self._register_defect(actual)
            pct = int(round(actual.fair_discount_ratio * 100))
            self.state.inspection_report = f"Detaylı inceleme tamamlandı — Kusur doğrulandı: {actual.name} [{actual.severity.display_name}]. {actual.description} (Önerilen adil indirim: %{pct})"
        self._add_chat(self.state.negotiation_round, "system", "İnceleme Raporu", self.state.inspection_report, "Detaylı inceleme uygulandı", "DETAYLI İNCELEME")
        return self._inspection_summary()

    def set_strategy(self, strategy: BuyerStrategy) -> None:
        if not self.state.game_over:
            self.state.selected_strategy = strategy

    def queue_intervention(self, intervention: Optional[PlayerIntervention]) -> None:
        if not self.state.game_over:
            self.state.pending_intervention = intervention

    def apply_player_intervention(self, intervention: PlayerIntervention, execute_round: bool = True) -> Optional[TurnRecord]:
        if self.state.game_over:
            return None
        if execute_round:
            return self.step_round(intervention=intervention)
        if intervention == PlayerIntervention.INSPECT_DETAILED:
            if intervention not in self.state.applied_interventions:
                self.state.applied_interventions.append(intervention)
            self.perform_inspection(InspectionType.DETAILED)
        else:
            self.state.pending_intervention = intervention
        return None

    def get_buyer_observation(self, intervention: Optional[PlayerIntervention] = None) -> BuyerObservation:
        product = self.state.product
        if product is None:
            raise RuntimeError("Ürün bilgisi yüklenmeden BuyerObservation oluşturulamaz.")
        ratio = (self.state.last_seller_concession / self.state.initial_price) if self.state.initial_price > 0 else 0.0
        return BuyerObservation(
            product_name=product.name, product_category=product.category, product_condition=self.state.product_condition,
            initial_price=self.state.initial_price, current_price=self.state.current_price,
            buyer_budget=self.state.buyer_budget, target_price=product.buyer_target_price,
            buyer_patience=self.state.buyer_patience, seller_trust=self.state.seller_trust,
            negotiation_round=self.state.negotiation_round, max_rounds=self.state.max_rounds,
            buyer_offer=self.state.buyer_offer, seller_offer=self.state.seller_offer,
            detected_defects=tuple(self.state.detected_defects), selected_strategy=self.state.selected_strategy,
            player_intervention=intervention, difficulty=self.state.difficulty,
            seller_personality=self.state.seller_personality, buyer_offers_count=self.state.buyer_offers_count,
            consecutive_rejections=self.state.consecutive_rejections, inspection_status=self.state.inspection_status,
            seed=self.state.seed, last_seller_action=self.state.last_seller_action,
            last_seller_concession=self.state.last_seller_concession, last_seller_concession_ratio=ratio,
        )

    def _finalize_ending(self, ending: EndingType, rnd: int) -> None:
        self.state.ending_type = ending
        self.state.game_over = True
        self.state.analysis = self.finalize_analysis()
        meta = self.ending_manager.get_ending_metadata(ending)
        suffix = f" Kapanış fiyatı: {_TL(self.state.final_price)}." if (self.state.purchased and self.state.final_price is not None) else ""
        self._add_chat(rnd, "system", "Oyun Sonu", f"{meta['title']}: {meta['description']}{suffix}", meta["subtitle"], meta["badge"], self.state.final_price)

    def step_round(self, intervention: Optional[PlayerIntervention] = None) -> Optional[TurnRecord]:
        """Tek bir pazarlık turunu çalıştırır, doğrular ve puanlar."""
        if self.state.game_over or self.state.awaiting_purchase_decision:
            return None
        if intervention is None and self.state.pending_intervention is not None:
            intervention, self.state.pending_intervention = self.state.pending_intervention, None
        if self.state.negotiation_round >= self.state.max_rounds:
            self._finalize_ending(self.ending_manager.evaluate(self.state) or EndingType.NO_AGREEMENT, self.state.negotiation_round)
            return None

        product = self.state.product
        if product is None:
            raise RuntimeError("Ürün örneği olmadan pazarlık turu ilerletilemez.")

        rnd = self.state.negotiation_round + 1
        self.state.negotiation_round = rnd
        is_seller_role = self.state.player_role == PlayerRole.SELLER
        buyer_iv = None if is_seller_role else intervention
        seller_iv = intervention if is_seller_role else None
        events: list[ScoringEventType] = []

        def score(evt: ScoringEventType, key: tuple[Any, ...]) -> None:
            if self.scoring_system.apply_event(self.state, evt, key):
                events.append(evt)

        # 1) Oyuncu müdahalesi
        if intervention is not None:
            self.state.applied_interventions.append(intervention)
            if buyer_iv == PlayerIntervention.INSPECT_DETAILED:
                self.perform_inspection(InspectionType.DETAILED)
            elif buyer_iv == PlayerIntervention.MORE_AGGRESSIVE:
                self.state.selected_strategy = BuyerStrategy.AGGRESSIVE
            elif buyer_iv == PlayerIntervention.BE_PATIENT:
                self.state.selected_strategy = BuyerStrategy.PATIENT
            elif buyer_iv == PlayerIntervention.PERSUADE_SELLER:
                self.state.selected_strategy = BuyerStrategy.PERSUASIVE
            elif seller_iv == PlayerIntervention.SELLER_DISCLOSE_DEFECT:
                actual = product.actual_defect
                if actual is not None:
                    self._register_defect(actual)
                    pct = int(round(actual.fair_discount_ratio * 100))
                    self.state.inspection_report = f"Satıcı şeffaf biçimde kusuru paylaştı: {actual.name} [{actual.severity.display_name}]. {actual.description} (Önerilen adil indirim: %{pct})"
                else:
                    self.state.inspection_report = "Satıcı ürünün kusursuz olduğunu şeffaf biçimde doğruladı."
                self.state.inspection_status = InspectionType.DETAILED
                self._add_chat(rnd, "system", "Satıcı Beyanı", self.state.inspection_report, "Satıcı ürün durumunu şeffaf biçimde paylaştı", "ŞEFFAF PAYLAŞIM")
                score(ScoringEventType.RESPECTFUL_PERSUASION, ("seller_disclose", "transparent"))

            iv_price = self.state.seller_offer if intervention == PlayerIntervention.ACCEPT_CURRENT else (self.state.buyer_offer if intervention == PlayerIntervention.SELLER_ACCEPT_OFFER else None)
            self._add_chat(rnd, "player", "Oyuncu", _INTERVENTION_TEXTS.get(intervention, intervention.display_name), intervention.display_name, "MÜDAHALE", iv_price)

        # 2) Alıcı kararı + doğrulama + puanlama
        # İPUCU: Ajanlar oyun verisini doğrudan değiştirmez; sadece karar önerir, motor doğrulayıp uygular.
        buyer_dec, _ = self.negotiation_system.validate_buyer_decision(
            self.buyer_agent.decide(self.get_buyer_observation(buyer_iv)), self.state
        )
        score(ScoringEventType.ROUND_ELAPSED, (rnd, ScoringEventType.ROUND_ELAPSED, "round"))

        if buyer_dec.action in (AgentAction.MAKE_OFFER, AgentAction.COUNTER_OFFER, AgentAction.PERSUADE) and buyer_dec.price is not None:
            self.state.buyer_offers_count += 1
            self.state.buyer_offer = buyer_dec.price
            offer_evt = self.scoring_system.classify_buyer_offer(buyer_dec.price, self.state)
            if offer_evt is not None:
                score(offer_evt, (rnd, offer_evt, "buyer_offer"))
        if buyer_dec.action == AgentAction.PERSUADE:
            score(ScoringEventType.RESPECTFUL_PERSUASION, (rnd, ScoringEventType.RESPECTFUL_PERSUASION, "buyer_persuade"))
        if buyer_dec.strategy == BuyerStrategy.AGGRESSIVE.value or buyer_iv == PlayerIntervention.MORE_AGGRESSIVE:
            score(ScoringEventType.AGGRESSIVE_PRESSURE, (rnd, ScoringEventType.AGGRESSIVE_PRESSURE, "buyer_aggressive"))
        if buyer_dec.strategy == BuyerStrategy.PATIENT.value or buyer_iv == PlayerIntervention.BE_PATIENT:
            score(ScoringEventType.PATIENT_APPROACH, (rnd, ScoringEventType.PATIENT_APPROACH, "buyer_patient"))
        if self.state.detected_defects and buyer_dec.action in (AgentAction.MAKE_OFFER, AgentAction.COUNTER_OFFER, AgentAction.PERSUADE):
            for defect in self.state.detected_defects:
                score(ScoringEventType.DEFECT_EVIDENCE, ("defect_evidence", defect.code))
        if buyer_dec.action == AgentAction.WALK_AWAY:
            self.state.walked_away = True

        self._add_chat(rnd, "buyer", "Alıcı Ajan", buyer_dec.message or buyer_dec.reason, buyer_dec.reason, buyer_dec.action.display_name, buyer_dec.price)
        self.state.last_buyer_decision = buyer_dec

        # 3) Satıcı kararı + doğrulama
        if seller_iv == PlayerIntervention.SELLER_JUSTIFY_VALUE:
            score(ScoringEventType.RESPECTFUL_PERSUASION, (rnd, ScoringEventType.RESPECTFUL_PERSUASION, "seller_justify"))
        try:
            obs_strat = BuyerStrategy(buyer_dec.strategy)
        except ValueError:
            obs_strat = self.state.selected_strategy
        buyer_offer_for_seller = buyer_dec.price if (buyer_dec.action in (AgentAction.MAKE_OFFER, AgentAction.COUNTER_OFFER, AgentAction.PERSUADE, AgentAction.ACCEPT) and buyer_dec.price is not None) else self.state.buyer_offer

        prev_ask = self.state.seller_offer
        seller_obs = SellerObservation(
            product_name=product.name, product_category=product.category, product_condition=self.state.product_condition,
            initial_price=self.state.initial_price, seller_min_price=product.seller_min_price,
            current_seller_offer=self.state.seller_offer, buyer_offer=buyer_offer_for_seller,
            buyer_action=buyer_dec.action, buyer_strategy=obs_strat, buyer_budget=self.state.buyer_budget,
            seller_trust=self.state.seller_trust, negotiation_round=rnd, max_rounds=self.state.max_rounds,
            detected_defects=tuple(self.state.detected_defects), personality=self.state.seller_personality,
            difficulty=self.state.difficulty, consecutive_rejections=self.state.consecutive_rejections,
            persuasion_active=(buyer_dec.action == AgentAction.PERSUADE or buyer_iv == PlayerIntervention.PERSUADE_SELLER),
            seed=self.state.seed, seller_intervention=seller_iv,
        )
        seller_dec, _ = self.negotiation_system.validate_seller_decision(self.seller_agent.decide(seller_obs), self.state, buyer_dec)
        self.state.last_seller_decision = seller_dec
        self.state.last_seller_action = seller_dec.action
        self.state.last_seller_concession = max(0, prev_ask - seller_dec.price) if (seller_dec.action == AgentAction.COUNTER_OFFER and seller_dec.price is not None) else 0

        # 4) Anlaşma / karşı teklif / reddetme uygulaması
        confirm = self._require_purchase_confirmation and intervention not in (PlayerIntervention.ACCEPT_CURRENT, PlayerIntervention.SELLER_ACCEPT_OFFER)
        if seller_dec.action == AgentAction.ACCEPT and seller_dec.price is not None and not self.state.walked_away:
            deal = min(seller_dec.price, self.state.seller_offer) if self.state.seller_offer > 0 else seller_dec.price
            if product.seller_min_price <= deal <= self.state.buyer_budget:
                self._apply_agreed_price(deal, confirm=confirm)
                self.state.consecutive_rejections = 0
            else:
                self.state.consecutive_rejections += 1
        elif seller_dec.action == AgentAction.COUNTER_OFFER and seller_dec.price is not None:
            old_ask, new_ask = self.state.seller_offer, seller_dec.price
            self.state.seller_offer = self.state.current_price = new_ask
            if old_ask - new_ask >= max(200, int(self.state.initial_price * 0.02)):
                score(ScoringEventType.SELLER_FAIR_CONCESSION, (rnd, ScoringEventType.SELLER_FAIR_CONCESSION, "seller"))
                self.state.consecutive_rejections = 0
            elif new_ask >= old_ask and not self.state.walked_away:
                self.state.consecutive_rejections += 1
                score(ScoringEventType.SELLER_STUBBORN_REFUSAL, (rnd, ScoringEventType.SELLER_STUBBORN_REFUSAL, "seller"))
            elif new_ask < old_ask:
                self.state.consecutive_rejections = 0

            if not self.state.walked_away:
                conv = self.negotiation_system.check_convergence(self.state.buyer_offer, self.state.seller_offer, product.seller_min_price, self.state.buyer_budget)
                if conv is not None:
                    self._apply_agreed_price(conv, confirm=confirm)
        elif seller_dec.action == AgentAction.REJECT:
            self.state.consecutive_rejections += 1
            if not self.state.walked_away:
                score(ScoringEventType.SELLER_STUBBORN_REFUSAL, (rnd, ScoringEventType.SELLER_STUBBORN_REFUSAL, "seller"))
        elif seller_dec.action == AgentAction.WALK_AWAY:
            self.state.seller_walked_away = True

        self._add_chat(rnd, "seller", f"Satıcı ({self.state.seller_personality.display_name})", seller_dec.message or seller_dec.reason, seller_dec.reason, seller_dec.action.display_name, seller_dec.price)
        self.state.price_history.append(PricePoint(rnd, self.state.buyer_offer, self.state.seller_offer, self.state.final_price))

        # 5) Tur sonunda son karar onayı veya oyun sonu değerlendirmesi
        if (
            self._require_purchase_confirmation and not self.state.purchased and not self.state.awaiting_purchase_decision
            and rnd >= self.state.max_rounds and self.state.buyer_patience > 0
            and not self.state.walked_away and not self.state.seller_walked_away
        ):
            candidate = self.state.buyer_offer if is_seller_role else self.state.seller_offer
            if candidate is not None and product.seller_min_price <= candidate <= self.state.buyer_budget:
                self.state.awaiting_purchase_decision = True
                self.state.pending_purchase_price = candidate

        if self.state.awaiting_purchase_decision and self.state.pending_purchase_price is not None:
            ptxt = _TL(self.state.pending_purchase_price)
            if is_seller_role:
                msg = f"Konuşma tamamlandı; masadaki son alıcı teklifi {ptxt}. Ürünü bu fiyattan satmak istiyor musunuz? (Ürünü Sat / Satıştan Vazgeç)"
                rsn = "Oyuncunun (Satıcı) son satış onayı bekleniyor"
            else:
                msg = f"Konuşma tamamlandı; masadaki son fiyat {ptxt}. Ürünü bu fiyattan satın almak istiyor musunuz? (Ürünü Al / Ürünü Alma)"
                rsn = "Oyuncunun son satın alma onayı bekleniyor"
            self._add_chat(rnd, "system", "Son Karar", msg, rsn, "KARAR BEKLENİYOR", self.state.pending_purchase_price)
        else:
            ending = self.ending_manager.evaluate(self.state)
            if ending is not None:
                self._finalize_ending(ending, rnd)

        record = TurnRecord(rnd, intervention, buyer_dec, seller_dec, self.state.buyer_offer, self.state.seller_offer, self.state.buyer_patience, self.state.seller_trust, events)
        self.state.turn_history.append(record)
        return record

    def resolve_purchase_decision(self, buy: bool) -> GameState:
        """Konuşma sonundaki son satın alma / satış kararını uygular."""
        # İPUCU: Pazarlık anlaşmayla bitse bile son söz oyuncunundur (Alıcı: Al/Alma, Satıcı: Sat/Vazgeç).
        if self.state.game_over or not self.state.awaiting_purchase_decision:
            return self.state

        price = self.state.pending_purchase_price
        self.state.awaiting_purchase_decision = False
        self.state.pending_purchase_price = None
        product = self.state.product
        is_seller = self.state.player_role == PlayerRole.SELLER

        if buy and price is not None and product is not None and product.seller_min_price <= price <= self.state.buyer_budget:
            self._apply_agreed_price(price, confirm=False)
            if self.state.price_history:
                last = self.state.price_history[-1]
                self.state.price_history[-1] = PricePoint(last.round_number, last.buyer_offer, price, price)
            if is_seller:
                self._add_chat(self.state.negotiation_round, "player", "Oyuncu", f"Son karar: {_TL(price)} üzerinden ürünü satmaya karar verdim.", "Oyuncu konuşma sonunda ürünü satmayı onayladı", "SATIŞI ONAYLA", price)
            else:
                self._add_chat(self.state.negotiation_round, "player", "Oyuncu", f"Son karar: {_TL(price)} üzerinden ürünü satın almaya karar verdim.", "Oyuncu konuşma sonunda ürünü satın almayı onayladı", "SATIN AL", price)
        else:
            self.state.purchased = False
            if is_seller:
                self.state.seller_walked_away = True
                self._add_chat(self.state.negotiation_round, "player", "Oyuncu", "Son karar: Konuşma sonunda satışı gerçekleştirmemeye karar verdim.", "Oyuncu konuşma sonunda satıştan vazgeçti", "SATIŞTAN VAZGEÇ")
            else:
                self.state.walked_away = True
                self._add_chat(self.state.negotiation_round, "player", "Oyuncu", "Son karar: Konuşma sonunda ürünü almamaya karar verdim.", "Oyuncu konuşma sonunda satın almadan vazgeçti", "VAZGEÇ")

        self._finalize_ending(self.ending_manager.evaluate(self.state) or EndingType.NO_AGREEMENT, self.state.negotiation_round)
        return self.state

    def run_auto_simulation(self, max_steps: Optional[int] = None) -> GameState:
        steps = 0
        while not self.state.game_over and (max_steps is None or steps < max_steps):
            if self.step_round() is None:
                break
            steps += 1
        return self.state

    def finalize_analysis(self) -> Optional[GameAnalysis]:
        if not self.state.game_over and self.state.ending_type is None:
            return None
        if self.state.analysis is None:
            self.state.analysis = self.analysis_engine.analyze(self.state)
        return self.state.analysis
