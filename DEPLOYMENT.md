# MedlArt AI Sales Agent - Deployment Guide

This document provides step-by-step instructions for deploying the MedlArt AI Sales Agent to a staging or production environment using Docker.

## Prerequisites
- Docker and Docker Compose installed on the host machine.
- Valid API keys for the chosen AI provider (OpenAI).
- Access to the private GitHub repository.
- Meta Business Manager access with an Instagram Professional account linked to a Facebook Page.

## 1. Environment Configuration
1. Clone the repository and checkout the desired branch (e.g., main or eature/phase-2-instagram):
   "git clone https://github.com/BXBK8/medlart-agent-phase1.git"
   "cd medlart-agent-phase1"
2. Copy the example environment file and update it with secure, production-ready values:
   "cp .env.example .env"
   
   **Critical Security Notes:**
   - NEVER commit the .env file to version control.
   - Generate strong, random strings for WEBHOOK_VERIFY_TOKEN.
   - Update DATABASE_URL with the production database credentials.
   - Provide the actual OPENAI_API_KEY and ensure AI_PROVIDER=openai.

## 2. Meta App & Webhook Configuration (Staging/Production)
To receive messages from WhatsApp and/or Instagram, your Meta App must be configured:
1. **WhatsApp**: Subscribe to the whatsapp_business_account object and the messages field.
2. **Instagram**: Subscribe to the instagram object and the messages field. (Requires instagram_manage_messages permission and App Review for live traffic).
3. Set the Callback URL to your staging/production endpoint (e.g., https://your-domain.com/api/v1/webhook).
4. Set the Verify Token to the value of WEBHOOK_VERIFY_TOKEN in your .env file.

## 3. Database Initialization
Before starting the application, the database schema must be created. Run the Alembic migrations:
"docker-compose run --rm app uv run alembic upgrade head"

## 4. Starting the Services
Start the FastAPI application, background worker, and PostgreSQL database in detached mode:
"docker-compose up -d"

- **App**: Available at http://localhost:8000 (or the configured host port).
- **Worker**: Runs in the background, polling the database for pending jobs.
- **Database**: Runs on port 5432 (internal to Docker network, or mapped to host if configured).

## 5. Verifying the Deployment
1. Check the health endpoint:
   "curl http://localhost:8000/health"
   Expected response: {"status": "healthy", "mode": "LIVE_SUPERVISED"} (or configured mode).
2. Check container logs for errors:
   "docker-compose logs -f app"
   "docker-compose logs -f worker"
3. **Local Simulation Test**: Use the built-in simulator to verify channel-agnostic parsing without live Meta traffic:
   "uv run python scripts/simulator.py --channel instagram --sender test_ig_user --message 'Bonjour, je suis intéressé.'"
   Check the worker logs to confirm the message was processed and an AI response was generated.

## 6. Stopping the Services
To gracefully stop all services:
"docker-compose down"

## 7. Troubleshooting
- **Database Connection Errors**: Ensure the DATABASE_URL in .env matches the credentials in the db service of docker-compose.yml.
- **AI API Errors**: Verify that the OpenAI API key is correct and has sufficient quota. Check docker-compose logs -f worker for detailed error messages.
- **Webhook Verification Failures**: Ensure the WEBHOOK_VERIFY_TOKEN in .env exactly matches the token configured in the Meta Developer Console.
- **Instagram Webhooks Not Received**: Verify the app has Advanced Access to instagram_manage_messages, the Instagram account is a Professional account linked to a Facebook Page, and the app is set to "Live" in the Meta App Dashboard (or the testing user is added as a tester).
