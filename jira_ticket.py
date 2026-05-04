import os
import requests
from datetime import datetime
from requests.auth import HTTPBasicAuth
from dotenv import load_dotenv

load_dotenv()

# --- CONFIGURATION (loaded from environment, see .env.example) ---
JIRA_URL = os.getenv('JIRA_URL', 'https://bosswallah.atlassian.net')
PROJECT_KEY = os.getenv('JIRA_PROJECT_KEY', 'TECH')
LABEL = os.getenv('JIRA_LABEL', 'Defects')
EMAIL = os.getenv('JIRA_EMAIL')
API_TOKEN = os.getenv('JIRA_API_TOKEN')

if not EMAIL or not API_TOKEN:
    raise RuntimeError("JIRA_EMAIL and JIRA_API_TOKEN must be set in the environment (.env)")

# --- JQL for issues created this week with label Defects ---
jql = (
    f'project = {PROJECT_KEY} '
    f'AND labels = {LABEL} '
    f'AND created >= startOfWeek()'
)

# --- Jira API endpoint ---
search_url = f"{JIRA_URL}/rest/api/3/search"

# --- Request headers ---
headers = {
    "Accept": "application/json"
}

# --- Make the request ---
response = requests.get(
    search_url,
    headers=headers,
    params={"jql": jql, "maxResults": 0},  # maxResults=0 returns only the count
    auth=HTTPBasicAuth(EMAIL, API_TOKEN)
)

print(f"Status code: {response.status_code}")
print(f"Response text: {response.text}")

try:
    data = response.json()
    print(f"Parsed JSON: {data}")
    print(f"Total tickets created this week with label '{LABEL}': {data.get('total')}")
except Exception as e:
    print(f"Error parsing JSON: {e}")