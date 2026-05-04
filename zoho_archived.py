import os
import requests
import json
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

def get_date_range(start_date_str=None, end_date_str=None, days_ago=None):
    """
    Get date range for API query. Can specify either:
    - Specific start and end dates
    - Number of days ago to fetch from
    
    Returns formatted date strings in UTC format required by Zoho API
    """
    if start_date_str and end_date_str:
        # Use provided date strings
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d")
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d")
    elif days_ago is not None:
        # Calculate dates based on days ago
        today = datetime.now()
        start_date = today - timedelta(days=days_ago)
        end_date = today
    else:
        # Default to last 7 days
        today = datetime.now()
        start_date = today - timedelta(days=7)
        end_date = today
    
    # Set time to beginning/end of day in IST
    start_date = start_date.replace(hour=0, minute=0, second=0, microsecond=0)
    end_date = end_date.replace(hour=23, minute=59, second=59, microsecond=999999)
    
    # Convert from IST to UTC by subtracting 5 hours and 30 minutes
    start_date_utc = start_date - timedelta(hours=5, minutes=30)
    end_date_utc = end_date - timedelta(hours=5, minutes=30)
    
    # Format dates as ISO 8601 strings for API
    start_date_str = start_date_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    end_date_str = end_date_utc.strftime("%Y-%m-%dT%H:%M:%SZ")
    
    print(f"Date range (IST):")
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
    # Include archived tickets scope
    scope = "Desk.tickets.ALL,Desk.tickets.READ,Desk.Contacts.ALL,Desk.search.READ"
    
    url = f"{Accounts_URL}/oauth/v2/token?refresh_token={refresh_token}&client_id={client_id}&client_secret={client_secret}&grant_type=refresh_token&scope={scope}"
    
    try:
        response = requests.post(url)
        response.raise_for_status()
        token_data = response.json()
        print("Auth Token Generated Successfully:")
        print(json.dumps(token_data, indent=2))
        return token_data["access_token"]
    except requests.exceptions.RequestException as e:
        print(f"Error generating auth token: {e}")
        return None

def fetch_tickets_by_date_range(access_token, start_date_str=None, end_date_str=None, days_ago=None, include_archived=True):
    """
    Fetch tickets created within a date range
    
    Parameters:
    - access_token: Zoho API token
    - start_date_str: Start date in format "YYYY-MM-DD" (optional)
    - end_date_str: End date in format "YYYY-MM-DD" (optional)
    - days_ago: Alternative to start/end dates - fetch tickets from X days ago to now
    - include_archived: Whether to include archived tickets
    """
    # Using the Zoho Desk API endpoint for the India domain
    url = "https://desk.zoho.in/api/v1/tickets"
    
    # Get date range
    start_date_str = "2025-05-08"
    end_date_str = "2025-05-08"
    start_date, end_date = get_date_range(start_date_str, end_date_str, days_ago)
    
    # Properly format the include parameter
    include_params = ["contacts", "assignee", "departments", "team", "isRead"]
    include_string = ",".join(include_params)
    
    # Set up query parameters
    params = {
        "include": include_string,
        "limit": 100,  # Maximum allowed by the API
        "sortBy": "createdTime"
    }
    
    # Set status parameter based on whether to include archived tickets
    if not include_archived:
        params["status"] = "Open,Pending,Resolved,Closed"
    else:
        params["status"] = "Open,Pending,Resolved,Closed,Archived"
    
    headers = {
        "Authorization": f"Zoho-oauthtoken {access_token}",
        "Content-Type": "application/json"
    }
    
    try:
        print(f"Making request to: {url}")
        print(f"With params: {params}")
        print(f"Including archived tickets: {include_archived}")
        print(f"Will filter tickets created between {start_date} and {end_date}")
        
        # Initialize variables for pagination
        all_tickets = []
        from_index = 1
        has_more = True
        
        # Fetch all pages of tickets
        while has_more:
            current_params = params.copy()
            current_params["from"] = from_index
            
            print(f"Fetching tickets from index {from_index}...")
            
            response = requests.get(url, params=current_params, headers=headers)
            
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
            
            # Add filtered tickets to our collection
            all_tickets.extend(filtered_tickets)
            
            # Check if there are more pages
            page_context = tickets_data.get('page_context', {})
            has_more = page_context.get('has_more_page', False)
            
            if has_more:
                # Use the next_index from the response if available
                from_index = page_context.get('next_index', from_index + 100)
            
            # Safety check to prevent infinite loops
            if from_index > 10000:  # Arbitrary limit to prevent excessive API calls
                print("Reached maximum index limit. Stopping pagination.")
                break
            
            # If we got fewer tickets than the limit, we're done
            if len(tickets) < params["limit"]:
                has_more = False
        
        print("\nTickets Retrieved Successfully:")
        print(f"Total tickets in date range: {len(all_tickets)}")
        return all_tickets
    
    except requests.exceptions.RequestException as e:
        print(f"Error fetching tickets: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Response content: {e.response.text}")
        return None

