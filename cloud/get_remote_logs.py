import paramiko

def fetch_logs():
    host = "172.16.102.22"
    port = 2222
    username = "user1"
    password = "Qaz12345!!"
    
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(host, port=port, username=username, password=password)
        # Check specific log failure
        cmd = "tail -n 50 threat-intel/onprem.log"
        stdin, stdout, stderr = client.exec_command(cmd)
        print(stdout.read().decode())
    except Exception as e:
        print(e)
    finally:
        client.close()

if __name__ == "__main__":
    fetch_logs()
