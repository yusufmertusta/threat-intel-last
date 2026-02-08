# Cyber Threat Intelligence Platform - Proje Dokümantasyonu

Bu belge, **Cyber Threat Intelligence** projesinin mimarisini, bileşenlerini, teknolojilerini ve çalışma mantığını detaylı bir şekilde açıklamaktadır. İşbu proje **On-Premise (Yerel)** ve **Cloud (Bulut)** olmak üzere iki ana modülden oluşur ve hibrit bir yapıda çalışır.

---

## 1. Proje Özeti (Executive Summary)

Bu sistem, kuruluşların siber tehdit istihbaratını (CTI) yönetmesini, firewall ve güvenlik cihazlarından gelen logları analiz etmesini ve merkezi bir bulut sunucusu ile senkronize çalışarak güncel tehdit verilerini (IOC - Indicators of Compromise) almasını sağlayan kapsamlı bir platformdur.

*   **On-Premise Modülü:** Müşterinin kendi sunucularında çalışır. Syslog toplayarak yerel ağdaki tehditleri tespit eder, firewall entegrasyonu sağlar ve buluttan gelen tehdit listelerini indirir.
*   **Cloud Modülü:** Merkezi yönetim sunucusudur. Farklı kaynaklardan (OSINT vb.) tehdit verilerini toplar, işler ve On-Premise istemcilere sunar. Ayrıca On-Premise sistemlerden gelen anonimleştirilmiş tehdit istatistiklerini toplar.

---

## 2. Mimari Yapı (Architecture)

Sistem Modern Web Mimarisi prensiplerine uygun olarak, Frontend ve Backend ayrımıyla tasarlanmıştır.

### 2.1. Yüksek Seviye Bileşen Diyagramı

```mermaid
graph TD
    subgraph "Cloud Server"
        CloudAPI[Cloud API (FastAPI)]
        CloudDB[(PostgreSQL)]
        OSINT[OSINT Worker]
        CloudFE[Cloud Dashboard (React)]
    end

    subgraph "On-Premise Client (Customer Network)"
        OnPremAPI[On-Prem API (FastAPI)]
        OnPremDB[(SQLite - onprem.db)]
        SyslogCol[Syslog Collector (UDP 5514)]
        CloudPoller[Cloud Poller Service]
        SyncService[Sync Service]
        OnPremFE[On-Prem Dashboard (React)]
        Firewall[Firewall / Security Devices]
    end

    %% Connections
    Firewall -- Syslog (UDP) --> SyslogCol
    CloudPoller -- HTTPS (Download Lists) --> CloudAPI
    SyncService -- HTTPS (Push Logs/Stats) --> CloudAPI
    OnPremFE -- HTTP/JSON --> OnPremAPI
    CloudFE -- HTTP/JSON --> CloudAPI
    OSINT -- Internal --> CloudDB
```

---

## 3. Kullanılan Teknolojiler

Proje, performans, ölçeklenebilirlik ve bakım kolaylığı sağlamak amacıyla modern teknolojiler kullanılarak geliştirilmiştir.

