# Connectivity Troubleshooting Guide

## Cannot Connect to Service
Symptoms: Application shows "Unable to connect" or times out

Step-by-step resolution:
1. Check service status at status.ourservice.com
2. Verify your internet connection is active
3. Flush DNS cache: Windows: ipconfig /flushdns, Mac: sudo dscacheutil -flushcache
4. Check firewall settings - ports 80 and 443 must be open
5. Disable VPN temporarily to test connectivity
6. Try from a different network

## SSL Certificate Errors
1. Ensure system date/time is correct
2. Clear browser cache and cookies
3. Try incognito/private mode
4. Update browser to latest version
5. Contact IT if corporate firewall is intercepting SSL

## High Latency / Slow Performance
1. Run a speed test at fast.com
2. Check current server status
3. Try connecting to a different region endpoint
4. Contact support if latency consistently exceeds 500ms

## Network Requirements
- Minimum bandwidth: 1 Mbps, Recommended: 10 Mbps
- Required ports: 80 (HTTP), 443 (HTTPS), 8080 (WebSocket)
- Whitelist domains: *.ourservice.com, cdn.ourservice.com
