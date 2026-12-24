"""Discord access checks, Markdown framing and single-use review receipts."""

import re
import sqlite3
import time
from contextlib import closing


def allowed(actor, guild, channel, cfg):
    return bool(
        guild
        and not actor.bot
        and guild.id == cfg.guild
        and channel.id in cfg.channels
        and actor.id in cfg.users
    )


def chunks(text, limit=1900):
    """Prefer line boundaries and balance fenced blocks, including oversized code lines."""
    fence = ""
    buf = ""
    for line in text.splitlines(keepends=True):
        marker = re.fullmatch(r"\s*```([\w.+-]{0,30})\s*", line)
        if marker:
            if len(buf) + len(line) + 5 > limit:
                yield buf.rstrip("\n") + ("\n```" if fence else "")
                buf = fence
            fence = "" if fence else "```" + marker[1] + "\n"
            buf += line
            continue
        while len(buf) + len(line) + 5 > limit:
            room = limit - len(buf) - 5
            if buf and buf != fence:
                yield buf.rstrip("\n") + ("\n```" if fence else "")
                buf = fence
            else:
                cut = line.rfind(" ", 0, room)
                if cut <= 0:
                    cut = room
                yield buf + line[:cut] + ("\n```" if fence else "")
                buf = fence
                line = line[cut:]
        buf += line
    if buf.strip():
        yield buf.rstrip("\n") + ("\n```" if fence else "")


class Receipts:
    def __init__(self, path):
        self.path = path
        with closing(sqlite3.connect(path)) as c:
            c.execute("""CREATE TABLE IF NOT EXISTS reviews
                (id TEXT PRIMARY KEY, digest TEXT, expires REAL, message TEXT,
                state TEXT, reviewer TEXT)""")
            c.commit()

    def write(self, sql, values):
        with closing(sqlite3.connect(self.path)) as c, c:
            return c.execute(sql, values).rowcount == 1

    def reserve(self, key, digest, ttl):
        return self.write(
            "INSERT OR IGNORE INTO reviews VALUES(?,?,?,NULL,'sending',NULL)",
            (key, digest, time.time() + ttl),
        )

    def bind(self, key, message):
        return self.write(
            "UPDATE reviews SET message=?,state='pending' WHERE id=? AND state='sending'",
            (str(message), key),
        )

    def take(self, key, digest, message, user, action):
        if action not in ("approved", "rejected"):
            return False
        return self.write(
            """UPDATE reviews SET state=?,reviewer=? WHERE id=? AND digest=?
                          AND message=? AND state='pending' AND expires>?""",
            (action, str(user), key, digest, str(message), time.time()),
        )

    def finish(self, key, previous, state):
        return self.write(
            "UPDATE reviews SET state=? WHERE id=? AND state=?", (state, key, previous)
        )

    def lookup(self, key):
        with closing(sqlite3.connect(self.path)) as c:
            return c.execute("SELECT digest,state FROM reviews WHERE id=?", (key,)).fetchone()
