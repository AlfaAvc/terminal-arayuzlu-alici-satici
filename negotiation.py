"""Pazarlık karar doğrulama, bütçe/taban koruması ve fiyat yakınsama kuralları."""

from __future__ import annotations

import math
from typing import Any, Optional

from models import AgentAction, AgentDecision, GameState

_BUYER_ACTIONS = {AgentAction.MAKE_OFFER, AgentAction.COUNTER_OFFER, AgentAction.ACCEPT, AgentAction.PERSUADE, AgentAction.WALK_AWAY}
_SELLER_ACTIONS = {AgentAction.COUNTER_OFFER, AgentAction.ACCEPT, AgentAction.REJECT, AgentAction.WALK_AWAY}


def _coerce_action(action: Any) -> tuple[Optional[AgentAction], bool]:
    if isinstance(action, AgentAction):
        return action, False
    if isinstance(action, str):
        try:
            return AgentAction(action.strip().lower()), True
        except ValueError:
            return None, True
    return None, True


def _coerce_price(price: Any) -> tuple[Optional[int], bool]:
    """Fiyatı güvenli int değerine çevirir; (değer, düzeltildi_mi) döndürür."""
    if price is None or isinstance(price, int) and not isinstance(price, bool):
        return price, False
    if isinstance(price, bool):
        return None, True
    try:
        num = float(price.strip()) if isinstance(price, str) else float(price)
    except (TypeError, ValueError):
        return None, True
    if math.isnan(num) or math.isinf(num):
        return None, True
    return int(round(num)), True


def _fallback_buyer_price(state: GameState, budget: int) -> int:
    if budget <= 0:
        return 0
    if state.buyer_offer is not None and 1 <= state.buyer_offer <= budget:
        return int(state.buyer_offer)
    if state.product is not None:
        return max(1, min(budget, int(state.product.buyer_target_price)))
    ref = state.seller_offer or state.initial_price
    return max(1, min(budget, int(round(ref * 0.80)))) if ref > 0 else budget


