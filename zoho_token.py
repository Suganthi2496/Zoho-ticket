import os
import requests
import json
from dotenv import load_dotenv

load_dotenv()

#Refreshing Access Token


Accounts_URL="https://accounts.zoho.in"
refresh_token = os.getenv("ZOHO_REFRESH_TOKEN")
client_id = os.getenv("ZOHO_CLIENT_ID")
client_secret = os.getenv("ZOHO_CLIENT_SECRET")
if not all([refresh_token, client_id, client_secret]):
    raise RuntimeError("ZOHO_REFRESH_TOKEN, ZOHO_CLIENT_ID, and ZOHO_CLIENT_SECRET must be set in .env")



scope="Desk.tickets.ALL,Desk.Contacts.ALL,Desk.search.READ"

url= f"{Accounts_URL}/oauth/v2/token?refresh_token={refresh_token}&client_id={client_id}&client_secret={client_secret}&grant_type=refresh_token&scope={scope}"


response = requests.post(url)

print(response.json())