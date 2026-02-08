# Production Readiness Roadmap

**Last Updated:** 2026-01-03
**Current Phase:** Phase 2 (Planned)

---

## ✅ Phase 1: Stability & Foundation (Completed)
**Goal:** Ensure the system is reliable, recoverable, and basically optimized.

*   **Status:** [COMPLETED]
*   **Accomplishments:**
    *   **Service Management:** Migrated from manual `nohup` scripts to a robust `systemd` user service (`threat-intel-onprem`).
        *   *Result:* Automatic restart on failure, boot-time startup, proper log management.
    *   **Frontend Optimization:** Enabled minification in the build process.
        *   *Result:* Reduced asset size significantly (JS bundles ~800KB), improving page load speed.
    *   **Basic Security:** Removed hardcoded credentials (`Qaz...`) from maintenance scripts (`fix_db_and_settings.py`, `run_cloud_fix.py`).
        *   *Result:* Passwords are now safely loaded from the `.env` file.

---

## 🚧 Phase 2: Security & Hardening (Next Step)
**Goal:** Secure data in transit and strengthen authentication.

*   **Status:** [PLANNED / PENDING]
*   **Action Items:**
    1.  **Enable HTTPS:**
        *   Generate a self-signed SSL certificate.
        *   Configure the application server to serve traffic over encrypted `https://`.
        *   *Why:* Prevents interception of credentials and intelligence data.
    2.  **SSH Key Authentication:**
        *   Generate dedicated SSH keys for the On-Prem server.
        *   Deploy the Public Key to the Cloud Server.
        *   Update the Tunnel Manager to authenticate via Key instead of Password.
        *   *Why:* Eliminates the risk of weaker password-based brute force attacks.
    3.  **Application Server (Gunicorn):**
        *   Migrate from the development server (`uvicorn`) to a production-grade process manager (`gunicorn`).
        *   *Why:* Better handling of concurrent requests, worker timeouts, and resource management.

---

## 🔮 Phase 3: Scaling & Enterprise (Future)
**Goal:** Handle high volume log ingestion and multi-tenancy.

*   **Status:** [FUTURE]
*   **Potential Items:**
    *   **Database Migration:** Move from SQLite to PostgreSQL (On-Prem) to handle >50 logs/sec without locking.
    *   **Load Balancing:** Proper Nginx reverse proxy configuration.
    *   **Monitoring:** Prometheus/Grafana integration for system health metrics.
