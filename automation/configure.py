"""Create local secrets without passing them in command arguments or printing them."""

import argparse
import getpass
from pathlib import Path
import secrets
from dotenv import set_key, dotenv_values

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", nargs=3, metavar=("GUILD", "CHANNEL", "USER"))
    args = parser.parse_args()
    path = ROOT / ".env"
    if args.init:
        guild, channel, user = args.init
        if not all(x.isdecimal() and int(x) > 0 for x in args.init):
            parser.error("IDs must be positive integers")
        values = dict(
            GUILD_ID=guild,
            ALLOWED_USER_IDS=user,
            ALLOWED_CHANNEL_IDS=channel,
            REVIEW_CHANNEL_ID=channel,
            LOG_CHANNEL_ID=channel,
            N8N_KEY=secrets.token_urlsafe(32),
            BRIDGE_KEY=secrets.token_urlsafe(32),
        )
        with path.open("x", encoding="utf8") as f:
            for line in (ROOT / ".env.example").read_text(encoding="utf8").splitlines():
                key = line.partition("=")[0]
                f.write((key + "=" + values[key] if key in values else line) + "\n")
        return
    if not path.exists():
        parser.error("Run --init GUILD CHANNEL USER first")
    token = getpass.getpass("New Discord bot token (hidden): ").strip()
    if not token or any(c.isspace() for c in token):
        parser.error("Invalid token")
    set_key(str(path), "DISCORD_BOT_TOKEN", token)
    print("Configured guild", dotenv_values(path)["GUILD_ID"])


if __name__ == "__main__":
    main()
