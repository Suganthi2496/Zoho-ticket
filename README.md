# Zoho Ticket API Integration (FastAPI)

This project provides APIs to interact with Zoho Desk to generate access tokens and fetch tickets using Python FastAPI.

## Setup

1. Create and activate a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate  # On Windows, use: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Create a `.env` file in the root directory with the following variables:
```
ZOHO_CLIENT_ID=your_client_id
ZOHO_CLIENT_SECRET=your_client_secret
ZOHO_REFRESH_TOKEN=your_refresh_token
ZOHO_ORGANIZATION_ID=your_organization_id
PORT=8000
```

4. Start the server:
```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

## API Documentation

FastAPI automatically generates interactive API documentation. Visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## API Endpoints

### 1. Generate Access Token
- **URL**: `/api/generate-token`
- **Method**: `POST`
- **Response**:
```json
{
    "success": true,
    "message": "Access token generated successfully",
    "expires_in": 3600
}
```

### 2. Fetch Tickets
- **URL**: `/api/tickets`
- **Method**: `GET`
- **Response**:
```json
{
    "success": true,
    "data": {
        // Zoho tickets data
    }
}
```

## Error Handling
Both endpoints include proper error handling and will return appropriate error messages if something goes wrong.

## Notes
- The access token is stored in memory and will expire based on the expiry time provided by Zoho
- Make sure to generate a new token if you receive a 401 unauthorized error
- In a production environment, implement proper token storage and management 