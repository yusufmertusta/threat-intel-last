import paramiko
import time

def check_remote_onprem():
    host = "172.16.102.22"
    port = 2222
    username = "user1"
    password = "Qaz12345!!"
    
    print(f"Connecting to {username}@{host}:{port}...")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    
    try:
        client.connect(host, port=port, username=username, password=password)
        print("Connected successfully.")
        
        commands = [
            "hostname -I",
            "ls -F", 
            "ps aux | grep python",  # Check if app is running
            "tail -n 20 threat-intel/onprem.log 2>/dev/null || tail -n 20 onprem.log 2>/dev/null", # Check logs
            "psql -U user1 -d threat_intel_onprem -c 'SELECT count(*) FROM threatlog;' 2>/dev/null || echo 'DB Check Failed'" # Check DB
        ]
        
        for cmd in commands:
            print(f"\n--- Running: {cmd} ---")
            stdin, stdout, stderr = client.exec_command(cmd)
            out = stdout.read().decode().strip()
            err = stderr.read().decode().strip()
            if out: print(f"[stdout]\n{out}")
            if err: print(f"[stderr]\n{err}")
            
    except Exception as e:
        print(f"Connection failed: {e}")
    finally:
        client.close()

if __name__ == "__main__":
    check_remote_onprem()
