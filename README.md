# 🔒 DocAssistant

**%100 Yerel · KVKK/GDPR Uyumlu · Veri Dışarı Çıkmaz**

Windows üzerinde çalışan, tamamen yerel bir Retrieval-Augmented Generation (RAG) uygulaması.

---

## 🚀 Kurulum (2 Adım)

### 1. Önce Ollama'yı Kur
[https://ollama.com](https://ollama.com) adresinden Ollama'yı indirip kur.

### 2. setup.bat Çalıştır
```cmd
setup.bat
```
Bu script:
- Python sanal ortamı oluşturur
- Tüm bağımlılıkları yükler
- Llama 3.1 modelini indirir (~4-5 GB, bir kez)

### 3. Her Seferinde: run.bat
```cmd
run.bat
```
Tarayıcında `http://localhost:8501` otomatik açılır.

---

## 🏗️ Mimari

```
Kullanıcı → Streamlit UI
               ↓
        DocumentProcessor
        (PDF/DOCX/TXT okuma + Semantic Chunking)
               ↓
        SentenceTransformers Embedding
        (all-MiniLM-L6-v2, tamamen yerel)
               ↓
        ChromaDB (Kalıcı, db_storage/ klasöründe)
               ↓
        Ollama (llama3.1, localhost:11434)
               ↓
        Yanıt + Kaynak Atıf + Benzerlik Skoru
```

## 🔧 Desteklenen Dosya Tipleri
- PDF (`.pdf`)
- Word (`.docx`)
- Düz Metin (`.txt`)
- Markdown (`.md`)

## 📁 Klasör Yapısı
```
docassistant/
├── app/
│   ├── main.py              # Streamlit uygulaması
│   ├── document_processor.py # Dosya okuma & bölümleme
│   ├── rag_engine.py         # ChromaDB + Ollama RAG
│   └── ui_components.py      # CSS & UI bileşenleri
├── db_storage/               # ChromaDB kalıcı verisi
├── uploaded_docs/            # Yüklenen dosyalar
├── logs/                     # Günlük soru-cevap logları
├── feedback/                 # Kullanıcı geri bildirimleri
├── requirements.txt
├── setup.bat                 # Tek seferlik kurulum
└── run.bat                   # Her seferinde çalıştır
```

## ⚙️ Model Değiştirme
`app/rag_engine.py` dosyasında:
```python
OLLAMA_MODEL = "llama3.1"   # mistral, phi3, llama3.2 vb.
```
İstediğiniz modeli `ollama pull <model>` ile indirip bu satırı güncelleyin.
