# API Authentication Guide

## Authentication Methods

### Bearer Token (JWT)
All API requests must include a valid JWT token in the Authorization header:
Authorization: Bearer your_jwt_token

### Obtaining a Token
POST /api/auth/token with client_id, client_secret, and grant_type: client_credentials

### Token Expiry
- Access tokens expire after 1 hour
- Refresh tokens expire after 30 days
- Use /api/auth/refresh endpoint to refresh tokens

## Common API Errors

### 401 Unauthorized
- Token is missing, expired, or malformed
- Solution: Re-authenticate and obtain a new token

### 403 Forbidden
- Token is valid but lacks required permissions
- Solution: Check API scopes assigned to your application

### 429 Too Many Requests
- Rate limit exceeded (default: 1000 requests/hour)
- Solution: Implement exponential backoff and retry logic

## Rate Limiting
- Standard plan: 1,000 requests/hour
- Pro plan: 10,000 requests/hour
- Enterprise plan: Unlimited with fair use policy

## API Versioning
Current stable version: v2. Legacy v1 deprecated January 2024, EOL December 2024.
Always use versioned endpoints: /api/v2/resource
