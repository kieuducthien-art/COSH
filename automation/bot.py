"""Discord ingress and one-shot review of COSH reports. Run python -m automation.bot."""

import asyncio
import hashlib
import hmac
import logging
import os
import re
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

import aiohttp
from aiohttp import web
import discord
from discord import app_commands
from dotenv import load_dotenv

from .agent import call_agent
from .control import Receipts, allowed, chunks

ROOT = Path(__file__).resolve().parent
GREEN, YELLOW, RED = 0x168453, 0xE3A425, 0xC33546


def config():
    load_dotenv(ROOT / ".env")

    def ids(key):
        return {int(n.strip()) for n in os.environ[key].split(",") if int(n.strip()) > 0}

    cfg = SimpleNamespace(
        guild=int(os.environ["GUILD_ID"]),
        users=ids("ALLOWED_USER_IDS"),
        channels=ids("ALLOWED_CHANNEL_IDS"),
        review=int(os.environ["REVIEW_CHANNEL_ID"]),
        log=int(os.environ["LOG_CHANNEL_ID"]),
        secret=os.environ["BRIDGE_KEY"],
        ttl=int(os.getenv("APPROVAL_SECONDS", "300")),
        mentions=os.getenv("ENABLE_MENTIONS") == "true",
        webhook=os.getenv("DISCORD_WEBHOOK_URL", ""),
    )
    if (
        not cfg.users
        or not {cfg.review, cfg.log} <= cfg.channels
        or not 10 <= cfg.ttl <= 3600
        or min(len(cfg.secret), len(os.environ["N8N_KEY"])) < 32
        or cfg.secret == os.environ["N8N_KEY"]
    ):
        raise ValueError("Check allowlists, timeout and distinct keys")
    if cfg.webhook and not re.fullmatch(
        r"https://discord\.com/api/webhooks/[0-9]+/[\w.-]+", cfg.webhook
    ):
        raise ValueError("Invalid Discord webhook")
    return cfg


def report_body(payload):
    execution = payload["execution"]
    if not isinstance(execution, str) or not re.fullmatch(r"[0-9]{1,30}", execution):
        raise ValueError
    if not 1 <= len(payload["rows"]) <= 25:
        raise ValueError
    lines = []
    for row in payload["rows"]:
        draft = row["draft"]
        src = row["source"]
        if (
            row["status"] != "PASS"
            or row["dry"] is not False
            or not 85 <= row["score"] <= 100
            or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", src["id"])
            or draft["id"] != src["id"]
            or draft["decision"] != src["decision"]
            or src["decision"]
            not in ("keep", "canary", "promote", "rollback", "rejected", "pending", "stale")
        ):
            raise ValueError
        ev = draft["evidence"]
        if (
            len(ev) != 3
            or len({v["key"] for v in ev}) != 3
            or any(
                v["key"] not in ("completed", "cost", "sla", "violations")
                or type(v["value"]) not in (float, int)
                or v["value"] != src[v["key"]]
                for v in ev
            )
        ):
            raise ValueError
        summary = draft["summary"]
        if (
            not 20 <= len(summary) <= 400
            or re.search(r"@|https?:|[\r\n`]", summary, re.I)
            or "mô phỏng" not in summary.lower()
        ):
            raise ValueError
        lines.append(
            f"{src['id']} · {src['decision']} · {row['score']}/100\n"
            + discord.utils.escape_markdown(summary)
            + "\n"
            + " · ".join(f"{v['key']}={v['value']}" for v in ev)
        )
    body = "\n\n".join(lines)
    return execution, body, hashlib.sha256(body.encode()).hexdigest()


class Review(discord.ui.View):
    def __init__(self, bot, key, body, digest):
        super().__init__(timeout=bot.cfg.ttl)
        self.bot, self.key, self.body, self.digest = bot, key, body, digest
        self.message = None

    async def lock(self, label, color):
        for child in self.children:
            child.disabled = True
        self.stop()
        await self.message.edit(
            embed=discord.Embed(title=f"COSH · {self.key}", description=label, color=color),
            view=self,
        )

    async def on_timeout(self):
        if self.bot.db.finish(self.key, "pending", "expired"):
            await self.lock("Hết hạn. Không phát hành.", RED)

    async def interaction_check(self, i):
        return bool(
            allowed(i.user, i.guild, i.channel, self.bot.cfg)
            and i.channel_id == self.bot.cfg.review
            and self.message
            and i.message.id == self.message.id
        )

    async def decide(self, i, action):
        if not await self.interaction_check(i):
            return
        await i.response.defer(ephemeral=True, thinking=True)
        if not self.bot.db.take(self.key, self.digest, i.message.id, i.user.id, action):
            await i.followup.send("Đã xử lý hoặc hết hạn.", ephemeral=True)
            return
        try:
            if action == "approved":
                await self.lock("Đã duyệt. Đang phát hành một lần.", YELLOW)
                await self.bot.publish(self.key, self.body)
                self.bot.db.finish(self.key, action, "published")
                await self.lock("Đã phát hành.", GREEN)
            else:
                await self.lock("Đã từ chối.", RED)
            await i.followup.send("Đã ghi nhận.", ephemeral=True)
        except Exception as exc:
            self.bot.db.finish(self.key, action, "check_delivery")
            await self.bot.debug(exc)
            await i.followup.send("Kiểm tra biên nhận. Không tự gửi lại.", ephemeral=True)

    @discord.ui.button(label="Approve", style=discord.ButtonStyle.success)
    async def approve(self, i, button):
        await self.decide(i, "approved")

    @discord.ui.button(label="Reject", style=discord.ButtonStyle.danger)
    async def reject(self, i, button):
        await self.decide(i, "rejected")


