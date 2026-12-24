"""Offline Discord integration tests. No external requests or credentials."""

import asyncio
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import TestClient, TestServer
from aiohttp import web

from .agent import call_agent, history
from .control import allowed, chunks, Receipts
from .bot import Bot, Review, report_body


def payload():
    source = dict(id="trial", decision="keep", completed=3, cost=15, sla=0)
    draft = dict(
        id="trial",
        decision="keep",
        summary="Chi phí mô phỏng không giảm trong ca.",
        evidence=[dict(key=k, value=source[k]) for k in ("completed", "cost", "sla")],
    )
    return dict(
        execution="1", rows=[dict(dry=False, status="PASS", source=source, draft=draft, score=92)]
    )


class Offline(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = Receipts(Path(self.tmp.name) / "db")
        self.cfg = NS(
            guild=1,
            users={2},
            channels={3},
            review=3,
            log=3,
            ttl=60,
            secret="x" * 40,
            mentions=False,
            webhook="",
        )
        self.actor = NS(id=2, bot=False)
        self.message = NS(id=9, edit=AsyncMock())
        self.i = NS(
            user=self.actor,
            channel_id=3,
            channel=NS(id=3),
            guild=NS(id=1),
            message=self.message,
            response=NS(defer=AsyncMock()),
            followup=NS(send=AsyncMock()),
        )

    def test_wrong_context(self):
        for user, guild, ch in [
            (NS(id=2, bot=True), 1, 3),
            (NS(id=4, bot=False), 1, 3),
            (self.actor, 1, 9),
            (self.actor, 2, 3),
        ]:
            self.assertFalse(allowed(user, NS(id=guild), NS(id=ch), self.cfg))

    def test_chunk(self):
        parts = list(chunks("intro\n```json\n" + "z" * 7900 + "\n```\nend"))
        self.assertTrue(all(len(p) <= 2000 and p.count("```") % 2 == 0 for p in parts))
        self.assertEqual(sum(p.count("z") for p in parts), 7900)

    async def test_sessions_and_webhook(self):
        history.clear()
        await call_agent("ping", "a")
        self.assertNotIn("ping", await call_agent("history", "b"))
        journal = Path(self.tmp.name) / "events"
        journal.write_text(
            json.dumps(
                dict(
                    topic="audit",
                    action="keep",
                    result=dict(base=dict(cost=8, sla=1, completed=5, violations=0)),
                )
            )
            + "\n"
        )
        with (
            patch.dict(os.environ, {"JOURNAL_PATH": str(journal), "SITE": "dry"}),
            patch("automation.agent.submit", new_callable=AsyncMock) as post,
        ):
            await call_agent("report", "a")
            self.assertEqual(post.await_args.args[0]["completed"], 5)

    def view(self):
        bot = NS(db=self.db, cfg=self.cfg, publish=AsyncMock(), debug=AsyncMock())
        k, body, d = report_body(payload())
        self.db.reserve(k, d, 60)
        self.db.bind(k, 9)
        v = Review(bot, k, body, d)
        v.message = self.message
        return v

    async def test_approve_once(self):
        v = self.view()
        await asyncio.gather(v.decide(self.i, "approved"), v.decide(self.i, "approved"))
        v.bot.publish.assert_awaited_once()
        self.assertTrue(all(b.disabled for b in v.children))
        self.assertEqual(self.db.lookup("1")[1], "published")

    async def test_reject(self):
        v = self.view()
        await v.decide(self.i, "rejected")
        await v.decide(self.i, "approved")
        v.bot.publish.assert_not_awaited()

    async def test_wrong_message_and_timeout(self):
        v = self.view()
        self.i.message = NS(id=10)
        await v.decide(self.i, "approved")
        self.assertEqual(self.db.lookup("1")[1], "pending")
        self.i.message = self.message
        await v.on_timeout()
        await v.decide(self.i, "approved")
        v.bot.publish.assert_not_awaited()
        self.assertEqual(self.db.lookup("1")[1], "expired")

    async def test_bridge(self):
        bot = Bot(self.cfg, self.db)
        bot.is_ready = lambda: True
        ch = NS(send=AsyncMock(return_value=self.message))
        bot.channel = lambda i: ch
        app = web.Application()
        app.router.add_post("/review", bot.review)
        async with TestClient(TestServer(app)) as client:
            req = payload()
            self.assertEqual((await client.post("/review", json=req)).status, 401)
            headers = {"X-COSH-Key": self.cfg.secret}
            for _ in range(2):
                res = await client.post("/review", json=req, headers=headers)
                self.assertEqual((await res.json())["state"], "pending")
            self.assertEqual(ch.send.await_count, 2)
            req["rows"][0]["draft"]["decision"] = "promote"
            self.assertEqual((await client.post("/review", json=req, headers=headers)).status, 400)
        await bot.close()

    async def test_failed_delivery_is_not_repeated(self):
        v = self.view()
        v.bot.publish.side_effect = RuntimeError("offline")
        await v.decide(self.i, "approved")
        await v.decide(self.i, "approved")
        self.assertEqual(self.db.lookup("1")[1], "check_delivery")
        v.bot.publish.assert_awaited_once()
        v.bot.debug.assert_awaited_once()
