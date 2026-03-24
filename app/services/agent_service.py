from __future__ import annotations

import logging

from app.config import Settings
from app.prompts import AGENT_SYNTHESIS_SYSTEM_PROMPT, build_agent_synthesis_prompt
from app.schemas import ToolTraceEntry
from app.services.agent_planner import AgentPlanner
from app.services.agent_tools import AgentTools


class AgentService:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.tools = AgentTools(settings)
        self.planner = AgentPlanner(settings)
        self.logger = logging.getLogger("agent_service")

    def _append_trace(
        self,
        trace: list[ToolTraceEntry],
        step_no: int,
        tool_name: str,
        input_summary: str,
        output_summary: str,
    ) -> None:
        if not self.settings.agent_enable_trace:
            return

        trace.append(
            ToolTraceEntry(
                step_no=step_no,
                tool_name=tool_name,
                input_summary=input_summary,
                output_summary=output_summary,
            )
        )

    def plan_preview(
        self,
        question: str,
        source_filter: str | None = None,
    ) -> dict:
        documents = self.tools.list_documents()
        available_sources = [doc["source_name"] for doc in documents]

        plan = self.planner.create_plan(
            question=question,
            source_filter=source_filter,
            available_sources=available_sources,
        )
        return plan.to_dict()

    def ask(
        self,
        question: str,
        top_k: int | None = None,
        source_filter: str | None = None,
    ) -> dict:
        top_k = top_k or self.settings.top_k
        trace: list[ToolTraceEntry] = []

        documents = self.tools.list_documents()
        available_sources = [doc["source_name"] for doc in documents]

        plan = self.planner.create_plan(
            question=question,
            source_filter=source_filter,
            available_sources=available_sources,
        )

        self.logger.info(
            "Agent plan oluşturuldu | intent=%s | selected_sources=%s",
            plan.intent,
            plan.selected_sources,
        )

        self._append_trace(
            trace=trace,
            step_no=1,
            tool_name="planner",
            input_summary=f"soru={question} | source_filter={source_filter}",
            output_summary=f"intent={plan.intent} | adımlar={plan.steps} | selected_sources={plan.selected_sources}",
        )

        if plan.intent == "list_documents":
            answer = self._format_document_listing(documents)
            return {
                "answer": answer,
                "mode": "agent",
                "trace": trace,
                "sources": [],
                "prompt_context_length": 0,
                "retrieved_pages": [],
                "source_count": 0,
                "retrieved_sources": [],
            }

        if plan.selected_sources:
            retrieved = self.tools.retrieve_by_sources(
                question=question,
                sources=plan.selected_sources,
                per_source_top_k=min(top_k, self.settings.agent_per_source_top_k),
            )
            self._append_trace(
                trace=trace,
                step_no=2,
                tool_name="retrieve_by_sources",
                input_summary=f"sources={plan.selected_sources} | per_source_top_k={self.settings.agent_per_source_top_k}",
                output_summary=f"{len(retrieved)} retrieval sonucu toplandı",
            )
        else:
            retrieved = self.tools.retrieve(
                question=question,
                top_k=top_k,
                source_filter=None,
            )
            self._append_trace(
                trace=trace,
                step_no=2,
                tool_name="retrieve_global",
                input_summary=f"top_k={top_k}",
                output_summary=f"{len(retrieved)} retrieval sonucu bulundu",
            )

        if not retrieved:
            answer = self._empty_context_message()
            return {
                "answer": answer,
                "mode": "agent",
                "trace": trace,
                "sources": [],
                "prompt_context_length": 0,
                "retrieved_pages": [],
                "source_count": 0,
                "retrieved_sources": [],
            }

        if self.tools.weak_context(retrieved):
            answer = self._abstain_message()
            preview_sources = retrieved[: min(3, len(retrieved))]
            return {
                "answer": answer,
                "mode": "agent",
                "trace": trace,
                "sources": preview_sources,
                "prompt_context_length": 0,
                "retrieved_pages": sorted({item.page for item in preview_sources if item.page is not None}),
                "source_count": len(preview_sources),
                "retrieved_sources": sorted(
                    {item.metadata.get("source") for item in preview_sources if item.metadata.get("source")}
                ),
            }

        selected = self.tools.select_context(retrieved)

        self._append_trace(
            trace=trace,
            step_no=3,
            tool_name="select_context",
            input_summary=f"retrieved_count={len(retrieved)}",
            output_summary=f"{len(selected)} bağlam parçası sentez için seçildi",
        )

        plan_summary = (
            f"intent={plan.intent} | "
            f"selected_sources={plan.selected_sources or 'all'} | "
            f"rationale={plan.rationale}"
        )

        user_prompt = build_agent_synthesis_prompt(
            question=question,
            plan_summary=plan_summary,
            trace_entries=trace,
            retrieved_chunks=selected,
            available_documents=documents,
        )

        answer = self.tools.chat(
            system_prompt=AGENT_SYNTHESIS_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        self._append_trace(
            trace=trace,
            step_no=4,
            tool_name="synthesize_answer",
            input_summary=f"context_count={len(selected)}",
            output_summary="Final agent cevabı üretildi",
        )

        retrieved_pages = sorted({item.page for item in selected if item.page is not None})
        retrieved_sources = sorted(
            {item.metadata.get("source") for item in selected if item.metadata.get("source")}
        )

        return {
            "answer": answer,
            "mode": "agent",
            "trace": trace,
            "sources": selected,
            "prompt_context_length": len(user_prompt),
            "retrieved_pages": retrieved_pages,
            "source_count": len(selected),
            "retrieved_sources": retrieved_sources,
        }

    def _format_document_listing(self, documents: list[dict]) -> str:
        if not documents:
            return (
                "Kısa Cevap:\nSistemde yüklü belge bulunmuyor.\n\n"
                "Adım Adım Değerlendirme:\n- Belge kataloğu kontrol edildi.\n- Aktif doküman bulunamadı.\n\n"
                "Sonuç:\nÖnce belge yüklenmesi gerekiyor.\n\n"
                "Kaynaklar:\nBelge bulunamadı"
            )

        lines = [
            "Kısa Cevap:",
            f"Sistemde toplam {len(documents)} belge bulunuyor.",
            "",
            "Adım Adım Değerlendirme:",
        ]

        for idx, doc in enumerate(documents, start=1):
            lines.append(
                f"- {idx}. belge: {doc['source_name']} | chunk: {doc['chunk_count']} | sayfalar: {doc['pages']}"
            )

        lines.extend([
            "",
            "Sonuç:",
            "Belge kataloğu yukarıda listelendi.",
            "",
            "Kaynaklar:",
            ", ".join(doc["source_name"] for doc in documents),
        ])
        return "\n".join(lines)

    def _empty_context_message(self) -> str:
        return (
            "Kısa Cevap:\nSoruya karşılık gelecek bir bağlam bulunamadı.\n\n"
            "Adım Adım Değerlendirme:\n- Ajan retrieval adımını çalıştırdı.\n- İlgili sonuç elde edilemedi.\n\n"
            "Sonuç:\nDaha spesifik bir soru sormayı veya uygun belge filtresi seçmeyi deneyin.\n\n"
            "Kaynaklar:\nYok"
        )

    def _abstain_message(self) -> str:
        return (
            "Kısa Cevap:\nSoruya güvenilir bir şekilde yanıt verecek kadar güçlü bağlam bulunamadı.\n\n"
            "Adım Adım Değerlendirme:\n- Ajan retrieval yaptı.\n- Ancak bağlam kalitesi güven eşiğini karşılamadı.\n\n"
            "Sonuç:\nSistem temkinli davranarak kesin yanıt vermemeyi tercih etti.\n\n"
            "Kaynaklar:\nBağlam yetersiz"
        )