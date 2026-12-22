"""Oyun sonu performans analizi ve kural tabanlı Türkçe geri bildirim motoru."""

from __future__ import annotations

from typing import Optional

from achievements import determine_title, evaluate_achievements
from models import (
    Defect,
    EndingType,
    GameAnalysis,
    GameState,
    InspectionType,
    PlayerIntervention,
    ScoringEventType,
    SellerPersonality,
)

_TL = lambda amount: "-" if amount is None else f"{amount:,} TL".replace(",", ".")

_BASE_SCORES = {
    EndingType.PERFECT_BARGAIN: 45.0,
    EndingType.SMART_SHOPPING: 42.0,
    EndingType.WIN_WIN: 38.0,
    EndingType.IMPATIENT_PURCHASE: 20.0,
    EndingType.HIDDEN_DEFECT: 14.0,
    EndingType.NO_AGREEMENT: 12.0,
    EndingType.NEGOTIATION_CRISIS: 5.0,
}

_PERSONALITY_TIPS = {
    SellerPersonality.STUBBORN: "İnatçı satıcılara karşı açılışta aşırı düşük fiyat vermek yerine makul ve sabırlı adımlarla ilerleyin; güveni kırmadan kademeli indirim isteyin.",
    SellerPersonality.HELPFUL: "Yardımsever satıcılar saygılı iletişim ve ikna hamlelerine güçlü yanıt verir; güveni yüksek tutup hedef fiyatınıza sabırla yaklaşın.",
    SellerPersonality.CUNNING: "Kurnaz satıcılara karşı her zaman detaylı inceleme yapın; yakaladığınız kusuru pazarlık kozuna çevirerek şişirilmiş açılış fiyatını kırın.",
    SellerPersonality.PROFESSIONAL: "Profesyonel satıcılar mantıklı gerekçelere ve dengeli tekliflere önem verir; agresif baskı yerine ikna ve düzenli karşı teklif dengesini kullanın.",
}


