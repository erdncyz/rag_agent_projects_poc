# Agentic Çok Dokümanlı RAG Asistanı

Bu proje, Erdinç Yılmaz için hazırlanmış, gelişmiş bir **Agentic Multi-Document RAG (Retrieval-Augmented Generation)** asistanıdır. Kullanıcıların yüklediği PDF, TXT ve MD dosyaları üzerinde akıllı aramalar yaparak kurumsal ve profesyonel yanıtlar üretir.

## Özellikler

- **Çoklu Doküman Desteği:** Aynı anda birden fazla doküman yüklenebilir ve sorgulanabilir.
- **Agentic Planlama:** Karmaşık soruları alt görevlere bölerek farklı dokümanlardan sentezlenmiş yanıtlar oluşturur.
- **Modern UI:** Kullanıcı dostu, temiz ve modern bir web arayüzü.
- **Sayfa Bazlı Kaynak Gösterimi:** Yanıtlarda kullanılan kaynakların sayfa numaralarıyla birlikte referans verilmesi.
- **Esnek Filtreleme:** İstenilen dokümanlar üzerinde spesifik sorgulamalar yapabilme.
- **Vektör Veritabanı:** ChromaDB kullanılarak hızlı ve etkili doküman indeksleme.

## Teknoloji Yığıtı

- **Backend:** FastAPI (Python)
- **Frontend:** Vanilla JS & CSS
- **LLM / Embedding:** Ollama (Llama3, nomic-embed-text vb.)
- **Veritabanı:** ChromaDB
- **Şablon Motoru:** Jinja2

## Kurulum ve Çalıştırma

1.  **Gereksinimler:** Python 3.10+, Ollama.
2.  **Sanal Ortam Oluşturun:**
    ```bash
    python -m venv .venv
    source .venv/bin/activate  # macOS/Linux
    ```
3.  **Bağımlılıkları Yükleyin:**
    ```bash
    pip install -r requirements.txt
    ```
4.  **.env Dosyasını Hazırlayın:**
    `.env.example` dosyasını `.env` olarak kopyalayın ve gerekli API anahtarlarını/konfigürasyonları girin.
5.  **Uygulamayı Başlatın:**
    ```bash
    python -app/main.py  # Veya uvicorn app.main:app --reload
    ```

## Geliştirici

**Erdinç Yılmaz**