class NegotiationSystem:
    """Ajan kararlarını bütçe, taban fiyat ve geçerli aksiyon kurallarına göre doğrular."""

    def validate_buyer_decision(self, decision: AgentDecision, state: GameState) -> tuple[AgentDecision, bool]:
        fixed = decision.agent != "buyer"
        budget = max(0, int(state.buyer_budget))

        action, a_fix = _coerce_action(decision.action)
        price, p_fix = _coerce_price(decision.price)
        fixed = fixed or a_fix or p_fix
        reason = decision.reason

        if action not in _BUYER_ACTIONS:
            action = AgentAction.MAKE_OFFER if state.buyer_offer is None else AgentAction.COUNTER_OFFER
            fixed = True

        # Aksiyon tipine göre fiyat doğrulama
        if action == AgentAction.WALK_AWAY:
            fixed = fixed or (price is not None)
            price = None
        elif budget <= 0:
            action, price, fixed = AgentAction.WALK_AWAY, None, True
            reason = f"{reason} [Bütçe tükendiği için pazarlıktan çekilindi]".strip()
        elif action == AgentAction.PERSUADE:
            if price is not None and price <= 0:
                price, fixed = None, True
            elif price is not None and price > budget:
                price, fixed = budget, True
        elif action == AgentAction.ACCEPT:
            target = int(state.seller_offer) if state.seller_offer > 0 else (price if (price or 0) > 0 else 0)
            if target <= 0:
                action = AgentAction.MAKE_OFFER if state.buyer_offer is None else AgentAction.COUNTER_OFFER
                price, fixed = _fallback_buyer_price(state, budget), True
                reason = f"{reason} [Geçerli satıcı fiyatı olmadığı için güvenli teklife dönüldü]".strip()
            elif target > budget:
                action, price, fixed = AgentAction.COUNTER_OFFER, budget, True
                reason = f"{reason} [Satıcı teklifi bütçeyi ({budget} TL) aştığı için maksimum bütçe ile karşı teklife çevrildi]".strip()
            else:
                fixed = fixed or (price is not None and price != target)
                price = target
        else:  # MAKE_OFFER / COUNTER_OFFER
            if price is None or price <= 0:
                price, fixed = _fallback_buyer_price(state, budget), True
            elif price > budget:
                price, fixed = budget, True

        safe = AgentDecision("buyer", action, price, decision.strategy, reason, decision.message, dict(decision.metadata))
        return safe, fixed

    def validate_seller_decision(
        self,
        decision: AgentDecision,
        state: GameState,
        buyer_decision: AgentDecision,
    ) -> tuple[AgentDecision, bool]:
        fixed = decision.agent != "seller"
        product = state.product
        ref = state.initial_price or state.seller_offer
        seller_min = max(1, int(product.seller_min_price)) if product else (max(1, int(round(ref * 0.75))) if ref > 0 else 1)
        has_ask = state.seller_offer > 0
        current_ask = max(seller_min, int(state.seller_offer if has_ask else (state.initial_price or (product.initial_price if product else seller_min))))

        action, a_fix = _coerce_action(decision.action)
        price, p_fix = _coerce_price(decision.price)
        fixed = fixed or a_fix or p_fix
        reason = decision.reason

        if action == AgentAction.MAKE_OFFER or action not in _SELLER_ACTIONS:
            action, fixed = AgentAction.COUNTER_OFFER, True

        if action == AgentAction.WALK_AWAY:
            fixed = fixed or (price is not None)
            price = None
        elif action == AgentAction.REJECT:
            if price is None:
                price = current_ask
            elif price < seller_min or (has_ask and price > current_ask):
                price, fixed = current_ask, True
        elif action == AgentAction.ACCEPT:
            budget = max(0, int(state.buyer_budget))
            buyer_price = self._extract_buyer_price(buyer_decision, state, price)
            if buyer_price is None or buyer_price <= 0:
                action, price, fixed = AgentAction.COUNTER_OFFER, current_ask, True
                reason = f"{reason} [Kabul edilecek geçerli alıcı teklifi bulunamadı]".strip()
            elif buyer_price < seller_min:
                action, price, fixed = AgentAction.COUNTER_OFFER, seller_min, True
                reason = f"{reason} [Alıcı teklifi taban fiyatın ({seller_min} TL) altında olduğu için güvenli karşı teklife çevrildi]".strip()
            else:
                # İPUCU (Kritik Fiyat Kuralı): Alıcı, satıcının güncel istediği fiyattan fazla ödemez.
                agreed = min(buyer_price, current_ask)
                if agreed > budget:
                    action, price, fixed = AgentAction.COUNTER_OFFER, current_ask, True
                    reason = f"{reason} [Anlaşma fiyatı alıcı bütçesini ({budget} TL) aştığı için güvenli karşı teklife çevrildi]".strip()
                else:
                    if buyer_price > current_ask:
                        reason = f"{reason} [Anlaşma fiyatı satıcının güncel teklifi ({current_ask} TL) ile sınırlandı]".strip()
                    fixed = fixed or (buyer_price > current_ask and price != agreed) or (price is not None and price != agreed)
                    price = agreed
        else:  # COUNTER_OFFER
            if price is None or price <= 0:
                price, fixed = current_ask, True
            else:
                clamped = max(seller_min, min(current_ask, price) if has_ask else price)
                fixed = fixed or (clamped != price)
                price = clamped

        safe = AgentDecision("seller", action, price, decision.strategy, reason, decision.message, dict(decision.metadata))
        return safe, fixed

    @staticmethod
    def _extract_buyer_price(buyer_decision: AgentDecision, state: GameState, fallback: Optional[int]) -> Optional[int]:
        if buyer_decision.action in (AgentAction.WALK_AWAY, AgentAction.REJECT):
            return None
        bp, _ = _coerce_price(buyer_decision.price) if buyer_decision.price is not None else (None, False)
        if bp is not None:
            return bp
        return int(state.buyer_offer) if state.buyer_offer is not None else fallback

    def check_convergence(
        self,
        buyer_offer: Optional[int],
        seller_offer: int,
        min_price: int,
        max_budget: int,
    ) -> Optional[int]:
        """Teklifler kesişirse alıcının asla fazla ödemediği uzlaşı fiyatını döndürür."""
        # İPUCU: Ortalama alınmaz! Teklifler kesişirse min(alıcı, satıcı) seçilir ve taban/bütçe kontrol edilir.
        if buyer_offer is None or buyer_offer <= 0 or seller_offer <= 0:
            return None
        if buyer_offer < seller_offer or min_price > max_budget:
            return None
        deal = min(buyer_offer, seller_offer)
        return deal if min_price <= deal <= max_budget else None