def fetch_archived_tickets(access_token, start_date_str=None, end_date_str=None, days_ago=None):
    """
    Special function to fetch specifically archived tickets using search endpoint
    """
    # Using the Zoho Desk search API endpoint
    url = "https://desk.zoho.in/api/v1/tickets"
    
    # Get date range
    start_date, end_date = get_date_range(start_date_str, end_date_str, days_ago)
    
    # Set up query parameters for archived tickets search
    params = {
        "limit": 100,
        "include": "contacts,assignee,departments,team",
        "status": "Archived",
        "sortBy": "createdTime"
    }
    
    headers = {
        "Authorization": f"Zoho-oauthtoken {access_token}",
        "Content-Type": "application/json"
    }
    
    try:
        print(f"Fetching archived tickets from: {url}")
        print(f"Will filter tickets created between {start_date} and {end_date}")
        
        # Initialize variables for pagination
        all_archived_tickets = []
        from_index = 1
        has_more = True
        
        # Fetch all pages of archived tickets
        while has_more:
            current_params = params.copy()
            current_params["from"] = from_index
            
            print(f"Fetching archived tickets from index {from_index}...")
            
            response = requests.get(url, params=current_params, headers=headers)
            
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
            
            # Add filtered tickets to our collection
            all_archived_tickets.extend(filtered_tickets)
            
            # Check if there are more pages
            page_context = tickets_data.get('page_context', {})
            has_more = page_context.get('has_more_page', False)
            
            if has_more:
                from_index = page_context.get('next_index', from_index + 100)
            
            # Safety checks
            if from_index > 10000 or len(tickets) < params["limit"]:
                break
        
        print(f"\nArchived Tickets Retrieved: {len(all_archived_tickets)}")
        return all_archived_tickets
    
    except requests.exceptions.RequestException as e:
        print(f"Error fetching archived tickets: {e}")
        if hasattr(e, 'response') and e.response is not None:
            print(f"Response content: {e.response.text}")
        return []

def save_tickets_to_file(tickets, filename="zoho_tickets.json"):
    """Save tickets to a JSON file"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump({"data": tickets}, f, indent=2)
    print(f"Tickets saved to {filename}")

def print_tickets_summary(tickets):
    """Print a summary of the tickets"""
    if not tickets:
        print("No tickets found.")
        return
    
    print(f"\nTickets Summary:")
    print(f"Total tickets: {len(tickets)}")
    
    # Group tickets by status
    status_counts = {}
    for ticket in tickets:
        status = ticket.get('status', 'Unknown')
        status_counts[status] = status_counts.get(status, 0) + 1
    
    print("\nTickets by Status:")
    for status, count in status_counts.items():
        print(f"{status}: {count}")
    
    # Print ticket details
    print("\nTicket Details:")
    for i, ticket in enumerate(tickets, 1):
        print(f"\nTicket #{i} - {ticket.get('ticketNumber', 'N/A')}:")
        print(f"Subject: {ticket.get('subject', 'N/A')}")
        print(f"Status: {ticket.get('status', 'N/A')}")
        print(f"Created Time: {ticket.get('createdTime', 'N/A')}")
        print(f"Department: {ticket.get('departmentName', 'N/A')}")
        print(f"Assignee: {ticket.get('assignee', {}).get('name', 'N/A')}")

def main():
    # Parse command line arguments
    import argparse
    
    parser = argparse.ArgumentParser(description='Fetch Zoho Desk tickets')
    parser.add_argument('--start', help='Start date (YYYY-MM-DD)')
    parser.add_argument('--end', help='End date (YYYY-MM-DD)')
    parser.add_argument('--days', type=int, help='Fetch tickets from X days ago until now')
    parser.add_argument('--include-archived', action='store_true', help='Include archived tickets')
    parser.add_argument('--output', default='zoho_tickets.json', help='Output file name')
    
    args = parser.parse_args()
    
    # Step 1: Generate the auth token
    access_token = generate_auth_token()
    
    if not access_token:
        print("Failed to generate access token. Cannot proceed.")
        return
    
    # Step 2: Use the token to fetch tickets
    tickets = fetch_tickets_by_date_range(
        access_token, 
        start_date_str=args.start, 
        end_date_str=args.end, 
        days_ago=args.days,
        include_archived=args.include_archived
    )
    
    # Step 3: If specifically requested, also fetch archived tickets
    if args.include_archived:
        archived_tickets = fetch_archived_tickets(
            access_token, 
            start_date_str=args.start, 
            end_date_str=args.end, 
            days_ago=args.days
        )
        
        # Merge archived tickets with regular tickets
        if archived_tickets:
            # Create a set of ticket IDs we already have to avoid duplicates
            ticket_ids = {ticket.get('id') for ticket in tickets}
            
            # Add only new archived tickets
            for ticket in archived_tickets:
                if ticket.get('id') not in ticket_ids:
                    tickets.append(ticket)
                    ticket_ids.add(ticket.get('id'))
    
    if tickets:
        # Print summary
        print_tickets_summary(tickets)
        
        # Save to file
        save_tickets_to_file(tickets, args.output)
    else:
        print("No tickets retrieved or an error occurred.")

if __name__ == "__main__":
    # Generate auth token
    access_token = generate_auth_token()
    
    if not access_token:
        print("Failed to generate access token. Cannot proceed.")
        exit(1)
    
    # Fetch last week's tickets
    print("\n--- Fetching tickets from last week ---")
    last_week_tickets = fetch_tickets_by_date_range(
        access_token, 
        days_ago=7,  # Last 7 days
        include_archived=True  # Include archived tickets
    )
    
    if last_week_tickets:
        # Print summary
        print_tickets_summary(last_week_tickets)
        
        # Save to file
        save_tickets_to_file(last_week_tickets, "last_week_tickets.json")
        
        print(f"\nSuccessfully retrieved {len(last_week_tickets)} tickets from the last week")
        print("Results saved to last_week_tickets.json")
    else:
        print("No tickets retrieved from last week or an error occurred.")