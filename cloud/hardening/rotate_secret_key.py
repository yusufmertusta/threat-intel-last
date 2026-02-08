import secrets
import os

def update_env_secret():
    env_path = ".env"
    new_secret = secrets.token_urlsafe(48)
    
    # Read existing .env
    lines = []
    if os.path.exists(env_path):
        with open(env_path, "r") as f:
            lines = f.readlines()
    
    secret_found = False
    new_lines = []
    
    for line in lines:
        if line.startswith("SECRET_KEY="):
            new_lines.append(f"SECRET_KEY={new_secret}\n")
            secret_found = True
        else:
            new_lines.append(line)
            
    if not secret_found:
        new_lines.append(f"SECRET_KEY={new_secret}\n")
        
    with open(env_path, "w") as f:
        f.writelines(new_lines)
        
    print(f"Updated .env with new SECRET_KEY: {new_secret[:5]}... (truncated)")

if __name__ == "__main__":
    update_env_secret()
