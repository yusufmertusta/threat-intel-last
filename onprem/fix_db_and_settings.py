import os
from sqlmodel import Session, select, create_engine, text
from backend.shared.models import Settings
from dotenv import load_dotenv

load_dotenv()

# On-Prem DB
db_path = "threat_intel.db"
if os.path.exists(db_path):
    print(f"Migrating On-Prem DB: {db_path}")
    engine = create_engine(f"sqlite:///{db_path}")
    
    with Session(engine) as session:
        # 1. Update SSH Port
        settings = session.exec(select(Settings)).first()
        if settings:
            print(f"Current Settings: Host={settings.ssh_host}, Port={settings.ssh_port}")
            if settings.ssh_port != 2222:
                settings.ssh_port = 2222
                settings.cloud_api_port = 9000
                session.add(settings)
                session.commit()
                print("Updated SSH Port to 2222 and Cloud Port to 9000")
        else:
            print("No settings found. Creating default...")
            new_settings = Settings(
                ssh_host="172.16.102.24",
                ssh_port=2222,
                ssh_username="s3e",
                ssh_password=os.getenv("SSH_PASSWORD", "Qaz12345"), # Fallback only for dev, strictly should be env
                cloud_api_port=9000,
                allowed_syslog_ips="*"
            )
            session.add(new_settings)
            session.commit()
            print("Created default settings.")
        
        # 2. Add Missing Columns to ThreatLog
        # SQLite doesn't support IF NOT EXISTS in ALTER TABLE nicely, so we wrap in try/except or check pragma
        try:
            session.exec(text("ALTER TABLE threatlog ADD COLUMN last_seen DATETIME"))
            print("Added column: last_seen")
        except Exception as e:
            print(f"Column last_seen might already exist: {e}")

        # 3. Add Indexes (SQLite style)
        try:
            session.exec(text("CREATE INDEX IF NOT EXISTS ix_threatlog_log_datetime ON threatlog (log_datetime)"))
            session.exec(text("CREATE INDEX IF NOT EXISTS ix_threatlog_source_ip ON threatlog (source_ip)"))
            print("Added indexes to ThreatLog")
        except Exception as e:
            print(f"Index creation error: {e}")

# Cloud DB (Postgres) - We need to run this on the Cloud Server
# I'll create a separate script for Cloud or just assume it's running via SSH command
