from sqlmodel import Session, select
from backend.onprem.database import engine
from backend.shared.models import Settings

def check_and_update_settings():
    with Session(engine) as session:
        settings = session.exec(select(Settings)).first()
        if not settings:
            print("No settings found in DB!")
            return

        print(f"Current Settings:")
        print(f"  SSH Host: {settings.ssh_host}")
        print(f"  SSH Port: {settings.ssh_port}")
        print(f"  SSH User: {settings.ssh_username}")
        # print(f"  SSH Pass: {settings.ssh_password}") # Don't print password

        updates_needed = False
        
        # User specified: 172.16.102.24
        if settings.ssh_host != "172.16.102.24":
            print(f"Updating SSH Host: {settings.ssh_host} -> 172.16.102.24")
            settings.ssh_host = "172.16.102.24"
            updates_needed = True

        # User specified: 2222
        if settings.ssh_port != 2222:
            print(f"Updating SSH Port: {settings.ssh_port} -> 2222")
            settings.ssh_port = 2222
            updates_needed = True
            
        # User specified: s3e
        if settings.ssh_username != "s3e":
            print(f"Updating SSH User: {settings.ssh_username} -> s3e")
            settings.ssh_username = "s3e"
            updates_needed = True
            
        # User specified: Qaz12345
        if settings.ssh_password != "Qaz12345":
            print(f"Updating SSH Password.")
            settings.ssh_password = "Qaz12345"
            updates_needed = True

        if updates_needed:
            session.add(settings)
            session.commit()
            session.refresh(settings)
            print("Settings updated successfully.")
        else:
            print("Settings match requirements (Port 2222). No changes needed.")

if __name__ == "__main__":
    check_and_update_settings()
