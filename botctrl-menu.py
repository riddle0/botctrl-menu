#!/usr/bin/env python3
"""
botctrl interactive menu — pick a -a action, fill its parameters, pick a bot,
then run the built `botctrl` command.

Catalog + per-action example flags are parsed LIVE from `botctrl -e`, so the
menu always matches the installed botctrl. Available bot names are parsed LIVE
from ~/.botctrl (API_URL_<Bot> / BOT_NAME_<alias> / CO_BOT_NAME for Corrade).

For the Corrade fleet we build with `-c <bot>` (Corrade mode). The catalog is the
live `botctrl -e` action list merged with the Corrade-only/config actions botctrl
supports (verified against its case blocks). LifeBots-only actions (reply_dialog,
touch_attachment, bot_location) are EXCLUDED — this fleet is Corrade-only.

Usage:
  botctrl-menu.py                 interactive
  botctrl-menu.py --list          print the parsed action catalog and exit
  botctrl-menu.py ACTION          run ACTION directly (skip the action menu)
  botctrl-menu.py --action ACT    same, alternate spelling
  botctrl-menu.py ACT --bot BOT   pick bot non-interactively ("default" ok)
  botctrl-menu.py ACT -y          run without a final confirm
"""
import argparse, os, re, shlex, subprocess, sys

HOME = os.path.expanduser("~")
BOTCTRL_CONFIG = os.path.expanduser("~/.botctrl")

FLAG_DESC = {
    "A": "avatar UUID (e.g. give_money target)",
    "B": "dialog button text",
    "C": "chat channel (integer)",
    "D": "Corrade Manager data selector",
    "F": "filter string (attachments list)",
    "M": "message body",
    "N": "recipient / avatar-or-object name",
    "O": "object or outfit name",
    "S": "subject (e.g. group notice)",
    "T": "text (notecard text or dialog button)",
    "c": "Corrade bot name",
    "k": "API key",
    "l": "location (SLURL or ~/.botctrl alias)",
    "n": "LifeBots bot name",
    "s": "bot secret",
    "u": "UUID (object / avatar / group, or ~/.botctrl alias)",
    "z": "number (hover-height delta, or L$ amount)",
}

# Actions that only make sense against LifeBots (not a Corrade -c bot).
LIFEBOTS_ONLY = {"reply", "reply_dialog", "touch_attachment", "bot_location",
                  "location"}

# Corrade-only actions (usage.txt) that `botctrl -e` shows no example for, but
# botctrl DOES support (verified against its case blocks). Each is a dict with
# `flags` = the -flags it consumes; a trailing "c" marks it as needing a Corrade
# bot (-c), which the menu resolves to the chosen bot.
CORRADE_EXTRA = [
    {"name": "anim_start",        "desc": "start an animation from bot inventory (UUID)",
     "flags": ["c", "u"]},
    {"name": "anim_stop",         "desc": "stop an animation from bot inventory (UUID)",
     "flags": ["c", "u"]},
    {"name": "attach",            "desc": "attach an inventory UUID as Default attachment",
     "flags": ["c", "u"]},
    {"name": "detach",            "desc": "detach a worn item by UUID",
     "flags": ["c", "u"]},
    {"name": "conference",        "desc": "create a conference/call with avatars (CSV names)",
     "flags": ["c", "T"]},
    {"name": "conference_detail", "desc": "detail of a conference session (session UUID)",
     "flags": ["c", "u"]},
    {"name": "conference_list",   "desc": "list active conference sessions",
     "flags": ["c"]},
    {"name": "createlandmark",    "desc": "create a landmark at current location",
     "flags": ["c", "N"]},
    {"name": "currentsim",        "desc": "report the simulator the bot is on",
     "flags": ["c"]},
    {"name": "fly",               "desc": "toggle the bot's flying state",
     "flags": ["c"]},
    {"name": "flyto",             "desc": "fly to coordinates (X/Y/Z)",
     "flags": ["c", "l"]},
    {"name": "gesture",           "desc": "play a gesture from bot inventory (UUID)",
     "flags": ["c", "u"]},
    {"name": "getattachmentspath", "desc": "list the bot's attachment paths",
     "flags": ["c"]},
    {"name": "getavatarpickdata", "desc": "avatar profile pick data (agent UUID, pick UUID)",
     "flags": ["c", "A", "u"]},
    {"name": "getgroupmemberdata", "desc": "a GroupMember structure member (data selector)",
     "flags": ["c", "D"]},
    {"name": "get_hoverheight",   "desc": "get the bot's hover height (z-offset)",
     "flags": ["c"]},
    {"name": "getmembersonline",  "desc": "list group members currently online",
     "flags": ["c"]},
    {"name": "getregiontop",      "desc": "list region top scripts",
     "flags": ["c"]},
    {"name": "getselfdata",       "desc": "a bot self-data structure member (default Health)",
     "flags": ["c", "D"]},
    {"name": "http",              "desc": "Corrade HTTP request (action via -T, URL via -M)",
     "flags": ["c", "T", "M"]},
    {"name": "inventory",         "desc": "list bot inventory / inventory cwd",
     "flags": ["c"]},
    {"name": "key2displayname",   "desc": "resolve an avatar display name (UUID)",
     "flags": ["c", "u"]},
    {"name": "networkmanagerdata", "desc": "a NetworkManager structure member (data selector)",
     "flags": ["c", "D"]},
    {"name": "playsound",         "desc": "play a sound from bot inventory (UUID)",
     "flags": ["c", "u"]},
    # BotControl config actions (no bot needed)
    {"name": "botalias",          "desc": "list configured bot name aliases",
     "flags": []},
    {"name": "slurlalias",        "desc": "list configured SLURL location aliases",
     "flags": []},
    {"name": "uuidalias",         "desc": "list configured UUID aliases",
     "flags": []},
]


