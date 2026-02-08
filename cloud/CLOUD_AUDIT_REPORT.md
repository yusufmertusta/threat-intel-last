# Cloud Server Security & Architecture Audit Report

**Role:** Senior Backend Architect
**Date:** 2026-02-05
**Scope:** `backend/cloud`

## 1. Security & Trust Boundary

### [backend/cloud/api.py]: Input Validation Bypass
*   **Bulgu:** `/ingest`, `/ingest/custom-list` ve `/ingest/false-positive` endpoint'leri veriyi `List[dict]` olarak alıyor. Pydantic şema doğrulaması (örneğin `List[ThreatLog]`) kullanılmamış.
*   **Risk:** Zehirli veri (malformed data), eksik alanlar veya beklenmedik tipler manuel `get()` metodlarıyla işlenmeye çalışılıyor. Bu durum "Garbage In" riskini artırır ve kodun kırılganlığını yükseltir.
*   **Düzeltme Önerisi:** Endpoint imzalarını `List[ThreatLog]`, `List[CustomList]` ve `List[FalsePositiveReport]` olarak güncelle. FastAPI/Pydantic'in otomatik validasyonunu kullan.

### [backend/cloud/api.py]: Insecure CORS
*   **Bulgu:** `main.py` içinde `allow_origins=["*"]` tanımlı.
*   **Risk:** Herhangi bir web sitesi tarayıcı üzerinden API'ye istek atabilir. Production ortamı için çok geniş.
*   **Düzeltme Önerisi:** Sadece Frontend'in çalıştığı domain/IP'ye izin ver veya On-Prem agentlar için API Key doğrulamasını sıkılaştırıp CORS'u tamamen kapat (Agentlar tarayıcı değil, CORS onları etkilemez ama Browser tabanlı yönetim paneli için kısıtlanmalı).

### [backend/cloud/api.py]: Lack of Rate Limiting
*   **Bulgu:** Kodda herhangi bir Rate Limiting (hız sınırlaması) mekanizması görülmedi.
*   **Risk:** Bir agent döngüye girip (veya saldırı altında) sunucuyu DDoS edebilir.
*   **Düzeltme Önerisi:** `slowapi` veya Nginx/API Gateway seviyesinde IP/Token bazlı rate limiting uygula.

## 2. Stateless & Scalability

### [backend/cloud/main.py]: Embedded Background Workers
*   **Bulgu:** `lifespan` içinde `OSINTWorker` ve `api.py` içinde `ReputationWorker` thread olarak başlatılıyor.
*   **Risk:** Eğer sunucu birden fazla worker process (örn: `gunicorn -w 4`) ile çalıştırılırsa, her process kendi worker thread'ini başlatır. Bu da 4x OSINT sorgusu, 4x DB yükü ve Race Condition demektir.
*   **Düzeltme Önerisi:** Worker'ları API sürecinden ayır. `python -m backend.cloud.worker` gibi ayrı bir systemd servisi veya Docker container olarak çalıştır.

### [backend/cloud/api.py]: Sync Blocking Operations
*   **Bulgu:** Bazı veritabanı sorguları ve işlemler senkron (sync) olarak yazılmış (FastAPI default thread pool kullansa da).
*   **Düzeltme Önerisi:** I/O yoğun işlemler (DB, External API) için `async/await` yapısına tam geçiş yap (SQLModel `AsyncSession` ile).

## 3. API Contract

### [backend/cloud/api.py]: No API Versioning
*   **Bulgu:** Endpointler doğrudan `/ingest` gibi kök dizin veya `/api` altında. Versiyon bilgisi (v1) yok.
*   **Risk:** Agent tarafında veri formatı değişirse eski agentların isteği patlar. Geriye dönük uyumluluk zorlaşır.
*   **Düzeltme Önerisi:** URL yapısını `/api/v1/...` olarak güncelle. Router'ı buna göre prefix'le.

## 4. Environment & Missing Files

### [EKSİK]: Dockerization
*   **Durum:** Proje kök dizininde `Dockerfile` ve `.dockerignore` yok.
*   **Öneri:** Uygulamanın bağımlılıkları ve çalışma ortamını izole etmek için Multi-stage build içeren bir Dockerfile oluştur.

### [EKSİK]: Production Server Config
*   **Durum:** `gunicorn.conf.py` yok. `start_cloud.sh` doğrudan `uvicorn` kullanıyor.
*   **Öneri:** Production için Gunicorn arkasında Uvicorn worker'lar kullanılmalı (Process Manager).

### [requirements.txt]: Unnecessary Dependencies
*   **Bulgu:** `sshtunnel` kütüphanesi Cloud sunucusunda gereksiz (Sadece On-Prem kullanıyor).
*   **Öneri:** Cloud ve On-Prem için `requirements-cloud.txt` ve `requirements-onprem.txt` olarak ayır.

## Özet Aksiyon Planı
1.  **Refactor:** API endpoint input tiplerini Pydantic modelleriyle değiştir.
2.  **Architecture:** Worker threadlerini main.py'den sök, ayrı çalıştırılabilir hale getir.
3.  **Config:** Dockerfile ve Gunicorn konfigürasyonlarını ekle.
4.  **Security:** CORS ve Rate Limit ekle.
