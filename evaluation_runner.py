import json
from pathlib import Path

from app.config import get_settings
from app.services.rag_service import RagService

settings = get_settings()
service = RagService(settings)

dataset_path = Path("evaluation_dataset.json")
dataset = json.loads(dataset_path.read_text(encoding="utf-8"))

passed = 0
total = len(dataset)

for idx, item in enumerate(dataset, start=1):
    question = item["question"]
    source_filter = item.get("source_filter")
    expected_source = item.get("expected_source")
    must_contain = item.get("must_contain", [])

    result = service.answer(
        question=question,
        top_k=6,
        source_filter=source_filter,
    )

    answer_text = result["answer"].lower()
    retrieved_sources = result["retrieved_sources"]

    source_ok = expected_source in retrieved_sources if expected_source else True
    content_ok = all(term.lower() in answer_text for term in must_contain)

    success = source_ok and content_ok
    if success:
        passed += 1

    print(f"\n--- Test {idx} ---")
    print("Soru:", question)
    print("Beklenen kaynak:", expected_source)
    print("Bulunan kaynaklar:", retrieved_sources)
    print("İçerik kontrolü:", content_ok)
    print("Sonuç:", "PASS" if success else "FAIL")

print(f"\nGenel Sonuç: {passed}/{total} test geçti.")