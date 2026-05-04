import os
import requests
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

def get_today_dates():
    today = datetime.now()
    # Format dates as ISO 8601 strings with timezone
    start_date = today.strftime("%Y-%m-%dT00:00:00+05:30")  # Start of today in IST
    end_date = today.strftime("%Y-%m-%dT23:59:59+05:30")    # End of today in IST
    
    print(f"Calculated date range for today: {start_date} to {end_date}")
    return start_date, end_date

def get_yesterday_dates():
    # Get current time
    # today = datetime.now()
    # yesterday = today - timedelta(days=1)
    yesterday_str = "2025-05-01"
    yesterday = datetime.strptime(yesterday_str, "%Y-%m-%d")
    
    # Set start and end times for yesterday
    start_date = yesterday.replace(hour=0, minute=0, second=0, microsecond=0)
    end_date = yesterday.replace(hour=23, minute=59, second=59, microsecond=999999)
    
    # Convert to UTC by subtracting 5 hours and 30 minutes for IST to UTC conversion
    start_date_utc = start_date - timedelta(hours=5, minutes=30)
    end_date_utc = end_date - timedelta(hours=5, minutes=30)
    
    # Format dates as ISO 8601 strings
    start_date_str = start_date_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    end_date_str = end_date_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    
    print(f"Calculated date range for yesterday (IST):")
    print(f"Start: {start_date.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"End: {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"UTC range for API:")
    print(f"Start: {start_date_str}")
    print(f"End: {end_date_str}")
    
    return start_date_str, end_date_str

# Generate Zoho Auth Token
def generate_auth_token():
    # Using refresh token to get a new access token
    Accounts_URL = "https://accounts.zoho.in"
    refresh_token = os.getenv("ZOHO_REFRESH_TOKEN")
    client_id = os.getenv("ZOHO_CLIENT_ID")
    client_secret = os.getenv("ZOHO_CLIENT_SECRET")
    if not all([refresh_token, client_id, client_secret]):
        raise RuntimeError("ZOHO_REFRESH_TOKEN, ZOHO_CLIENT_ID, and ZOHO_CLIENT_SECRET must be set in .env")
    scope = "Desk.tickets.ALL,Desk.Contacts.ALL,Desk.search.READ"
    
    url = f"{Accounts_URL}/oauth/v2/token?refresh_token={refresh_token}&client_id={client_id}&client_secret={client_secret}&grant_type=refresh_token&scope={scope}"
    
    try:
        response = requests.post(url)
        response.raise_for_status()  # Raise exception for non-200 responses
        token_data = response.json()
        print("Auth Token Generated Successfully:")
        print(json.dumps(token_data, indent=2))
        return token_data["access_token"]
    except requests.exceptions.RequestException as e:
        print(f"Error generating auth token: {e}")
        return None

# Fetch tickets using the generated token
def fetch_tickets(access_token, org_id=None):
    # Using the Zoho Desk API endpoint for the India domain
    url = "https://desk.zoho.in/api/v1/tickets"
    
    # Get yesterday's date range
    start_date, end_date = get_yesterday_dates()
    
    # Properly format the include parameter
    include_params = ["contacts", "assignee", "departments", "team", "isRead"]
    include_string = ",".join(include_params)
    
    from_index = 1
    has_more = True
    params = {
        "from": from_index,
        # "to": 100,
        # "include": include_string,
        "limit": 100,  # Maximum allowed by the API
        # "status": "Open,Pending,Resolved,Closed,Archived"  # Include all statuses
    }
    
    headers = {
        "Authorization": f"Zoho-oauthtoken {access_token}",
        "Content-Type": "application/json"
    }
    
    # Only add orgId to headers if it's provided
    if org_id:
        headers["orgId"] = org_id
    
    try:
        print(f"Making request to: {url}")
        print(f"With params: {params}")
        print(f"With headers: {headers}")
        print(f"Fetching tickets created between {start_date} and {end_date}")
        
        # Initialize variables for pagination
        all_tickets = []
        
        
        # Fetch all pages of tickets
        while has_more:
            params["from"] = from_index
            print(f"Fetching tickets from index {from_index}...")
            
            response = requests.get(url, params=params, headers=headers)
            
            # Print response details for debugging
            print(f"Response status code: {response.status_code}")
            
            if response.status_code != 200:
                print(f"Error response: {response.text}")
                response.raise_for_status()
                
            tickets_data = response.json()
            tickets = tickets_data.get('data', [])
            
            # Filter tickets by created time
            filtered_tickets = [
                ticket for ticket in tickets 
                if start_date <= ticket.get('createdTime', '') <= end_date
            ]
            
            all_tickets.extend(filtered_tickets)
            
            # Check if there are more pages
            # has_more = tickets_data.get('page_context', {}).get('has_more', False)
            from_index += 100  # Increment by limit
            
            # Safety check to prevent infinite loops
            if from_index > 10000:  # Arbitrary limit to prevent excessive API calls
                print("Reached maximum index limit. Stopping pagination.")
                break
        
        print("\nTickets Retrieved Successfully:")
        print(f"Total tickets created yesterday: {len(all_tickets)}")
        return {"data": all_tickets}
    except requests.exceptions.RequestException as e:
        print(f"Error fetching tickets: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Response content: {e.response.text}")
        return None

# Main function to orchestrate the process
def main():
    # Step 1: Generate the auth token
    access_token = generate_auth_token()
    
    if not access_token:
        print("Failed to generate access token. Cannot proceed.")
        return
    
    # Step 2: Use the token to fetch tickets
    tickets = fetch_tickets(access_token)
    
    if tickets:
        # Process the tickets data if needed
        print("\nYesterday's Tickets Summary:")
        print(f"Total tickets created: {len(tickets.get('data', []))}")
        
        # Group tickets by status
        status_counts = {}
        for ticket in tickets.get("data", []):
            status = ticket.get('status', 'Unknown')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        print("\nTickets by Status:")
        for status, count in status_counts.items():
            print(f"{status}: {count}")
        
        # Print all tickets created yesterday
        print("\nAll Tickets Created Yesterday:")
        for i, ticket in enumerate(tickets.get("data", []), 1):
            print(f"\nTicket #{i} - {ticket['ticketNumber']}:")
            print(f"Subject: {ticket['subject']}")
            print(f"Status: {ticket['status']}")
            print(f"Created Time: {ticket.get('createdTime', 'N/A')}")

if __name__ == "__main__":
    main()