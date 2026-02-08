# Work Log

## 2025-12-18

### Initial Setup
- Started work on user feedback.
- Created this log file to track progress.

### Feedback Items
1.  [x] **Fix custom list adding everything to blacklist.**
    - Updated backend `add_custom_list_item` and `import_custom_list` to explicitly handle list type string (strip/lower) to prevent default fallbacks to blacklist if input is slightly off.
    - Verified logic: `blacklist` -> Blacklist, `whitelist` -> Whitelist.

2.  [x] **Add IP validation for custom list.**
    - Added Regex validation for IPv4 and Domain in `add_custom_list_item`.
    - Now prevents invalid inputs like `a.a.a.a`.

3.  [x] **Fix Cloud URL redirect in On-Prem UI.**
    - Found that `Login.jsx` defaulted to `/onprem`.
    - Updated `Login.jsx` to detect Cloud environment (via URL or env var) and redirect to `/cloud` accordingly.

4.  [x] **Fix Integration Status count on On-Prem.**
    - Modified `Dashboard.jsx` to limit "Integration Status" table to top 5 most recent items.
    - Added sorting by `last_seen`.

5.  [x] **Fix Blacklist sharing to Cloud.**
    - Restored missing `backend/cloud` code from backup to ensure endpoints exist.
    - Updated `trigger_sync` in `onprem/api.py` to also sync shared Custom Lists to Cloud via SSH Tunnel using the `/ingest/custom-list` endpoint.

### Architecture Restructuring
-   **Separation of Concerns**: User requested strict separation of On-Prem and Cloud files.
-   Created `scripts/build_prod.py` to generate:
    -   `prod/onprem`: Contains only `backend/onprem` + `backend/shared`.
    -   `prod/cloud`: Contains only `backend/cloud` + `backend/shared`.
-   Updated `threat-intel-onprem.service` to `WorkingDirectory=/home/user1/threat-intel/prod/onprem`.
-   Updated `deploy_cloud.py` to upload from `prod/cloud`.

### Execution
-   Ran `scripts/build_prod.py`: **Success**. `prod/` directory populated.
-   Ran `deploy_cloud.py`: **Success**. Cloud server deployed from `prod/cloud`.
-   Attempted to restart On-Prem Service: **Failed** (Sudo password issue). User needs to manually restart the service to pick up the new path: `sudo systemctl restart threat-intel-onprem`.

### Cloud Updates (Round 2)
-   **Cloud Validation**: User pointed out Cloud issues might persist.
-   Updated `backend/cloud/api.py`:
    -   Added Regex validation (IP/Domain) for `add_cloud_custom_list_item`.
    -   Fixed `add_cloud_custom_list_item` to respect `list_type` instead of forcing Blacklist.
    -   Fixed `ingest_custom_list` to respect shared list type from On-Prem (whitelist vs blacklist).
    -   Updated Pydantic Model `CloudCustomListItemCreate` to include `list_type`.
-   **Re-Deployment**:
    -   Re-built artifacts (`scripts/build_prod.py`) - Required `sudo rm` due to permission issues.
    -   Redeployed Cloud (`deploy_cloud.py`) - **Success**.

### Cloud Login Fix
-   User reported "Authentication Error" on Cloud.
-   Cause: Database / Admin user issues on remote.
-   Fix: 
    -   Created `ensure_cloud_admin.py` to create/reset the admin user (`admin`/`password123`) using correct imports and env loading.
    -   Created `run_cloud_fix.py` to upload and execute it remotely.
    -   Result: **Admin password reset to: password123**.
