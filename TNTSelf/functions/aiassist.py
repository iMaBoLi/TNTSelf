"""One-off questions to any available AI chat service, outside the shared history."""
import re

from TNTSelf import client
from TNTSelf.functions import aihub

MAX_TRIES = 4


def candidates(db):
    """Services with a saved key first (better limits), then the keyless ones."""
    chats = [s for s in aihub.SERVICES.values() if isinstance(s, aihub.ChatService)]
    ready = [s for s in chats if not s.key_url or db.get_key(s.key_db)]
    preferred = db.get_key("AI_ASSIST")
    return sorted(ready, key=lambda s: (s.cmd != preferred, not s.key_url))[:MAX_TRIES]


async def ask(db, system, prompt):
    """Return ``(answer, service name)`` from the first service that replies."""
    messages = [{"role": "user", "content": f"{system}\n\n{prompt}"}]
    last = "No AI Service Is Loaded"
    for service in candidates(db):
        try:
            answer = await service.complete(service.token(db), await service.model(db), messages)
            answer = re.sub(r"<think>[\s\S]*?</think>", "", str(answer or "")).strip()
            if answer:
                return answer, service.name
            last = f"{service.name}: Empty Response"
        except Exception as exc:
            client.LOGS.warning("AI assist via %s failed: %s", service.name, exc)
            last = f"{service.name}: {str(exc)[:200]}"
    raise aihub.AIError(f"No AI Service Answered ( {last} )")
