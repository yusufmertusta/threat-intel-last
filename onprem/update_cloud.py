import paramiko
import sys

hostname = "172.16.102.24"
port = 2222
username = "s3e"
password = "Qaz12345"

def update_remote_file(ssh, remote_path, new_content):
    print(f"Updating {remote_path}...")
    try:
        sftp = ssh.open_sftp()
        with sftp.open(remote_path, 'w') as f:
            f.write(new_content)
        print(f"Successfully updated {remote_path}")
    except Exception as e:
        print(f"Failed to update {remote_path}: {e}")

def main():
    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(hostname, port=port, username=username, password=password)
        
        remote_path = "/home/s3e/threat-intel/backend/cloud/api.py"
        
        # Read current content first to be safe
        sftp = client.open_sftp()
        with sftp.open(remote_path, 'r') as f:
            content = f.read().decode()
            
        # Replace the endpoint definition
        # We want to change @router.put("/false-positive/{report_id}") to @router.put("/false-positive/{report_id}/status")
        
        old_str = '@router.put("/false-positive/{report_id}")'
        new_str = '@router.put("/false-positive/{report_id}/status")'
        
        if old_str in content:
            new_content = content.replace(old_str, new_str)
            update_remote_file(client, remote_path, new_content)
            
            # Restart the service to apply changes
            print("Restarting threat-intel-cloud service...")
            stdin, stdout, stderr = client.exec_command("echo 'Qaz12345' | sudo -S systemctl restart threat-intel-cloud")
            print(stdout.read().decode())
            print(stderr.read().decode())
            
        else:
            print("Could not find the target string to replace. File might be already updated or different.")
            if new_str in content:
                 print("It seems the file is already updated.")

        client.close()
    except Exception as e:
        print(f"Operation failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
