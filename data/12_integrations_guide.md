# Integrations Guide

## Slack Integration
Setup: Settings > Integrations > Slack > Connect
Features: Real-time alerts, daily digests, slash commands (/support ticket)
Permissions required: channels:read, chat:write, commands

## Jira Integration
Setup: Settings > Integrations > Jira > Enter domain and API token
Features: Auto-create Jira tickets, sync status updates, bidirectional comments
Supported: Jira Cloud and Jira Server 8.0+

## GitHub Integration
Setup: Settings > Integrations > GitHub > Authorize
Features: Link commits to support tickets, auto-close tickets on PR merge

## Zapier Integration
Use our Zapier app to connect with 5000+ other applications.
Available triggers: New ticket, Ticket resolved, SLA breach
Available actions: Create ticket, Update ticket, Add comment

## Webhook Setup
POST webhooks to custom URLs for any event.
Configuration: Settings > Developer > Webhooks > Add Webhook
Supported events: ticket.created, ticket.updated, ticket.resolved, user.login

## API & SDK
Full REST API: docs.ourservice.com/api
GraphQL endpoint: api.ourservice.com/graphql
SDKs available: Python, JavaScript, Ruby, PHP, Java, Go
