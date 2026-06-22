# Error Codes Reference Guide

## HTTP Status Codes

### 400 Bad Request
Cause: Malformed request syntax or invalid parameters
Fix: Check request body format, validate all required fields are present

### 401 Unauthorized
Cause: Missing, expired, or invalid authentication token
Fix: Re-authenticate and obtain a fresh JWT token using /api/auth/token

### 403 Forbidden
Cause: Valid token but insufficient permissions
Fix: Check API scopes, contact admin to grant required permissions

### 404 Not Found
Cause: Resource does not exist or has been deleted
Fix: Verify the resource ID and endpoint URL are correct

### 409 Conflict
Cause: Resource already exists or state conflict
Fix: Check for duplicate entries, resolve state before retrying

### 422 Unprocessable Entity
Cause: Request format correct but semantic errors present
Fix: Review validation error details in response body

### 429 Too Many Requests
Cause: Rate limit exceeded
Fix: Implement exponential backoff, check X-RateLimit headers, consider upgrading plan

### 500 Internal Server Error
Cause: Unexpected server-side error
Fix: Retry after a few minutes, check status.ourservice.com, contact support if persistent

### 503 Service Unavailable
Cause: Service temporarily unavailable due to maintenance or overload
Fix: Check status.ourservice.com for incident updates, retry with backoff

## Application Error Codes

### AUTH_001: Token expired
Refresh using /api/auth/refresh with your refresh token

### AUTH_002: Invalid credentials
Check client_id and client_secret values

### DATA_001: Storage quota exceeded
Delete unused files or upgrade plan

### DATA_002: Export size limit exceeded
Split export into smaller date ranges

### SYNC_001: Webhook delivery failed
Check endpoint availability, verify SSL certificate, review webhook logs
