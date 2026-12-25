import asyncio
import httpx

async def simulate_message(phone_number: str, message_text: str):
    url = "http://127.0.0.1:8000/api/v1/webhook"
    # Simplified mock payload for testing the ingress
    payload = {
        "object": "whatsapp_business_account",
        "entry": [{
            "id": "mock_waba_id",
            "changes": [{
                "value": {
                    "messaging_product": "whatsapp",
                    "metadata": {"display_phone_number": phone_number, "phone_number_id": "mock_phone_id"},
                    "contacts": [{"profile": {"name": "Test Patient"}, "wa_id": phone_number}],
                    "messages": [{"from": phone_number, "id": "mock_msg_id", "timestamp": "1690000000", "text": {"body": message_text}, "type": "text"}]
                },
                "field": "messages"
            }]
        }]
    }
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload)
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")

if __name__ == "__main__":
    asyncio.run(simulate_message("1234567890", "Bonjour, je suis intéressé par une rhinoplastie."))