class AnalysisEngine:
    """Tamamlanmış pazarlık oturumunu analiz ederek GameAnalysis döndürür."""

    def analyze(self, state: GameState) -> GameAnalysis:
        final_p = state.final_price
        savings = max(0, state.initial_price - final_p) if (state.purchased and final_p is not None) else 0
        savings_pct = round((savings / state.initial_price) * 100.0, 2) if (state.purchased and state.initial_price > 0 and final_p is not None) else 0.0
        ending = state.ending_type or EndingType.NO_AGREEMENT
        defect = state.product.actual_defect if state.product else None
        detected = bool(defect is not None and any(d.code == defect.code for d in state.detected_defects))

        title, desc = self._ending_texts(state, ending, savings, savings_pct, defect, detected)
        score = self._score(state, ending, savings_pct, defect, detected)

        return GameAnalysis(
            initial_price=state.initial_price,
            final_price=final_p,
            total_savings=savings,
            savings_percentage=savings_pct,
            initial_budget=state.initial_budget,
            remaining_budget=state.buyer_budget,
            final_patience=state.buyer_patience,
            final_trust=state.seller_trust,
            inspection_status=state.inspection_status,
            inspection_summary=self._inspection_summary(state, defect, detected),
            rounds_played=state.negotiation_round,
            max_rounds=state.max_rounds,
            ending_type=ending,
            ending_title=title,
            ending_description=desc,
            performance_score=score,
            earned_title=determine_title(state, savings_pct),
            achievements=evaluate_achievements(state, savings_pct),
            best_decision=self._best_decision(state, savings, savings_pct, defect, detected),
            biggest_mistake=self._biggest_mistake(state, ending, savings_pct, defect, detected),
            strategy_recommendation=self._recommendation(state, ending, savings_pct, defect, detected),
            defect_revealed=defect,
            defect_was_detected=detected,
        )

    @staticmethod
    def _event_rounds(state: GameState, evt: ScoringEventType) -> list[int]:
        return [t.round_number for t in state.turn_history if evt in t.scoring_events]

    @staticmethod
    def _inspection_summary(state: GameState, defect: Optional[Defect], detected: bool) -> str:
        if state.inspection_status == InspectionType.NONE:
            return f"Ürün incelemesi yapılmadı; oyun sonunda ortaya çıkan gizli kusur ({defect.name}) pazarlık sırasında fark edilemedi." if defect else "Ürün incelemesi yapılmadı; ancak üründe gizli bir kusur bulunmuyordu."
        label = "Hızlı inceleme" if state.inspection_status == InspectionType.QUICK else "Detaylı inceleme"
        if detected and defect:
            return f"{label} sayesinde '{defect.name}' kusuru ({defect.severity.display_name} seviye) tespit edildi."
        if state.detected_defects:
            return f"{label} tamamlandı; tespit edilen kusur(lar): {', '.join(d.name for d in state.detected_defects)}."
        if defect:
            return f"{label} yapıldı ancak '{defect.name}' kusuru tam olarak doğrulanamadı."
        return f"{label} tamamlandı ve ürünün temiz/sorunsuz olduğu doğrulandı."

    @staticmethod
    def _ending_texts(state: GameState, ending: EndingType, savings: int, pct: float, defect: Optional[Defect], detected: bool) -> tuple[str, str]:
        name = state.product.name if state.product else "ürün"
        fp, ip, sv = _TL(state.final_price), _TL(state.initial_price), _TL(savings)

        if ending == EndingType.PERFECT_BARGAIN:
            return "Mükemmel Pazarlık", f"{name} için {ip} liste fiyatını {fp} seviyesine indirerek {sv} (%{pct:.1f}) tasarruf sağladınız ve harika bir anlaşma çıkardınız."
        if ending == EndingType.SMART_SHOPPING:
            if state.purchased:
                note = f"Tespit edilen '{defect.name}' kusurunu doğru fiyatlandırıp " if (detected and defect) else "Bilinçli inceleme ve dengeli tekliflerle "
                return "Akıllı Alışveriş", f"{note}{name} için {fp} fiyatta ({sv} / %{pct:.1f} indirim) el sıkıştınız."
            note = f"'{defect.name}' kusurunu tespit ettikten sonra " if (detected and defect) else "Risk ve fiyat dengesini gördükten sonra "
            return "Akıllı Alışveriş", f"{note}gereksiz harcamadan kaçınarak masadan zamanında kalktınız."
        if ending == EndingType.WIN_WIN:
            return "Kazan-Kazan Anlaşması", f"Satıcı güvenini ({state.seller_trust}/100) koruyarak {name} için {fp} fiyatta uzlaştınız ve %{pct:.1f} tasarruf elde ettiniz."
        if ending == EndingType.IMPATIENT_PURCHASE:
            if state.buyer_offers_count == 0:
                return "Sabırsız Satın Alma", f"Hiç karşı teklif vermeden {name} için satıcının sunduğu {fp} fiyatı doğrudan kabul ettiniz (%{pct:.1f} indirim)."
            return "Sabırsız Satın Alma", f"Alıcı sabrının {state.buyer_patience}/100 seviyesine düşmesiyle {name} {fp} fiyattan erken kabul edildi (%{pct:.1f} indirim)."
        if ending == EndingType.HIDDEN_DEFECT:
            return "Gizli Kusur Sürprizi", f"{name} {fp} fiyattan satın alındı; ancak inceleme eksikliği nedeniyle '{defect.name if defect else 'gizli kusur'}' kusuru sonradan ortaya çıktı."
        if ending == EndingType.NEGOTIATION_CRISIS:
            return "Pazarlık Krizi", f"Alıcı sabrı veya güvenin tükenmesiyle ({state.buyer_patience}/100) pazarlık masası dağıldı ve {name} görüşmesi anlaşmasız sonlandı."
        return "Anlaşma Sağlanamadı", f"{state.negotiation_round} tur sonunda {name} için ortak bir fiyat noktasında buluşulamadı ve satın alma gerçekleşmedi."

    @staticmethod
    def _score(state: GameState, ending: EndingType, pct: float, defect: Optional[Defect], detected: bool) -> int:
        score = _BASE_SCORES.get(ending, 12.0)
        if state.purchased and state.final_price is not None:
            score += min(25.0, max(0.0, pct) * 1.1)
            if state.product and state.final_price <= state.product.buyer_target_price:
                score += 4.0
        elif ending == EndingType.SMART_SHOPPING:
            score += 16.0

        score += (max(0, min(100, state.buyer_patience)) + max(0, min(100, state.seller_trust))) * 0.09
        score += 8.0 if state.inspection_status == InspectionType.DETAILED else (4.0 if state.inspection_status == InspectionType.QUICK else 0.0)
        score += 6.0 if detected else (-10.0 if (defect is not None and state.purchased) else 0.0)
        if state.purchased and state.initial_budget > 0:
            score += min(5.0, max(0.0, state.buyer_budget / state.initial_budget) * 20.0)
        if ending == EndingType.NEGOTIATION_CRISIS or state.seller_walked_away:
            score -= 3.0
        return max(0, min(100, int(round(score))))

    def _best_decision(self, state: GameState, savings: int, pct: float, defect: Optional[Defect], detected: bool) -> str:
        defect_r = self._event_rounds(state, ScoringEventType.DEFECT_EVIDENCE)
        persuade_r = self._event_rounds(state, ScoringEventType.RESPECTFUL_PERSUASION)
        conc_r = self._event_rounds(state, ScoringEventType.SELLER_FAIR_CONCESSION)
        ok_r = self._event_rounds(state, ScoringEventType.REASONABLE_OFFER)
        pat_r = self._event_rounds(state, ScoringEventType.PATIENT_APPROACH)

        if detected and defect:
            if not state.purchased:
                return f"Ürünü inceleyip '{defect.name}' kusurunu tespit ettikten sonra riskli satın alımdan vazgeçmeniz en doğru hamleniz oldu."
            return f"{f'{defect_r[0]}. turda ' if defect_r else ''}'{defect.name}' kusurunu tespit edip pazarlıkta indirim gerekçesi olarak kullanmanız (%{pct:.1f} tasarruf) en etkili kararınızdı."
        if state.inspection_status == InspectionType.DETAILED and state.purchased:
            return "Satın alma öncesinde veya sürecinde detaylı inceleme yaparak olası gizli kusur riskini sıfırlamanız en bilinçli adım oldu."
        hit = [r for r in persuade_r if r in conc_r]
        if hit:
            return f"{hit[0]}. turda saygılı ikna hamlesi ile satıcıdan anlamlı bir fiyat indirimi almanız pazarlığın kırılma noktası oldu."
        if state.purchased and pct >= 12.0 and state.final_price is not None:
            return f"Fiyatı {_TL(state.initial_price)} seviyesinden {_TL(state.final_price)} düzeyine çekerek {_TL(savings)} (%{pct:.1f}) tasarruf sağlamanız çok başarılı bir bütçe yönetimiydi."
        if persuade_r or PlayerIntervention.PERSUADE_SELLER in state.applied_interventions:
            return f"Satıcıyı ikna etmeye odaklanmanız güven seviyesini ({state.seller_trust}/100) destekleyen yapıcı bir hamle oldu."
        if pat_r or PlayerIntervention.BE_PATIENT in state.applied_interventions:
            return f"Sabırlı yaklaşımı koruyarak satıcı güvenini ({state.seller_trust}/100) ve pazarlık dengesini ayakta tutmanız en isabetli tercihti."
        if ok_r:
            return f"{ok_r[0]}. turda makul bir teklif sunarak görüşmenin devam etmesini sağlamanız olumlu bir adımdı."
        if state.inspection_status == InspectionType.QUICK:
            return "En azından hızlı inceleme yaparak ürünü tamamen körlemesine değerlendirmekten kaçınmanız faydalı bir önlem oldu."
        return f"{state.negotiation_round} tur boyunca başlangıç bütçenizi ({_TL(state.initial_budget)}) aşmadan süreci yönetmeniz temel bir disiplin sağladı."

    def _biggest_mistake(self, state: GameState, ending: EndingType, pct: float, defect: Optional[Defect], detected: bool) -> str:
        friction = sorted(set(self._event_rounds(state, ScoringEventType.LOWBALL_OFFER) + self._event_rounds(state, ScoringEventType.AGGRESSIVE_PRESSURE)))

        if ending == EndingType.HIDDEN_DEFECT or (state.purchased and defect is not None and not detected):
            return f"Ürünü detaylı incelemeden satın almanız nedeniyle '{defect.name if defect else 'gizli kusur'}' kusuru gözden kaçtı ve beklenmedik bir risk üstlenildi."
        if ending == EndingType.NEGOTIATION_CRISIS or state.seller_walked_away or (friction and state.seller_trust < 40):
            if state.buyer_patience <= 0 and state.seller_trust >= 40:
                return f"Uzayan gerilim ve reddedilen turlar alıcı sabrını sıfırladı ({state.buyer_patience}/100); sabrı koruyacak hamleler zamanında yapılmadı."
            if friction:
                return f"{', '.join(map(str, friction[:3]))}. turda aşırı düşük teklif veya agresif baskı uygulanması satıcı güvenini {state.seller_trust}/100 seviyesine düşürdü."
            return f"Satıcıyla güven ilişkisi yönetilemedi (güven: {state.seller_trust}/100) ve pazarlık masası dağıldı."
        if ending == EndingType.IMPATIENT_PURCHASE or (state.purchased and state.buyer_patience <= 30):
            if state.buyer_offers_count == 0:
                return "Hiç karşı teklif vermeden satıcının mevcut fiyatını hemen kabul etmeniz önemli bir indirim fırsatını kaçırmanıza yol açtı."
            return f"Alıcı sabrının {state.buyer_patience}/100 seviyesine gerilemesiyle yeterli fiyat avantajı sağlanmadan erken satın alma kararı verildi."
        if state.inspection_status == InspectionType.NONE:
            return "Pazarlık boyunca hiç ürün incelemesi yapılmaması, gizli kusurlara karşı elinizi zayıf ve korumasız bıraktı."
        if not state.purchased and state.negotiation_round >= state.max_rounds:
            return f"Maksimum {state.max_rounds} tur içinde ortak bir fiyat aralığına yaklaşılamadığı için süre doldu ve anlaşma kaçırıldı."
        if friction:
            return f"{', '.join(map(str, friction[:3]))}. turdaki sert veya aşırı düşük teklif satıcı direncini artırarak daha iyi bir indirim almanızı zorlaştırdı."
        if state.purchased and pct < 8.0:
            return f"Liste fiyatından yalnızca %{pct:.1f} indirim alınabildi; kademeli karşı teklif ve ikna hamleleriyle daha yüksek tasarruf mümkündü."
        return "Kritik bir hata yapılmadı; ancak birkaç tur daha kademeli teklif denenerek ekstra fiyat avantajı aranabilirdi."

    @staticmethod
    def _recommendation(state: GameState, ending: EndingType, pct: float, defect: Optional[Defect], detected: bool) -> str:
        tip = _PERSONALITY_TIPS.get(state.seller_personality, "Dengeli ve gerekçeli tekliflerle güven-sabır dengesini koruyun.")
        if ending == EndingType.IMPATIENT_PURCHASE and state.buyer_offers_count == 0:
            return f"İlk fiyatı hemen kabul etmek yerine mutlaka en az birkaç tur karşı teklif vererek pazarlık alanını test edin. {tip}"
        if state.inspection_status == InspectionType.NONE or (defect is not None and not detected):
            return f"Bir sonraki oyunda teklif vermeye başlamadan önce mutlaka 'Detaylı İnceleme' yapın. {tip}"
        if ending == EndingType.NEGOTIATION_CRISIS or state.seller_trust < 40:
            return f"Satıcı güvenini 40'ın altına düşürecek çok düşük tekliflerden kaçının; önce ikna veya sabırlı yaklaşım ile ortamı yumuşatın. {tip}"
        if ending == EndingType.IMPATIENT_PURCHASE or state.buyer_patience < 40:
            return f"Son turlara kalmadan önce 'Sabırlı Ol' müdahalesini ve ikna hamlelerini kullanarak sabrınızı koruyun. {tip}"
        if not state.purchased:
            return f"Orta turlarda satıcı teklifi ile kendi teklifiniz arasındaki farkı kademeli daraltarak zamanında uzlaşma zemini kurun. {tip}"
        if pct < 10.0:
            return f"İlk teklifinizi biraz daha iddialı ama makul sınırda tutup satıcıdan ek indirim koparmak için ikna hamlesini değerlendirin. {tip}"
        return f"Mevcut stratejiniz güçlü çalıştı ({state.seller_personality.display_name} satıcıya karşı %{pct:.1f} verim). {tip}"
