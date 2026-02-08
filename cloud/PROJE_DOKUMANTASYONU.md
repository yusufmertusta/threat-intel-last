# Threat Intel Projesi - Teknik Dökümantasyon

Bu döküman, **Threat Intel** projesinin mimari yapısını, kullanılan teknolojileri, bileşenleri ve çalışma mantığını detaylı bir şekilde açıklamaktadır. Proje, merkezi bir tehdit istihbaratı (Cloud) ve müşteri lokasyonlarında çalışan uç birimlerden (On-Prem) oluşan dağıtık bir yapıya sahiptir.

## 1. Genel Bakış

Proje, siber tehdit istihbaratını (CTI) toplamak, analiz etmek, puanlamak ve dağıtmak amacıyla geliştirilmiştir. İki ana bacaktan oluşur:

1.  **Cloud (Bulut / Merkez):**
    *   Farklı OSINT (Açık Kaynak İstihbarat) kaynaklarından veri toplar.
    *   On-Prem cihazlardan gelen tehdit loglarını ve şüpheli durumları karşılar.
    *   Toplanan verileri birleştirerek (Aggregation) ve puanlayarak (Reputation Scoring) merkezi bir istihbarat havuzu oluşturur.
    *   Global kara/beyaz listeleri yönetir.
    *   Web arayüzü üzerinden yönetim ve raporlama sağlar.

2.  **On-Prem (Yerel / Müşteri):**
    *   Müşteri ağında çalışır.
    *   Firewall ve güvenlik cihazlarından Syslog (UDP 5514) üzerinden log toplar.
    *   Logları analiz eder, tehditleri tespit eder.
    *   Güvenli bir tünel üzerinden logları ve tespit edilen veya paylaşılan özel listeleri Cloud'a senkronize eder.

## 2. Mimari Yapı

Proje, **Mikroservis benzeri** modüler bir yapıda, Python (FastAPI) backend ve React frontend mimarisi üzerine kurulmuştur. Veritabanı olarak PostgreSQL kullanılmaktadır.

### İletişim Akışı
*   **Cloud -> Dış Dünya:** OSINT API'leri (USOM, ThreatFox, AbuseIPDB vb.) ile HTTPS üzerinden konuşur.
*   **On-Prem -> Cloud:** On-Prem sunucusu, Cloud sunucusuna **SSH Tüneli** (Reverse veya Local Port Forwarding) kurarak güvenli bir kanal oluşturur. Tüm API istekleri bu tünel üzerinden yerel portlara yönlendirilir, böylece Cloud API'si doğrudan internete açılmak zorunda kalmaz (veya sadece tünel üzerinden kabul eder).
*   **Frontend -> Backend:** React uygulaması, REST API üzerinden Backend ile haberleşir.

## 3. Kullanılan Teknolojiler

