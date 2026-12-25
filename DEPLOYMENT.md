# MedlArt AI Sales Agent - Deployment Guide

This document provides step-by-step instructions for deploying the MedlArt AI Sales Agent to a staging or production environment using Docker.

## Prerequisites
- Docker and Docker Compose installed on the host machine.
- Valid API keys for the chosen AI provider (OpenAI or Anthropic).
- Access to the private GitHub repository.

## 1. Environment Configuration
1. Clone the repository:
   "git clone https://github.com/BXBK8/medlart-agent-phase1.git"
2. Navigate to the project directory:
   "cd medlart-agent-phase1"
3. Copy the example environment file and update it with secure, production-ready values:
   "cp .env.example .env"
   
   **Critical Security Notes:**
   - NEVER commit the .env file to version control.
   - Generate strong, random strings for WEBHOOK_VERIFY_TOKEN and WHATSAPP_VERIFY_TOKEN.
   - Update DATABASE_URL with the production database credentials.
   - Provide the actual OPENAI_API_KEY or ANTHROPIC_API_KEY and set AI_PROVIDER accordingly.

## 2. Database Initialization
Before starting the application, the database schema must be created. Run the Alembic migrations:
"docker-compose run --rm app uv run alembic upgrade head"

## 3. Starting the Services
Start the FastAPI application, background worker, and PostgreSQL database in detached mode:
"docker-compose up -d"

- **App**: Available at http://localhost:8000 (or the configured host port).
- **Worker**: Runs in the background, polling the database for pending jobs.
- **Database**: Runs on port 5432 (internal to Docker network, or mapped to host if configured).

## 4. Verifying the Deployment
1. Check the health endpoint:
   "curl http://localhost:8000/health"
   Expected response: {"status": "healthy", "mode": "LIVE_SUPERVISED"} (or configured mode).
2. Check container logs for errors:
   "docker-compose logs -f app"
   "docker-compose logs -f worker"

## 5. Stopping the Services
To gracefully stop all services:
"docker-compose down"

## 6. Troubleshooting
- **Database Connection Errors**: Ensure the DATABASE_URL in .env matches the credentials in the db service of docker-compose.yml.
- **AI API Errors**: Verify that the API key is correct and has sufficient quota. Check docker-compose logs -f worker for detailed error messages.
- **Webhook Verification Failures**: Ensure the WEBHOOK_VERIFY_TOKEN in .env exactly matches the token configured in the Meta Developer Console.
