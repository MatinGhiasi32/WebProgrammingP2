import requests

url = 'http://127.0.0.1:8000/api/login/'

tests = [
    {'login_id': 'ali_customer', 'password': 'ComplexPassword123!'},
    {'login_id': 'ali@test.com', 'password': 'ComplexPassword123!'},
    {'login_id': '09121111111', 'password': 'ComplexPassword123!'}
]

for data in tests:
    response = requests.post(url, data=data)
    if response.status_code == 200:
        # CHANGED: looking for 'access' instead of 'token'
        token = response.json().get('access') 
        print(f"✅ Success for {data['login_id']}: Access Token = {token[:20]}...") 
    else:
        print(f"❌ Failed for {data['login_id']}: {response.text}")
