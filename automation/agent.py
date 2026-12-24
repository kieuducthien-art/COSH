"""Read the latest completed COSH audit and request an asynchronous n8n review."""

import json
import os
import re
from collections import defaultdict, deque
from pathlib import Path
from uuid import uuid4

import aiohttp

history = defaultdict(lambda: deque(maxlen=10))


def latest(path):
    found = None
    with Path(path).open(encoding="utf8") as f:
        for line in f:
            if not line.endswith("\n"):
                break
            row = json.loads(line)
            if row.get("topic") == "audit":
                found = row
    if not found:
        raise ValueError("No closed audit window")
    base = found["result"]["base"]
    return dict(
        id=uuid4().hex,
        site=os.environ["SITE"],
        decision=found["action"],
        **{k: base[k] for k in ("completed", "cost", "sla", "violations")},
    )


async def submit(row):
    url = os.environ["N8N_URL"]
    if not re.fullmatch(r"http://127\.0\.0\.1:\d+/webhook(?:-test)?/cosh-audit", url):
        raise ValueError("Local webhook required")
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=12)) as client:
        async with client.post(
            url, headers={"X-COSH-Key": os.environ["N8N_KEY"]}, json=row, allow_redirects=False
        ) as res:
            if not 200 <= res.status < 300:
                raise RuntimeError(f"Webhook HTTP {res.status}")


async def call_agent(prompt, session_id):
    import asyncio

    mode = prompt.strip().lower()
    session = history[str(session_id)]
    if mode == "history":
        return "\n".join(session) or "Chưa có hoạt động trong kênh này."
    if mode == "ping":
        text = "COSH sẵn sàng."
    elif mode == "chunks":
        text = "Kiểm tra định dạng\n```json\n" + '{"demo":true}\n' * 165 + "```"
    elif mode in ("status", "report"):
        row = await asyncio.to_thread(latest, os.environ["JOURNAL_PATH"])
        text = json.dumps(row, ensure_ascii=False, indent=2)
        if mode == "report":
            await submit(row)
            text = "Đã chuyển sang n8n. Chờ kiểm định và duyệt trên Discord.\n" + text
    else:
        text = "Lệnh hợp lệ gồm ping, status, report, history, chunks."
    session.append(
        (mode if mode in ("ping", "status", "report", "chunks") else "help") + " · " + text[:160]
    )
    return text
