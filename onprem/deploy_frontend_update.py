import paramiko
from scp import SCPClient
import sys
import os

hostname = "172.16.102.24"
port = 2222
username = "s3e"
password = "Qaz12345"

def create_ssh_client():
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    client.connect(hostname, port=port, username=username, password=password)
    return client

def main():
    try:
        print("Connecting to Cloud Server...")
        ssh = create_ssh_client()
        
        print("Uploading frontend/dist...")
        with SCPClient(ssh.get_transport()) as scp:
            if os.path.exists("frontend/dist"):
                # Upload to a temporary location first or directly overwrite if scp supports it
                # scp.put recursive overwrites existing files
                scp.put("frontend/dist", recursive=True, remote_path="~/threat-intel/frontend")
            else:
                print("Error: frontend/dist not found locally. Did you run 'npm run build'?")
                sys.exit(1)
        
        print("Frontend files uploaded.")
        
        # Restart the service to ensure no caching issues (though static files usually don't need restart, 
        # but if the backend serves them, it might be good practice or if there are other changes)
        # Actually, for static files served by FastAPI, no restart is strictly needed unless the app caches them in memory (unlikely for StaticFiles)
        # But let's restart just in case.
        print("Restarting threat-intel-cloud service...")
        stdin, stdout, stderr = ssh.exec_command("echo 'Qaz12345' | sudo -S systemctl restart threat-intel-cloud")
        print(stdout.read().decode())
        print(stderr.read().decode())
        
        ssh.close()
        print("Deployment complete!")
    except Exception as e:
        print(f"Deployment failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