def run_botctrl_e():
    """Run `botctrl -e` and return its stdout text."""
    try:
        return subprocess.run(["botctrl", "-e"], capture_output=True,
                              text=True, timeout=30).stdout
    except FileNotFoundError:
        sys.exit("botctrl not found on PATH (installed? /usr/local/bin/botctrl)")
    except subprocess.TimeoutExpired:
        sys.exit("botctrl -e timed out")


def parse_catalog(text):
    """Parse `botctrl -e` into [{name, desc, flags:[...]}]."""
    actions, cur = [], None
    for line in text.splitlines():
        if line[:1] in (" ", "\t"):              # indented -> example/desc line
            if cur and line.strip().startswith("botctrl"):
                args = shlex.split(line.strip())
                # flags are single-letter options; drop the -a action selector
                flags = [a[1] for a in args
                         if re.fullmatch(r"-[A-Za-z]", a) and a[1] != "a"]
                for f in flags:
                    if f not in cur["flags"]:
                        cur["flags"].append(f)
            continue
        m = re.match(r"^([a-zA-Z_][a-zA-Z0-9_]*) : (.+)$", line)
        if m:                                    # column-0 action header
            cur = {"name": m.group(1), "desc": m.group(2).strip(), "flags": []}
            actions.append(cur)
    return actions


def load_botctrl():
    """Parse ~/.botctrl into a {KEY: value} map."""
    cfg = {}
    if os.path.exists(BOTCTRL_CONFIG):
        for line in open(BOTCTRL_CONFIG):
            line = line.strip()
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            v = v.strip().strip('"').strip("'").strip()
            cfg[k.strip()] = v
    return cfg


def available_bots(cfg):
    """Corrade bots from API_URL_<Bot> (underscores->spaces) + BOT_NAME aliases."""
    bots, seen = [], set()
    for k, v in cfg.items():
        if k.startswith("API_URL_") and k != "API_URL_":
            n = k[len("API_URL_"):].replace("_", " ")
        elif k.startswith("BOT_NAME_") and k != "BOT_NAME_":
            n = k[len("BOT_NAME_"):].replace("_", " ")
        else:
            continue
        if n and n.lower() not in seen:
            seen.add(n.lower())
            bots.append(n)
    return bots


def pick_from_list(title, items, allow_skip=True, default=None):
    print("\n" + title)
    for i, it in enumerate(items, 1):
        print("  %2d) %s" % (i, it))
    prompt = "Choice [1-%d]" % len(items)
    if default is not None:
        prompt += " (Enter=%s)" % default
    if allow_skip and not items:
        prompt += " (or 0=none)"
    while True:
        raw = input(prompt + ": ").strip()
        if allow_skip and raw == "" and default is not None:
            return default
        if raw == "0":
            return None
        if raw.isdigit() and 1 <= int(raw) <= len(items):
            return items[int(raw) - 1]
        print("  invalid choice.")


