import requests
import time

BASE_URL = "http://localhost:9001/api"

def login():
    session = requests.Session()
    data = {"username": "admin_test", "password": "password123"}
    response = session.post(f"{BASE_URL}/auth/token", data=data)
    if response.status_code == 200:
        return response.json()["access_token"]
    return None

def test_file_upload(token):
    headers = {"Authorization": f"Bearer {token}"}
    
    # Simple CSV
    csv_file = ("test.csv", "value\n1.2.3.4", "text/csv")
    
    print("\n--- Testing Upload ---")
    # mimicking frontend: list_type as part of body, file as file
    response = requests.post(f"{BASE_URL}/lists/import/file", 
                             files={"file": csv_file}, 
                             data={"list_type": "blacklist"}, 
                             headers=headers)
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text}")

if __name__ == "__main__":
    time.sleep(1)
    token = login()
    if token:
        test_file_upload(token)
    else:
        print("Login failed")
