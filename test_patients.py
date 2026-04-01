import requests

token='eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiI2Iiwicm9sZSI6IkNVU1RPTUVSIiwiZXhwIjoxNzc1MDEwMDc5fQ.yGyl41Xp7jUcNXaSMhjiuDQNJxtQ0k4efb0DS04BqPA'
headers={'Authorization': f'Bearer {token}'}
response = requests.get('http://localhost:8003/api/patients', headers=headers)
print('Status:', response.status_code)
print('Response:', response.text)