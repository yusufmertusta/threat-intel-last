import paramiko
import os
import sys
from scp import SCPClient

from dotenv import load_dotenv

load_dotenv()

hostname = os.getenv("SSH_HOST", "172.16.102.24")
port = int(os.getenv("SSH_PORT", "2222"))
username = os.getenv("SSH_USERNAME", "s3e")
password = os.getenv("SSH_PASSWORD")

def run_admin_fix():
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(hostname, port=port, username=username, password=password)
        
        with SCPClient(client.get_transport()) as scp:
            scp.put("ensure_cloud_admin.py", remote_path="~/threat-intel/ensure_cloud_admin.py")
            
        print("Running ensure_cloud_admin.py on remote...")
        stdin, stdout, stderr = client.exec_command("cd ~/threat-intel && ./venv/bin/python ensure_cloud_admin.py")
        print(stdout.read().decode())
        print(stderr.read().decode())
        
        client.close()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    run_admin_fix()
