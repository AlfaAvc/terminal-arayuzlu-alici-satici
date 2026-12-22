"""Ortak veri modelleri, enumlar ve ajan sözleşmeleri (Katman 0 - sıfır proje içi bağımlılık)."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Literal, Optional


class ProductCategory(str, Enum):
    SMARTPHONE = "smartphone"
    LAPTOP = "laptop"
    WIRELESS_HEADPHONES = "wireless_headphones"
    GAME_CONSOLE = "game_console"

    @property
    def display_name(self) -> str:
        return {
            ProductCategory.SMARTPHONE: "Akıllı Telefon",
            ProductCategory.LAPTOP: "Dizüstü Bilgisayar",
            ProductCategory.WIRELESS_HEADPHONES: "Kablosuz Kulaklık",
            ProductCategory.GAME_CONSOLE: "Oyun Konsolu",
        }[self]


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"

    @property
    def display_name(self) -> str:
        return {
            Difficulty.EASY: "Kolay",
            Difficulty.MEDIUM: "Orta",
            Difficulty.HARD: "Zor",
        }[self]


class BuyerStrategy(str, Enum):
    AGGRESSIVE = "aggressive"
    BALANCED = "balanced"
    PATIENT = "patient"
    PERSUASIVE = "persuasive"
    TIT_FOR_TAT = "tit_for_tat"
    WALK_AWAY = "walk_away"

    @property
    def display_name(self) -> str:
        return {
            BuyerStrategy.AGGRESSIVE: "Agresif",
            BuyerStrategy.BALANCED: "Dengeli",
            BuyerStrategy.PATIENT: "Sabırlı",
            BuyerStrategy.PERSUASIVE: "İkna Edici",
            BuyerStrategy.TIT_FOR_TAT: "Kısasa Kısas",
            BuyerStrategy.WALK_AWAY: "Pazarlıktan Çekil",
        }[self]


class SellerPersonality(str, Enum):
    STUBBORN = "stubborn"
    HELPFUL = "helpful"
    CUNNING = "cunning"
    PROFESSIONAL = "professional"

    @property
    def display_name(self) -> str:
        return {
            SellerPersonality.STUBBORN: "İnatçı",
            SellerPersonality.HELPFUL: "Yardımsever",
            SellerPersonality.CUNNING: "Kurnaz",
            SellerPersonality.PROFESSIONAL: "Profesyonel",
        }[self]


class PlayerRole(str, Enum):
    BUYER = "buyer"
    SELLER = "seller"

    @property
    def display_name(self) -> str:
        return {
            PlayerRole.BUYER: "Alıcı",
            PlayerRole.SELLER: "Satıcı",
        }[self]


class InspectionType(str, Enum):
    NONE = "none"
    QUICK = "quick"
    DETAILED = "detailed"

    @property
    def display_name(self) -> str:
        return {
            InspectionType.NONE: "İnceleme Yapmadan Devam Et",
            InspectionType.QUICK: "Hızlı İnceleme",
            InspectionType.DETAILED: "Detaylı İnceleme",
        }[self]


class DefectSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"

    @property
    def display_name(self) -> str:
        return {
            DefectSeverity.LOW: "Düşük",
            DefectSeverity.MEDIUM: "Orta",
            DefectSeverity.HIGH: "Yüksek",
        }[self]


class AgentAction(str, Enum):
    MAKE_OFFER = "make_offer"
    COUNTER_OFFER = "counter_offer"
    ACCEPT = "accept"
    REJECT = "reject"
    WALK_AWAY = "walk_away"
    PERSUADE = "persuade"

    @property
    def display_name(self) -> str:
        return {
            AgentAction.MAKE_OFFER: "Teklif Ver",
            AgentAction.COUNTER_OFFER: "Karşı Teklif Ver",
            AgentAction.ACCEPT: "Kabul Et",
            AgentAction.REJECT: "Reddet",
            AgentAction.WALK_AWAY: "Pazarlıktan Çekil",
            AgentAction.PERSUADE: "İkna Et",
        }[self]


class PlayerIntervention(str, Enum):
    MORE_AGGRESSIVE = "more_aggressive"
    BE_PATIENT = "be_patient"
    PERSUADE_SELLER = "persuade_seller"
    INSPECT_DETAILED = "inspect_detailed"
    ACCEPT_CURRENT = "accept_current"
    WALK_AWAY = "walk_away"
    SELLER_HOLD_FIRM = "seller_hold_firm"
    SELLER_OFFER_CONCESSION = "seller_offer_concession"
    SELLER_JUSTIFY_VALUE = "seller_justify_value"
    SELLER_DISCLOSE_DEFECT = "seller_disclose_defect"
    SELLER_ACCEPT_OFFER = "seller_accept_offer"
    SELLER_WALK_AWAY = "seller_walk_away"

    @property
    def display_name(self) -> str:
        return {
            PlayerIntervention.MORE_AGGRESSIVE: "Daha Agresif Pazarlık Yap",
            PlayerIntervention.BE_PATIENT: "Sabırlı Ol",
            PlayerIntervention.PERSUADE_SELLER: "Satıcıyı İkna Etmeye Çalış",
            PlayerIntervention.INSPECT_DETAILED: "Ürünü Detaylı İncele",
            PlayerIntervention.ACCEPT_CURRENT: "Mevcut Teklifi Kabul Et",
            PlayerIntervention.WALK_AWAY: "Pazarlıktan Çekil",
            PlayerIntervention.SELLER_HOLD_FIRM: "Fiyatı Sert Koru",
            PlayerIntervention.SELLER_OFFER_CONCESSION: "Makul İndirim Yap",
            PlayerIntervention.SELLER_JUSTIFY_VALUE: "Ürünün Değerini Savun",
            PlayerIntervention.SELLER_DISCLOSE_DEFECT: "Kusuru Şeffaf Paylaş",
            PlayerIntervention.SELLER_ACCEPT_OFFER: "Alıcı Teklifini Kabul Et",
            PlayerIntervention.SELLER_WALK_AWAY: "Satıştan Vazgeç",
        }[self]


class EndingType(str, Enum):
    PERFECT_BARGAIN = "perfect_bargain"
    WIN_WIN = "win_win"
    IMPATIENT_PURCHASE = "impatient_purchase"
    HIDDEN_DEFECT = "hidden_defect"
    NEGOTIATION_CRISIS = "negotiation_crisis"
    NO_AGREEMENT = "no_agreement"
    SMART_SHOPPING = "smart_shopping"

    @property
    def display_name(self) -> str:
        return {
            EndingType.PERFECT_BARGAIN: "Perfect Bargain",
            EndingType.WIN_WIN: "Win-Win",
            EndingType.IMPATIENT_PURCHASE: "Impatient Purchase",
            EndingType.HIDDEN_DEFECT: "Hidden Defect",
            EndingType.NEGOTIATION_CRISIS: "Negotiation Crisis",
            EndingType.NO_AGREEMENT: "No Agreement",
            EndingType.SMART_SHOPPING: "Smart Shopping",
        }[self]


class ScoringEventType(str, Enum):
    REASONABLE_OFFER = "reasonable_offer"
    LOWBALL_OFFER = "lowball_offer"
    RESPECTFUL_PERSUASION = "respectful_persuasion"
    AGGRESSIVE_PRESSURE = "aggressive_pressure"
    DEFECT_EVIDENCE = "defect_evidence"
    PATIENT_APPROACH = "patient_approach"
    INSPECTION_QUICK = "inspection_quick"
    INSPECTION_DETAILED = "inspection_detailed"
    ROUND_ELAPSED = "round_elapsed"
    SELLER_FAIR_CONCESSION = "seller_fair_concession"
    SELLER_STUBBORN_REFUSAL = "seller_stubborn_refusal"

    @property
    def display_name(self) -> str:
        return {
            ScoringEventType.REASONABLE_OFFER: "Makul Teklif",
            ScoringEventType.LOWBALL_OFFER: "Aşırı Düşük Teklif",
            ScoringEventType.RESPECTFUL_PERSUASION: "Saygılı İkna",
            ScoringEventType.AGGRESSIVE_PRESSURE: "Agresif Baskı",
            ScoringEventType.DEFECT_EVIDENCE: "Kusur Kanıtı",
            ScoringEventType.PATIENT_APPROACH: "Sabırlı Yaklaşım",
            ScoringEventType.INSPECTION_QUICK: "Hızlı İnceleme",
            ScoringEventType.INSPECTION_DETAILED: "Detaylı İnceleme",
            ScoringEventType.ROUND_ELAPSED: "Tur Geçişi",
            ScoringEventType.SELLER_FAIR_CONCESSION: "Satıcı İndirimi",
            ScoringEventType.SELLER_STUBBORN_REFUSAL: "Satıcı Direnci",
        }[self]


@dataclass(frozen=True)
class DifficultyProfile:
    difficulty: Difficulty
    seller_concession_mult: float
    seller_trust_gain_mult: float
    seller_trust_loss_mult: float
    buyer_patience_decay_mult: float
    persuasion_bonus: float
    seller_accept_margin_ratio: float
    walkaway_patience_threshold: int


DIFFICULTY_PROFILES: dict[Difficulty, DifficultyProfile] = {
    Difficulty.EASY: DifficultyProfile(
        difficulty=Difficulty.EASY,
        seller_concession_mult=1.35,
        seller_trust_gain_mult=1.30,
        seller_trust_loss_mult=0.75,
        buyer_patience_decay_mult=0.70,
        persuasion_bonus=0.14,
        seller_accept_margin_ratio=0.05,
        walkaway_patience_threshold=12,
    ),
    Difficulty.MEDIUM: DifficultyProfile(
        difficulty=Difficulty.MEDIUM,
        seller_concession_mult=1.0,
        seller_trust_gain_mult=1.0,
        seller_trust_loss_mult=1.0,
        buyer_patience_decay_mult=1.0,
        persuasion_bonus=0.08,
        seller_accept_margin_ratio=0.02,
        walkaway_patience_threshold=18,
    ),
    Difficulty.HARD: DifficultyProfile(
        difficulty=Difficulty.HARD,
        seller_concession_mult=0.68,
        seller_trust_gain_mult=0.75,
        seller_trust_loss_mult=1.35,
        buyer_patience_decay_mult=1.40,
        persuasion_bonus=0.04,
        seller_accept_margin_ratio=0.0,
        walkaway_patience_threshold=24,
    ),
}


@dataclass(frozen=True)
class Defect:
    code: str
    name: str
    description: str
    severity: DefectSeverity
    fair_discount_ratio: float
    quick_hint: str


@dataclass
class Product:
    id: str
    name: str
    category: ProductCategory
    specs: tuple[str, ...]
    condition: str
    initial_price: int
    seller_min_price: int
    buyer_max_budget: int
    buyer_target_price: int
    possible_defects: tuple[Defect, ...]
    actual_defect: Optional[Defect] = None
    icon_key: str = ""

    @property
    def has_defect(self) -> bool:
        return self.actual_defect is not None

    def clone_with_defect(self, defect: Optional[Defect]) -> "Product":
        return Product(
            id=self.id,
            name=self.name,
            category=self.category,
            specs=tuple(self.specs),
            condition=self.condition,
            initial_price=self.initial_price,
            seller_min_price=self.seller_min_price,
            buyer_max_budget=self.buyer_max_budget,
            buyer_target_price=self.buyer_target_price,
            possible_defects=tuple(self.possible_defects),
            actual_defect=defect,
            icon_key=self.icon_key,
        )


@dataclass
class AgentDecision:
    agent: Literal["buyer", "seller"]
    action: AgentAction
    price: Optional[int]
    strategy: str
    reason: str
    message: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent": self.agent,
            "action": self.action.value if isinstance(self.action, AgentAction) else str(self.action),
            "price": self.price,
            "strategy": self.strategy,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class ChatMessage:
    round_number: int
    sender: str
    sender_title: str
    text: str
    reason: str
    price: Optional[int] = None
    badge: str = ""


@dataclass(frozen=True)
class PricePoint:
    round_number: int
    buyer_offer: Optional[int] = None
    seller_offer: Optional[int] = None
    deal_price: Optional[int] = None


@dataclass
class TurnRecord:
    round_number: int
    player_intervention: Optional[PlayerIntervention]
    buyer_decision: AgentDecision
    seller_decision: Optional[AgentDecision]
    buyer_offer: Optional[int]
    seller_offer: Optional[int]
    buyer_patience_after: int
    seller_trust_after: int
    scoring_events: list[ScoringEventType] = field(default_factory=list)


@dataclass(frozen=True)
class BuyerObservation:
    product_name: str
    product_category: ProductCategory
    product_condition: str
    initial_price: int
    current_price: int
    buyer_budget: int
    target_price: int
    buyer_patience: int
    seller_trust: int
    negotiation_round: int
    max_rounds: int
    buyer_offer: Optional[int]
    seller_offer: Optional[int]
    detected_defects: tuple[Defect, ...]
    selected_strategy: BuyerStrategy
    player_intervention: Optional[PlayerIntervention]
    difficulty: Difficulty
    seller_personality: SellerPersonality
    buyer_offers_count: int
    consecutive_rejections: int
    inspection_status: InspectionType
    seed: Optional[int] = None
    last_seller_action: Optional[AgentAction] = None
    last_seller_concession: int = 0
    last_seller_concession_ratio: float = 0.0


@dataclass(frozen=True)
class SellerObservation:
    product_name: str
    product_category: ProductCategory
    product_condition: str
    initial_price: int
    seller_min_price: int
    current_seller_offer: int
    buyer_offer: Optional[int]
    buyer_action: Optional[AgentAction]
    buyer_strategy: Optional[BuyerStrategy]
    buyer_budget: int
    seller_trust: int
    negotiation_round: int
    max_rounds: int
    detected_defects: tuple[Defect, ...]
    personality: SellerPersonality
    difficulty: Difficulty
    consecutive_rejections: int
    persuasion_active: bool = False
    seed: Optional[int] = None
    seller_intervention: Optional[PlayerIntervention] = None


@dataclass(frozen=True)
class Achievement:
    id: str
    title: str
    description: str
    icon: str
    tier: str


@dataclass
class GameAnalysis:
    initial_price: int
    final_price: Optional[int]
    total_savings: int
    savings_percentage: float
    initial_budget: int
    remaining_budget: int
    final_patience: int
    final_trust: int
    inspection_status: InspectionType
    inspection_summary: str
    rounds_played: int
    max_rounds: int
    ending_type: EndingType
    ending_title: str
    ending_description: str
    performance_score: int
    earned_title: str
    achievements: list[Achievement]
    best_decision: str
    biggest_mistake: str
    strategy_recommendation: str
    defect_revealed: Optional[Defect]
    defect_was_detected: bool


@dataclass
class GameState:
    buyer_budget: int
    buyer_patience: int = 100
    seller_trust: int = 50
    current_price: int = 0
    buyer_offer: Optional[int] = None
    seller_offer: int = 0
    negotiation_round: int = 0
    max_rounds: int = 10
    product_condition: str = ""
    detected_defects: list[Defect] = field(default_factory=list)
    selected_strategy: BuyerStrategy = BuyerStrategy.BALANCED
    inspection_status: InspectionType = InspectionType.NONE
    purchased: bool = False
    game_over: bool = False
    ending_type: Optional[EndingType] = None

    product: Optional[Product] = None
    difficulty: Difficulty = Difficulty.MEDIUM
    seller_personality: SellerPersonality = SellerPersonality.PROFESSIONAL
    initial_price: int = 0
    initial_budget: int = 0
    final_price: Optional[int] = None
    seed: Optional[int] = None
    walked_away: bool = False
    seller_walked_away: bool = False
    buyer_offers_count: int = 0
    consecutive_rejections: int = 0
    inspection_report: str = ""
    inspection_hints: list[str] = field(default_factory=list)
    pending_intervention: Optional[PlayerIntervention] = None
    applied_interventions: list[PlayerIntervention] = field(default_factory=list)
    price_history: list[PricePoint] = field(default_factory=list)
    turn_history: list[TurnRecord] = field(default_factory=list)
    chat_log: list[ChatMessage] = field(default_factory=list)
    applied_scoring_events: set[tuple[Any, ...]] = field(default_factory=set)
    last_buyer_decision: Optional[AgentDecision] = None
    last_seller_decision: Optional[AgentDecision] = None
    analysis: Optional[GameAnalysis] = None
    awaiting_purchase_decision: bool = False
    pending_purchase_price: Optional[int] = None
    player_role: PlayerRole = PlayerRole.BUYER
    last_seller_action: Optional[AgentAction] = None
    last_seller_concession: int = 0
