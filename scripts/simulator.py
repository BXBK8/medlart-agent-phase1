import argparse
import asyncio

import httpx


async def simulate_message(channel: str, sender_id: str, message_text: str):
    url = "http://127.0.0.1:8000/api/v1/webhook"

    if channel == "instagram":
        payload = {
            "object": "instagram",
            "entry": [
                {
                    "id": "mock_ig_account_id",
                    "time": 1690000000,
                    "messaging": [
                        {
                            "sender": {"id": sender_id},
                            "recipient": {"id": "mock_recipient_ig_id"},
                            "timestamp": 1690000000,
                            "message": {"mid": f"mock_ig_msg_{sender_id}", "text": message_text},
                        }
                    ],
                }
            ],
        }
    else:
        payload = {
            "object": "whatsapp_business_account",
            "entry": [
                {
                    "id": "mock_waba_id",
                    "changes": [
                        {
                            "value": {
                                "messaging_product": "whatsapp",
                                "metadata": {"display_phone_number": sender_id, "phone_number_id": "mock_phone_id"},
                                "contacts": [{"profile": {"name": "Test Patient"}, "wa_id": sender_id}],
                                "messages": [
                                    {
                                        "from": sender_id,
                                        "id": f"mock_wa_msg_{sender_id}",
                                        "timestamp": "1690000000",
                                        "text": {"body": message_text},
                                        "type": "text",
                                    }
                                ],
                            },
                            "field": "messages",
                        }
                    ],
                }
            ],
        }

    print(f"Simulating {channel.capitalize()} message to {url}...")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload)
            print(f"Status: {response.status_code}")
            print(f"Response: {response.text}")
    except httpx.ConnectError:
        print("Error: Could not connect to http://127.0.0.1:8000. Is the server running?")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Simulate inbound messages for MedlArt AI Agent")
    parser.add_argument("--channel", choices=["whatsapp", "instagram"], default="whatsapp", help="Channel to simulate (default: whatsapp)")
    parser.add_argument("--sender", default="1234567890", help="Sender phone number or Instagram ID")
    parser.add_argument("--message", default="Bonjour, je suis intéressé par une consultation.", help="Message text to send")

    args = parser.parse_args()
    asyncio.run(simulate_message(args.channel, args.sender, args.message))
