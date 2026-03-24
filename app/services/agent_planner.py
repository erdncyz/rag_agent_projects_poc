from __future__ import annotations

from dataclasses import asdict, dataclass

from app.config import Settings
from app.services.search_strategies import normalize_text, tokenize


@dataclass
class AgentPlan:
    intent: str
    steps: list[str]
    selected_sources: list[str]
    rationale: str

    def to_dict(self) -> dict:
        return asdict(self)


class AgentPlanner:
    def __init__(self, settings: Settings):
        self.settings = settings

    def create_plan(
        self,
        question: str,
        source_filter: str | None,
        available_sources: list[str],
    ) -> AgentPlan:
        normalized_q = normalize_text(question)

        if self._is_list_documents_query(normalized_q):
            return AgentPlan(
                intent="list_documents",
                steps=["list_documents"],
                selected_sources=[],
                rationale="Kullanıcı belge kataloğunu veya yüklü dokümanları istiyor.",
            )

        matched_sources = [source_filter] if source_filter else self._match_sources(
            normalized_q,
            available_sources,
        )

        if self._is_locate_source_query(normalized_q):
            selected = matched_sources or available_sources[: self.settings.agent_max_sources_to_probe]
            return AgentPlan(
                intent="locate_source",
                steps=["list_documents", "retrieve_by_sources", "synthesize"],
                selected_sources=selected,
                rationale="Soru, hangi belgenin konuya daha uygun olduğunu bulmayı gerektiriyor.",
            )

        if self._is_compare_query(normalized_q):
            selected = matched_sources or available_sources[: self.settings.agent_max_sources_to_probe]
            return AgentPlan(
                intent="compare_sources",
                steps=["list_documents", "retrieve_by_sources", "synthesize"],
                selected_sources=selected,
                rationale="Soru, birden fazla belge veya kaynak arasında karşılaştırma gerektiriyor.",
            )

        if matched_sources:
            return AgentPlan(
                intent="filtered_answer",
                steps=["retrieve_by_sources", "synthesize"],
                selected_sources=matched_sources,
                rationale="Soru, belirli belge kaynaklarına odaklı yanıt gerektiriyor.",
            )

        return AgentPlan(
            intent="global_answer",
            steps=["retrieve_global", "synthesize"],
            selected_sources=[],
            rationale="Soru genel retrieval ve ardından sentez ile cevaplanabilir.",
        )

    def _match_sources(
        self,
        normalized_question: str,
        available_sources: list[str],
    ) -> list[str]:
        q_tokens = set(tokenize(normalized_question))
        scored: list[tuple[int, str]] = []

        for source in available_sources:
            source_text = normalize_text(source.replace("_", " "))
            source_tokens = set(tokenize(source_text))
            overlap = len(q_tokens.intersection(source_tokens))
            if overlap > 0:
                scored.append((overlap, source))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored[: self.settings.agent_max_sources_to_probe]]

    def _is_list_documents_query(self, q: str) -> bool:
        keywords = [
            "hangi belgeler",
            "hangi dosyalar",
            "belge listesi",
            "dokuman listesi",
            "doküman listesi",
            "yuklu belgeler",
            "yüklü belgeler",
            "belgeleri listele",
            "dokumanlari listele",
            "dokümanları listele",
        ]
        return any(k in q for k in keywords)

    def _is_locate_source_query(self, q: str) -> bool:
        keywords = [
            "hangi belgede",
            "hangi belgelerden",
            "hangi dokumanda",
            "hangi dokümanda",
            "hangi kaynakta",
        ]
        return any(k in q for k in keywords)

    def _is_compare_query(self, q: str) -> bool:
        keywords = [
            "karşılaştır",
            "kiyasla",
            "kıyasla",
            "farki",
            "farkı",
            "farklari",
            "farkları",
        ]
        return any(k in q for k in keywords)