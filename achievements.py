"""Gerçek oyun istatistiklerine dayalı ünvan ve başarım rozetleri."""

from __future__ import annotations

from models import (
    Achievement,
    AgentAction,
    Difficulty,
    EndingType,
    GameState,
    InspectionType,
    PlayerIntervention,
)

_GOOD_ENDINGS = (EndingType.PERFECT_BARGAIN, EndingType.SMART_SHOPPING, EndingType.WIN_WIN)
_BAD_ENDINGS = (
    EndingType.HIDDEN_DEFECT,
    EndingType.IMPATIENT_PURCHASE,
    EndingType.NEGOTIATION_CRISIS,
    EndingType.NO_AGREEMENT,
)


def determine_title(state: GameState, savings_pct: float) -> str:
    """Oyun istatistiklerine göre 6 ünvandan en uygun olanını seçer."""
    et = state.ending_type
    rem_ratio = (state.buyer_budget / state.initial_budget) if state.initial_budget > 0 else 0.0

    if et in (EndingType.HIDDEN_DEFECT, EndingType.IMPATIENT_PURCHASE) or (
        state.purchased and state.inspection_status == InspectionType.NONE and savings_pct < 12.0
    ):
        return "Risky Shopper"
    if et in (EndingType.NEGOTIATION_CRISIS, EndingType.NO_AGREEMENT) or (
        state.purchased and savings_pct < 5.0
    ):
        return "Poor Negotiator"
    if state.purchased and et in _GOOD_ENDINGS and savings_pct >= 15.0 and state.buyer_patience >= 45:
        return "Negotiation Master"
    if et == EndingType.SMART_SHOPPING or (state.detected_defects and state.purchased and savings_pct >= 10.0):
        return "Smart Buyer"
    if state.purchased and (rem_ratio >= 0.14 or savings_pct >= 12.0):
        return "Budget Protector"
    if state.negotiation_round >= 4 and state.buyer_patience >= 55 and state.seller_trust >= 50:
        return "Patient Trader"
    # Satın alma kötü bir sonla bitmediyse makul uzlaşma sayılır
    if state.purchased and et not in _BAD_ENDINGS:
        return "Budget Protector"
    return "Poor Negotiator"


def evaluate_achievements(state: GameState, savings_pct: float) -> list[Achievement]:
    """Kazanılan başarım rozetlerini döndürür."""
    badges: list[Achievement] = []
    rem_ratio = (state.buyer_budget / state.initial_budget) if state.initial_budget > 0 else 0.0

    def add(cond: bool, bid: str, title: str, desc: str, icon: str, tier: str) -> None:
        if cond:
            badges.append(Achievement(id=bid, title=title, description=desc, icon=icon, tier=tier))

    add(state.purchased and state.final_price is not None, "first_deal", "Anlaşma Sağlandı", "Satıcıyla ortak bir fiyatta uzlaşarak satın almayı tamamladınız.", "🤝", "bronze")
    add(state.purchased and savings_pct >= 12.0, "bargain_hunter", "İndirim Avcısı", f"Liste fiyatından %{savings_pct:.1f} oranında tasarruf elde ettiniz.", "💸", "silver")
    add(state.purchased and (savings_pct >= 20.0 or state.ending_type == EndingType.PERFECT_BARGAIN), "master_bargain", "Altın Pazarlık", "Yüksek indirim oranıyla pazarlığı zirvede tamamladınız.", "🏆", "gold")
    add(state.inspection_status == InspectionType.DETAILED, "thorough_inspector", "Titiz Denetçi", "Satın alma öncesi detaylı inceleme yaparak riskleri görünür kıldınız.", "🔎", "bronze")

    if state.detected_defects:
        names = ", ".join(d.name for d in state.detected_defects)
        add(True, "defect_detective", "Kusur Dedektifi", f"Üründeki kusuru ({names}) tespit ederek pazarlık gücünüzü artırdınız.", "🕵️", "gold")

    add(state.purchased and state.initial_budget > 0 and rem_ratio >= 0.15, "budget_guardian", "Bütçe Koruyucu", f"Satın alma sonrasında başlangıç bütçenizin %{rem_ratio * 100:.0f} kadarını korudunuz.", "🛡️", "silver")
    add(state.seller_trust >= 70 and state.negotiation_round >= 2, "trust_builder", "Güven Köprüsü", f"Pazarlık sonunda satıcı güvenini {state.seller_trust}/100 seviyesinde tuttunuz.", "✨", "silver")
    add(state.negotiation_round >= 4 and state.buyer_patience >= 60, "patience_keeper", "Sabır Ustası", f"{state.negotiation_round} tur boyunca sabrınızı ({state.buyer_patience}/100) korudunuz.", "⏳", "silver")

    used_persuade = PlayerIntervention.PERSUADE_SELLER in state.applied_interventions or any(
        t.player_intervention == PlayerIntervention.PERSUADE_SELLER or t.buyer_decision.action == AgentAction.PERSUADE
        for t in state.turn_history
    )
    add(used_persuade and (state.purchased or state.seller_trust >= 55), "persuasion_pro", "İkna Uzmanı", "İkna hamlelerini etkili kullanarak satıcıyla yapıcı zemin oluşturdunuz.", "💬", "silver")
    add(not state.purchased and bool(state.detected_defects) and (state.ending_type == EndingType.SMART_SHOPPING or state.walked_away), "smart_walkaway", "Akıllı Çekilme", "Kusurlu veya pahalı üründe masadan kalkmayı bilerek kendinizi korudunuz.", "🧠", "gold")
    add(state.difficulty == Difficulty.HARD and state.purchased and state.ending_type in _GOOD_ENDINGS, "hard_mode_victor", "Zor Mod Galibi", "Zor seviye pazarlık koşullarında başarılı bir anlaşmaya imza attınız.", "👑", "gold")
    add(state.ending_type == EndingType.WIN_WIN and state.seller_trust >= 65 and state.buyer_patience >= 50, "clean_win_win", "Kazan-Kazan Dengesi", "Hem fiyatı düşürdünüz hem de yüksek güven ortamında el sıkıştınız.", "⚖️", "gold")
    return badges