### Backend (Python)
*   **Dil:** Python 3.10+
*   **Web Framework:** **FastAPI** (Yüksek performanslı, asenkron API framework'ü).
*   **Sunucu:** **Uvicorn** (ASGI sunucusu).
*   **ORM (Veritabanı Katmanı):** **SQLModel** (Pydantic ve SQLAlchemy tabanlı modern ORM).
*   **Veritabanı:**
    *   **On-Prem:** **SQLite** (Hafif, kurulum gerektirmeyen, dosya tabanlı).
    *   **Cloud:** **PostgreSQL** (Güçlü, ilişkisel veritabanı).
*   **Diğer Kütüphaneler:**
    *   `sshtunnel`: (Eski yapıda tünelleme için, şimdi HTTPS'e geçiş aşamasında).
    *   `requests`: HTTP istekleri için.
    *   `python-jose`: JWT Token işlemleri için.
    *   `passlib`: Şifre hashleme (bcrypt) için.
    *   `geoip2`: IP adresi coğrafi konum tespiti için.

### Frontend (JavaScript/React)
*   **Framework:** **React** (v18).
*   **Build Tool:** **Vite** (Hızlı derleme ve geliştirme ortamı).
*   **UI Kütüphanesi:** **Ant Design (antd)** (Profesyonel kurumsal UI bileşenleri).
*   **Grafik/Chart:** **Recharts**.
*   **HTTP Client:** **Axios**.
*   **Routing:** **React Router v6**.

### Sistem Yonetimi & DevOps
*   **Servis Yönetimi:** **Systemd** (`.service` dosyaları).
*   **Ortam Yönetimi:** `venv` (Python Virtual Environment).
*   **Konfigürasyon:** `.env` dosyaları.

---

## 4. Dizin Yapısı (Directory Structure)

Proje `threat-intel` klasörü altında organize edilmiştir.

```text
threat-intel/
├── backend/                  # Backend Kaynak Kodları
│   ├── cloud/                # Cloud tarafı kodları
│   │   ├── api.py            # Cloud API endpointleri
│   │   ├── main.py           # Cloud giriş noktası
│   │   └── worker.py         # OSINT veri toplama servisi
│   ├── onprem/               # On-Prem tarafı kodları
│   │   ├── api.py            # On-Prem API endpointleri
│   │   ├── database.py       # DB bağlantı ayarları
│   │   ├── main.py           # On-Prem giriş noktası
│   │   ├── syslog_collector.py # Syslog dinleme servisi
│   │   ├── cloud_poller.py   # Cloud'dan veri indirme servisi
│   │   └── sync_service.py   # Cloud'a veri gönderme servisi
│   └── shared/               # Ortak kullanılan modeller ve araçlar
│       ├── models.py         # Veritabanı modelleri (Tablolar)
│       └── utils.py          # Yardımcı fonksiyonlar
├── frontend/                 # React Frontend Projesi
│   ├── src/                  # Kaynak kodlar
│   ├── dist/                 # Build edilmiş statik dosyalar
│   ├── vite.config.js        # Vite konfigürasyonu
│   └── package.json          # JS bağımlılıkları
├── downloads/                # İndirilen tehdit listeleri (txt formatında)
├── onprem.db                 # Yerel SQLite veritabanı dosyası
├── requirements.txt          # Python bağımlılık listesi
├── start_onprem.sh           # On-Prem başlatma scripti
├── start_cloud.sh            # Cloud başlatma scripti
└── .env                      # Ortam değişkenleri (Gizli anahtarlar vb.)
```

---

## 5. Detaylı Modül Çalışma Mantığı

### 5.1. On-Premise (Yerel Sunucu) Çalışma Mantığı

Bu modül, müşterinin iç ağında çalışır ve dış dünyadan ziyade iç güvenliğe odaklanır. 4 ana bileşenden oluşur:

1.  **FastAPI Backend Server (`main.py`):**
    *   Sistemin beynidir. Tüm servisleri (Collector, Poller, Sync) bu süreç başlatır ve yönetir (`lifespan` event handler içinde).
    *   API isteklerini karşılar (Dashboard verileri, Ayarlar, Listeler).
    *   Statik dosyaları (`frontend/dist`) sunarak SPA (Single Page Application) deneyimi sağlar.

2.  **Syslog Collector (`syslog_collector.py`):**
    *   Arka planda çalışan bir `Thread`'dir.
    *   **UDP 5514** portunu dinler (Firewall'lar genelde bu porta log gönderir).
    *   Gelen logları **CEF (Common Event Format)** formatına göre parse eder.
    *   IP adreslerinin GeoIP veritabanı ile ülkesini tespit eder.
    *   Logları `onprem.db` veritabanına kaydeder.
    *   Otomatik olarak "ThreatLog" tablosunu doldurur ve istatistikleri günceller.

3.  **Cloud Poller (`cloud_poller.py`):**
    *   Belirli aralıklarla (Service Loop) Cloud API'ye bağlanır.
    *   Güncel tehdit listelerini (Blacklist, Whitelist, IP/Domain listeleri) indirir.
    *   Bu listeleri `downloads/` klasörüne `.txt` dosyaları olarak kaydeder (`iplist.txt`, `domainlist.txt`).
    *   Bu dosyalar daha sonra Firewall'lar tarafından **EDL (External Dynamic List)** olarak kullanılır.

4.  **Sync Service (`sync_service.py`):**
    *   Yerel verilerin Cloud ile senkronizasyonunu sağlar.
    *   **Süreç:**
        1.  Cloud API'ye `Authentication` yapar ve Token alır.
        2.  **False Positive (FP):** Kullanıcının yanlış alarm olarak işaretlediği logları Cloud'a bildirir.
        3.  **Custom Lists:** Kullanıcının elle eklediği ve "Paylaş" dediği listeleri Cloud'a gönderir.
        4.  **Threat Logs:** Tespit edilen tehdit loglarını (anonimleştirilmiş veya ham) analiz için Cloud'a gönderir.

### 5.2. Cloud (Bulut Sunucu) Çalışma Mantığı

Merkezi istihbarat havuzudur.

1.  **OSINT Worker (`worker.py`):**
    *   Açık kaynak istihbarat kaynaklarını tarar.
    *   Toplanan verileri normalize eder ve veritabanına kaydeder.

2.  **Ingestion API (`api.py`):**
    *   On-Prem cihazlardan gelen verileri kabul eder.
    *   On-Prem cihazlardan gelen Custom List'leri ve FP bildirimlerini işler.
    *   Tüm veriyi birleştirerek "Aggregated IOC" (Birleştirilmiş Tehdit Göstergeleri) tablosunu oluşturur.

---

## 6. Veri Akışı ve Senaryolar

### Senaryo 1: Firewall Log Analizi
1.  Firewall, şüpheli bir paket algılar ve `Syslog` üzerinden On-Prem sunucuya gönderir.
2.  `SyslogCollector` paketi yakalar, kaynak IP'nin ülkesini bulur.
3.  Veritabanına `Severity: High`, `Type: Firewall` olarak kaydeder.
4.  Kullanıcı Dashboard'da canlı olarak logu görür.
5.  `SyncService`, bu logu buluta raporlar.

### Senaryo 2: Tehdit Listesi Güncellemesi
1.  Kullanıcı Dashboard üzerinden manuel olarak bir IP'yi (örn: `1.2.3.4`) Blacklist'e ekler.
2.  API, bu IP'yi veritabanına ekler ve `downloads/blacklist_ip.txt` dosyasını günceller.
3.  Firewall, periyodik olarak `http://onprem-server:9000/txt/blacklist_ip.txt` adresini kontrol eder.
4.  Yeni IP'yi görür ve trafiğini engellemeye başlar.

---

## 7. Kurulum ve Çalıştırma

### Gereksinimler
*   Linux İşletim Sistemi (Ubuntu/Debian/CentOS)
*   Python 3.10+
*   Node.js & npm (Frontend build için)

### Servislerin Başlatılması

Sistem `systemd` servisleri olarak tanımlanmıştır.

**On-Premise Başlatma:**
```bash
sudo systemctl start threat-intel-onprem
# Veya manuel olarak:
./start_onprem.sh
```

**Cloud Başlatma:**
```bash
sudo systemctl start threat-intel-cloud
# Veya manuel olarak:
./start_cloud.sh
```

**Logları İzleme:**
```bash
tail -f onprem.log
tail -f backend.log
```