def main():
    ap = argparse.ArgumentParser(description="Interactive botctrl -a action menu")
    ap.add_argument("--list", action="store_true", help="print catalog and exit")
    ap.add_argument("--action", help="skip action menu; pick by exact name")
    ap.add_argument("act", nargs="?", help="action name (same as --action, positional)")
    ap.add_argument("--bot", help="skip bot menu; bot name or 'default'")
    ap.add_argument("-y", "--yes", action="store_true", help="run without confirm")
    ap.add_argument("-q", "--quiet", action="store_true",
                    help="emit only botctrl's raw stdout (no menu text / confirm) - "
                         "pipe to jq")
    args = ap.parse_args()

    catalog = parse_catalog(run_botctrl_e())
    # augment with Corrade-only / config actions that botctrl supports but -e
    # shows no example for
    known = {a["name"] for a in catalog}
    for a in CORRADE_EXTRA:
        if a["name"] not in known:
            catalog.append(a)
    # Corrade fleet only: drop actions that require a LifeBots bot.
    catalog = [a for a in catalog if a["name"] not in LIFEBOTS_ONLY]
    if args.list:
        for a in catalog:
            print("%-20s %s  [flags: %s]" % (
                a["name"], a["desc"], ", ".join("-%s" % f for f in a["flags"])))
        return

    if not catalog:
        sys.exit("no actions parsed from `botctrl -e`")

    # 1) pick action
    sel = args.action or args.act
    if sel:
        match = next((a for a in catalog if a["name"] == sel), None)
        if not match:
            sys.exit("action %r not found" % sel)
        action = match
    else:
        labels = ["%s — %s" % (a["name"], a["desc"]) for a in catalog]
        choice = pick_from_list("Available -a actions:", labels)
        if choice is None:
            sys.exit("aborted")
        action = next(a for a in catalog if a["name"] == choice.split(" —", 1)[0])

    if not args.quiet:
        print("\n  selected: -a %s  (%s)" % (action["name"], action["desc"]))

    if action["name"] in LIFEBOTS_ONLY:
        print("  ⚠ LifeBots-only action — it won't work with a Corrade -c bot.")

    # 2) list the parameters (flags) for this command
    if not args.quiet:
        print("\nParameters for `-a %s`:" % action["name"])
        if not action["flags"]:
            print("  (none)")
        for f in action["flags"]:
            print("  -%-1s  %s" % (f, FLAG_DESC.get(f, "value")))

    needs_bot = "n" in action["flags"] or "c" in action["flags"]
    cfg = load_botctrl()
    bots = available_bots(cfg)

    # 3) pick a bot (Corrade mode -> -c), if the action uses one
    bot = None
    if needs_bot:
        if args.bot:
            bot = cfg.get("CO_BOT_NAME", "BottyC") if args.bot == "default" else args.bot
        else:
            default_bot = cfg.get("CO_BOT_NAME")
            bots_for_pick = bots or ([default_bot] if default_bot else [])
            bot = pick_from_list("Available bots (Corrade -c):", bots_for_pick,
                                 default=default_bot)
    if not args.quiet:
        print("\n  bot: %s" % (bot or "(none)"))

    # 4) collect parameter values
    params = []
    for f in action["flags"]:
        if f in ("n", "c"):          # bot handled separately
            continue
        val = input("  -%s %s: " % (f, FLAG_DESC.get(f, "value"))).strip()
        if val:
            params.append("-" + f)
            params.append(val)

    cmd = ["botctrl", "-a", action["name"]]
    if bot:
        cmd += ["-c", bot]
    cmd += params

    if not args.quiet:
        print("\n  built command: %s" % " ".join(cmd))
        sys.stdout.flush()

    # 5) run
    if not args.quiet and not args.yes:
        if input("Run it? [y/N] ").strip().lower() != "y":
            sys.exit("aborted")
    if not args.quiet:
        print("--- output ---")
        sys.stdout.flush()
    try:
        r = subprocess.run(cmd, text=True, timeout=180)
    except subprocess.TimeoutExpired:
        sys.exit("botctrl timed out (180s)")
    sys.exit(r.returncode)


if __name__ == "__main__":
    main()