class Bot(discord.Client):
    def __init__(self, cfg, db):
        intents = discord.Intents.none()
        intents.guilds = True
        intents.guild_messages = intents.message_content = cfg.mentions
        super().__init__(intents=intents, allowed_mentions=discord.AllowedMentions.none())
        self.cfg, self.db = cfg, db
        self.tree = app_commands.CommandTree(self)
        self.runner = None
        self.next_log = 0
        self.cooldowns = {}
        self.serial = asyncio.Lock()

    def channel(self, id):
        channel = self.get_channel(id)
        if not channel or channel.guild.id != self.cfg.guild or id not in self.cfg.channels:
            raise ValueError("Destination not available")
        return channel

    async def debug(self, exc):
        if time.monotonic() < self.next_log:
            return
        self.next_log = time.monotonic() + 5
        trace = "\n".join(
            f"{Path(f.filename).name}:{f.lineno} {f.name}"
            for f in traceback.extract_tb(exc.__traceback__)[-5:]
        )
        try:
            await self.channel(self.cfg.log).send(
                embed=discord.Embed(
                    title=type(exc).__name__, description=trace[:1100] or "COSH", color=RED
                )
            )
        except Exception:
            logging.error("Discord log unavailable (%s)", type(exc).__name__)

    async def publish(self, key, body):
        async with self.serial:
            async with aiohttp.ClientSession() as client:
                target = (
                    discord.Webhook.from_url(self.cfg.webhook, session=client)
                    if self.cfg.webhook
                    else self.channel(self.cfg.log)
                )
                for part in chunks(body):
                    await target.send(
                        embed=discord.Embed(title="COSH · " + key, description=part, color=GREEN),
                        allowed_mentions=discord.AllowedMentions.none(),
                    )
                    await asyncio.sleep(0.55)

    async def review(self, request):
        if not hmac.compare_digest(
            request.headers.get("X-COSH-Key", "").encode(), self.cfg.secret.encode()
        ):
            raise web.HTTPUnauthorized()
        if not self.is_ready():
            raise web.HTTPServiceUnavailable()
        try:
            key, body, digest = report_body(await request.json())
        except (ValueError, TypeError, KeyError, AttributeError):
            raise web.HTTPBadRequest() from None
        async with self.serial:
            if not self.db.reserve(key, digest, self.cfg.ttl):
                old, state = self.db.lookup(key)
                if old != digest:
                    raise web.HTTPConflict()
                if state in ("failed", "sending", "check_delivery"):
                    raise web.HTTPServiceUnavailable()
                return web.json_response(dict(id=key, state=state))
            try:
                ch = self.channel(self.cfg.review)
                for part in chunks(body):
                    await ch.send(
                        embed=discord.Embed(
                            title=f"Bản nháp · {key}", description=part, color=YELLOW
                        )
                    )
                    await asyncio.sleep(0.55)
                view = Review(self, key, body, digest)
                dest = "webhook đã cấu hình" if self.cfg.webhook else str(self.cfg.log)
                view.message = await ch.send(
                    embed=discord.Embed(
                        title=f"COSH · {key}",
                        description=f"Phát hành báo cáo trên một lần tới {dest}? Hết hạn sau {self.cfg.ttl}s. Mã {digest[:12]}. Không điều khiển xe.",
                        color=YELLOW,
                    ),
                    view=view,
                )
                if not self.db.bind(key, view.message.id):
                    raise RuntimeError("Unbound review")
            except Exception as exc:
                self.db.finish(key, "sending", "failed")
                await self.debug(exc)
                raise web.HTTPServiceUnavailable() from None
        return web.json_response(dict(id=key, state="pending"))

    async def answer(self, prompt, channel, send):
        try:
            if time.monotonic() < self.cooldowns.get(channel.id, 0):
                await send("Vui lòng đợi vài giây.")
                return
            self.cooldowns[channel.id] = time.monotonic() + 3
            result = await call_agent(prompt, str(channel.id))
            await send(
                embed=discord.Embed(
                    title="COSH · mô phỏng", color=YELLOW if prompt == "report" else GREEN
                )
            )
            for part in chunks(result):
                await send(part)
                await asyncio.sleep(0.55)
        except Exception as exc:
            await self.debug(exc)
            await send("Không thể xử lý. Xem kênh nhật ký.")

    async def on_message(self, message):
        if not self.cfg.mentions or not allowed(
            message.author, message.guild, message.channel, self.cfg
        ):
            return
        match = re.fullmatch(rf"<@!?{self.user.id}>\s+(.+)", message.content)
        if match:
            async with message.channel.typing():
                await self.answer(match[1], message.channel, message.channel.send)

    async def setup_hook(self):
        guild = discord.Object(id=self.cfg.guild)

        @self.tree.command(
            name="cosh", description="ping | status | report | history | chunks", guild=guild
        )
        async def cosh(i: discord.Interaction, prompt: str):
            if not allowed(i.user, i.guild, i.channel, self.cfg):
                return
            await i.response.defer(thinking=True, ephemeral=True)

            async def send(*args, **kwargs):
                await i.followup.send(*args, **kwargs, ephemeral=True)

            await self.answer(prompt, i.channel, send)

        await self.tree.sync(guild=guild)
        app = web.Application(client_max_size=128 * 1024)
        app.router.add_post("/review", self.review)
        self.runner = web.AppRunner(app, access_log=None)
        await self.runner.setup()
        await web.TCPSite(self.runner, "127.0.0.1", 8790).start()

    async def close(self):
        if self.runner:
            await self.runner.cleanup()
        await super().close()


if __name__ == "__main__":
    bot = Bot(config(), Receipts(ROOT / "reviews.sqlite3"))
    bot.run(os.environ["DISCORD_BOT_TOKEN"])
