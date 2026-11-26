import os
import logging
import httpx
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

CENTRIFUGO_API_URL = os.getenv("CENTRIFUGO_API_URL", "http://localhost:8000/api")
CENTRIFUGO_API_KEY = os.getenv("CENTRIFUGO_API_KEY", "my_centrifugo_api_key_procucev")

class CentrifugoManager:
    """
    Communicates with Centrifugo Real-time Messaging Gateway via HTTP API.
    Used by microservices to push events, audio tokens, and DB updates to frontend clients.
    """
    def __init__(self, api_url: str = CENTRIFUGO_API_URL, api_key: str = CENTRIFUGO_API_KEY):
        self.api_url = api_url
        self.api_key = api_key

    async def publish(self, channel: str, data: Dict[str, Any]) -> bool:
        """
        Publishes a message payload to a specific Centrifugo channel.
        E.g., channel: 'transcriptions:sess_123' or 'dashboard:events'
        """
        payload = {
            "method": "publish",
            "params": {
                "channel": channel,
                "data": data
            }
        }
        headers = {
            "Content-Type": "application/json",
            "X-API-Key": self.api_key
        }

        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                res = await client.post(self.api_url, json=payload, headers=headers)
                if res.status_code == 200:
                    return True
                else:
                    logger.debug(f"Centrifugo publish response: {res.status_code} - {res.text}")
                    return False
        except Exception as e:
            # Centrifugo might be offline during local standalone mode - log without crashing
            logger.debug(f"Centrifugo not reachable at {self.api_url}: {e}")
            return False

    async def broadcast(self, channels: List[str], data: Dict[str, Any]) -> bool:
        """
        Broadcasts the same payload to multiple channels simultaneously.
        """
        payload = {
            "method": "broadcast",
            "params": {
                "channels": channels,
                "data": data
            }
        }
        headers = {
            "Content-Type": "application/json",
            "X-API-Key": self.api_key
        }
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                res = await client.post(self.api_url, json=payload, headers=headers)
                return res.status_code == 200
        except Exception:
            return False

# Singleton instance
centrifugo_manager = CentrifugoManager()