### Backend
*   **Dil:** Python 3.9+
*   **Web Framework:** **FastAPI** (Yüksek performanslı, asenkron API).
*   **ORM (Veritabanı Katmanı):** **SQLModel** (SQLAlchemy ve Pydantic tabanlı).
*   **Veritabanı:** PostgreSQL (`psycopg2-binary` sürücüsü ile).
*   **Sunucu:** **Uvicorn** (ASGI Server).
*   **SSH Tünel:** `sshtunnel` kütüphanesi (On-Prem ve Cloud arası güvenli veri aktarımı için).
*   **Arkaplan İşleri:** Python `threading` modülü (Worker'lar için basit threading yapısı).
*   **Loglama:** Python `logging` modülü.
*   **GeoIP:** `geoip2` ve `geolite2` (IP adresi coğrafi konum tespiti için).

### Frontend
*   **Framework:** **React** (Vite build tool ile).
*   **UI Kütüphanesi:** **Ant Design (antd)** (Hazır bileşenler ve tema desteği).
*   **Routing:** `react-router-dom`.
*   **HTTP İstekleri:** `axios` (veya `fetch` API sarmalayıcıları).
*   **Tarih/Saat:** `dayjs` (Timezone yönetimi için).

## 4. Sistem Bileşenleri ve Detaylı İşleyiş

### A. Backend - Cloud (Merkez)
Klasör: `backend/cloud/`

Cloud tarafı, sistemin beynidir. Ana sorumluluğu veri zenginleştirme ve merkezi veritabanı yönetimidir.

1.  **OSINT Worker (`worker.py`):**
    *   Belirli aralıklarla (varsayılan 1 saat) çalışır.
    *   Tanımlı istemciler (`USOMClient`, `ThreatFoxClient`, `AbuseIPDBClient` vb.) üzerinden dış kaynaklardan IOC (Indicator of Compromise) çeker.
    *   Gelen veriyi `AggregatedIOC` tablosuna yazar. Eğer IOC zaten varsa, "son görülme" tarihini günceller ve kaynak listesine yeni kaynağı ekler.
    *   İlk itibar puanını (reputation score) hesaplar.

2.  **Reputation Worker (`reputation_worker.py`):**
    *   IOC'lerin puanlarını dinamik olarak günceller.
    *   Onaylanan "False Positive" bildirimlerini işler ve ilgili IOC'leri veritabanından temizler.
    *   Puanlama algoritması: Kaynak sayısı, görülme sıklığı ve kaynağın güvenilirliğine göre 0-100 arası bir risk skoru üretir.

3.  **API Servisi (`api.py` & `main.py`):**
    *   Frontend ve On-Prem servisler için REST endpoint'leri sunar.
    *   `/ingest`: On-Prem'den gelen verilerin kabul edildiği nokta.
    *   `/dashboard`: İstatistiksel verilerin sunulduğu nokta.
    *   `/lists`: Kara/beyaz liste yönetimi.

4.  **Veritabanı Modelleri (`backend/shared/models.py`):**
    *   `AggregatedIOC`: Tüm birleştirilmiş tehdit verisi.
    *   `CustomList`: Kullanıcı tanımlı özel listeler.
    *   `ThreatLog`: On-Prem cihazlardan toplanan loglar.
    *   `Settings`: Sistem ayarları.

### B. Backend - On-Prem (Uç Birim)
Klasör: `backend/onprem/`

Müşteri tarafında çalışan, veri toplayan ve merkeze ileten ajandır.

1.  **Syslog Collector (`syslog_collector.py`):**
    *   **UDP 5514** portunu dinler.
    *   Gelen logları **CEF (Common Event Format)** formatında parse eder.
    *   **GeoIP** kullanarak IP adreslerinin ülke bilgisini bulur.
    *   İç ağ (Internal IP) trafiğini ve beyaz listedeki IP'leri filtreler.
    *   Tehdit içeren logları `ThreatLog` tablosuna kaydeder.
    *   Aynı tehdit/IP çifti tekrar gelirse, yeni kayıt oluşturmak yerine sayaç (`count`) artırır (Deduplication).

2.  **Sync Service (`sync_service.py`):**
    *   Cloud ile veri senkronizasyonunu yönetir.
    *   **SSH Tüneli** üzerinden Cloud API'sine erişir (Güvenlik duvarı arkasından güvenli çıkış).
    *   **Neleri Senkronize Eder?**
        *   `ThreatLog` (Tespit edilen tehditler).
        *   `FalsePositiveReport` (Yanlış alarm bildirimleri).
        *   `CustomList` (Cloud ile paylaşılması işaretlenen özel listeler).
    *   Senkronizasyon sonrası yerel veritabanında "son senkronize edilen ID" bilgisini günceller.

3.  **Tunnel Manager (`tunnel.py`):**
    *   On-Prem cihazın Cloud sunucusuna SSH tüneli kurmasını sağlar.
    *   Genellikle Cloud veritabanına veya API portuna (9000) yerel bir porttan (örn. localhost:12345) erişim sağlar.

### C. Frontend
Klasör: `frontend/`

*   Kullanıcıların sistemi yönettiği arayüzdür.
*   **Vite** ile derlenir, **SPA (Single Page Application)** olarak çalışır.
*   **Ant Design** tema sistemi sayesinde Dark/Light mode desteği sunar (`ThemeContext`).
*   **CloudLayout.jsx**: Cloud yönetim paneli düzeni. Dashboard, Listeler, Ayarlar gibi sayfalara erişim sağlar.
*   **Global State**: `AuthContext` (Oturum yönetimi) ve `ThemeContext` (Görünüm) ile uygulama genelinde durum yönetimi yapılır.

## 5. Veritabanı Şeması (Önemli Tablolar)

*   **AggregatedIOC:** `ioc_value` (IP/Domain), `type` (IP, Hash, Domain), `reputation_score`, `sources` (JSON).
*   **ThreatLog:** `customer_id`, `source_ip`, `severity`, `threat_id_name`, `count`.
*   **CustomList:** `list_type` (Blacklist/Whitelist), `ioc_value`, `shared_with_cloud` (Boolean).
*   **Settings:** `edl_iplist` (Hangi listelerin aktif olduğu), `ssh_host`, `customer_id`.

## 6. Kurulum ve Çalıştırma

Sistem `bash` scriptleri ile kolayca başlatılabilir.

*   **Cloud Başlatma:**
    ```bash
    ./start_cloud.sh
    ```
    Bu komut `backend.cloud.worker`'ı arkaplanda, `backend.cloud.main`'i (API) ise 9000 portunda başlatır.

*   **On-Prem Başlatma:**
    ```bash
    ./start_onprem.sh
    ```
    Bu komut `backend.onprem.main` servisini 9001 portunda başlatır. Başlangıçta Syslog Collector ve Sync Service thread'leri otomatik ayağa kalkar.

## 7. Güvenlik Önlemleri

*   **SSH Tünelleme:** On-Prem cihazlar Cloud'a doğrudan public IP üzerinden veritabanı bağlantısı açmaz. Şifreli SSH tüneli kullanılır.
*   **JWT Authentication:** Kullanıcı oturumları JSON Web Token ile korunur.
*   **Parola Hashleme:** Kullanıcı şifreleri `bcrypt` ile hashlenerek saklanır.
*   **İç Ağ Filtresi:** Syslog toplayıcı, iç ağdan gelen (10.0.0.0/8 vb.) trafiği saldırı olarak algılamaz (False Positive önleme).
