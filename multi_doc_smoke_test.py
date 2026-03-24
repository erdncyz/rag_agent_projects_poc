from pathlib import Path

from app.config import get_settings
from app.services.rag_service import RagService

settings = get_settings()
service = RagService(settings)

doc1 = Path("data/uploads/hr_policy.txt")
doc2 = Path("data/uploads/security_guide.txt")

doc1.write_text(
    "İnsan kaynakları politikası kapsamında işe alım, onboarding ve eğitim süreçleri tanımlanır. "
    "Yeni çalışanların ilk hafta oryantasyon eğitimine katılması gerekir.",
    encoding="utf-8",
)

doc2.write_text(
    "Bilgi güvenliği rehberi kapsamında parola politikası, çok faktörlü kimlik doğrulama ve erişim kontrolü tanımlanır. "
    "Parolalar belirli aralıklarla güncellenmelidir.",
    encoding="utf-8",
)

print("1) Belgeler ingest ediliyor...")
print(service.ingest_document(doc1))
print(service.ingest_document(doc2))

print("\n2) Tüm belgelerde retrieve...")
res_all = service.retrieve("Oryantasyon süreci nasıl tanımlanır?", top_k=6)
print("Tüm belgelerde sonuç sayısı:", len(res_all))

print("\n3) Yalnızca hr_policy filtresiyle retrieve...")
res_hr = service.retrieve(
    "Oryantasyon süreci nasıl tanımlanır?",
    top_k=6,
    source_filter="hr_policy",
)
print("HR filtresi sonuç sayısı:", len(res_hr))

print("\n4) Belge listesi...")
docs = service.list_documents()
print(docs)

print("\n5) Yalnızca security_guide filtresiyle answer...")
answer = service.answer(
    "Parola politikası hakkında ne söyleniyor?",
    top_k=6,
    source_filter="security_guide",
)
print(answer["answer"])
print("Kullanılan belgeler:", answer["retrieved_sources"])