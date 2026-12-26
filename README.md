# botctrl-menu

A friendly, guided **CLI menu for `botctrl`** — the command-line tool from
[Truth & Beauty Lab / Missy Restless's BotControl](https://github.com/slbotcontrol/BotControl)
for controlling Corrade scripted agents (bots) in Second Life.

The menu is for **non-developers**: you don't need to remember action names or
their flags. It shows you the full command list, tells you which parameters each
command accepts, lists the bots you have configured, and then builds & runs the
command for you.

This repository also bundles a slightly patched `botctrl` that adds support for
Corrade's native **WAS dialect** (`application/x-www-form-urlencoded`) plus a
`was2json()` helper — see *Also included* below. That is a bonus, not the main
purpose of this project.

---

## Main feature — `botctrl-menu.py` (guided CLI menu)

Run it and pick from menus; it does the rest.

What it does for you:

- **Full command list** — every `-a` action `botctrl` supports, read live from
  `botctrl -e`, so the menu always matches your installed `botctrl`.
- **Parameters per command** — shows the flags the selected action uses, with
  plain-language descriptions (e.g. `-u` UUID, `-M` message, `-S` subject,
  `-N` recipient name, `-D` Corrade data selector, `-z` amount/hover, `-C`
  channel, `-l` location, …) and prompts you for each one.
- **Pick the bot** — lists the bots configured in `~/.botctrl`
  (`API_URL_<Bot>` / `BOT_NAME_<alias>`), deduplicated, and defaults to
  `CO_BOT_NAME`.
- **Builds & runs it** — assembles `botctrl -a <action> -c <bot> <params>`,
  shows the exact command, and runs it after you confirm.

It also fills in **Corrade-only actions** that `botctrl -e` itself doesn't
document (grounded from botctrl's own command blocks), for example:
`getselfdata`, `getmembersonline`, `currentsim`, `getregiontop`, `playsound`,
`gesture`, `conference`, `conference_detail`, `conference_list`, `anim_start`,
`anim_stop`, `attach`, `detach`, `fly`, `flyto`, `key2displayname`,
`networkmanagerdata`, `http`, `inventory`, `getavatarpickdata`,
`getgroupmemberdata`, `get_hoverheight`, `getattachmentspath`, `createlandmark`,
plus the alias listers `botalias`, `slurlalias`, `uuidalias`.

Actions that only work against **LifeBots** (not a Corrade bot) are excluded, so
everything in the menu can actually be run against your Corrade bots.

### Usage

```bash
botctrl-menu.py                         # interactive: pick action → params → bot → run
botctrl-menu.py --list                  # print the parsed action catalog and exit
botctrl-menu.py currentsim              # run an action directly (skip the menu)
botctrl-menu.py currentsim --bot default -y
botctrl-menu.py --action getselfdata --bot Botty
botctrl-menu.py attachments --bot BottyC -q | jq .      # quiet: raw JSON only (pipe to jq)
```

Options:

| Flag | Meaning |
|---|---|
| `--list` | Print the full action catalog (name, description, `-flags`) and exit |
| `--action ACT` / positional `ACT` | Skip the action menu and run this action |
| `--bot BOT` | Skip the bot menu and use this bot name (`default` = `CO_BOT_NAME`) |
| `-y` / `--yes` | Run without the final confirm |
| `-q` / `--quiet` | Emit only botctrl's raw stdout (no menu text) — for piping |

Example — the menu walks you through it:

```
$ botctrl-menu.py
Available -a actions:
   1) activate_group — activate a group tag
   2) attachments — list bot attachments, optionally specify a filter to match
   ...
  23) status — get bot status
  ...
Choice [1-30]: 2
  selected: -a attachments  (...)

Parameters for `-a attachments`:
  -F  filter string (attachments list)
  -n  LifeBots bot name

Available bots (Corrade -c):
   1) BottyC
   2) Botty
Choice [1-2] (Enter=BottyC): 1
  -F filter string: HUD

  built command: botctrl -a attachments -c BottyC -F HUD
Run it? [y/N] y
```

---

## Also included — WAS (x-www-form-urlencoded) dialect patch for `botctrl`

`botctrl` v1.0.4 always POSTs commands as `application/json`. If a Corrade HTTP
service is configured for the **WAS ScriptLanguage**, it instead expects
`application/x-www-form-urlencoded` (`command=...&group=...&password=...`) and
answers in `key=value` form. Against such a service stock `botctrl` gets HTTP
400 and its `jq` pipeline prints nothing.

The bundled patched `botctrl` adds an opt-in mode:

- `was2json()` — converts a Corrade WAS `key=value` response into a JSON object
  (uses `python3`; falls back to raw text) so botctrl's `jq` processing keeps
  working.
- `CORRADE_HTTP_FORM=urlencoded` — makes `botctrl` POST the command as
  `application/x-www-form-urlencoded`. Default remains `json` (backwards
  compatible).

Enable it in `~/.botctrl`:

```bash
export CORRADE_HTTP_FORM="urlencoded"
```

The exact diff is in `0001-was-urlencoded-dialect.patch` (2 hunks).

---

## Prerequisites — clone the T&B Lab / Missy Restless repository FIRST

This repository is an **overlay**; it does not contain the full BotControl tool.
First clone the upstream repository:

```bash
git clone https://github.com/slbotcontrol/BotControl.git BotControl
cd BotControl
```

## Add these files, then install

**Option A — drop-in (recommended):**

```bash
cp /path/to/botctrl-menu/botctrl         ./botctrl
cp /path/to/botctrl-menu/botctrl-menu.py ./botctrl-menu.py
```

**Option B — apply the patch to the upstream `botctrl`:**

```bash
patch -p1 < /path/to/botctrl-menu/0001-was-urlencoded-dialect.patch
cp /path/to/botctrl-menu/botctrl-menu.py ./botctrl-menu.py
```

Then run the normal BotControl installer (from inside the `BotControl` clone),
and put the menu on your PATH:

```bash
sudo ./install
sudo cp botctrl-menu.py /usr/local/bin/botctrl-menu.py
sudo chmod 755 /usr/local/bin/botctrl-menu.py
```

## Configure `~/.botctrl`

The menu and `botctrl` both read `~/.botctrl`. Minimal example:

```bash
export CORRADE_GROUP="your-corrade-group"
export CORRADE_PASSW="your-corrade-group-password"
export CORRADE_HTTP_FORM="urlencoded"      # only if your Corrade HTTP service speaks WAS
export API_URL_YourBot="http://your-corrade-host:8080/"
export CO_BOT_NAME='YourBot'
# botctrl v1.0.4 requires these to be set even for Corrade-only use:
export LB_API_KEY='stub'
export LB_SECRET='stub'
```

The menu lists your bots from the `API_URL_<Bot>` entries (and `BOT_NAME_<alias>`
aliases).

## Verify

```bash
botctrl-menu.py --list                       # see the full command catalog
botctrl-menu.py currentsim --bot default -y  # run one action directly
botctrl-menu.py status --bot default -y
```

You should get a JSON object back (e.g. `{"command":"getselfdata", ... "success":"True"}`).

## Notes

- Requires `botctrl` on your `PATH` (it reads `botctrl -e`), plus `python3` and `jq`.
- The menu targets **Corrade** bots (`-c <bot>`); LifeBots-only actions are
  omitted.
- Some Corrade commands return no `data` unless you pass the command's optional
  `data=` selector (e.g. `getselfdata -D Health`, `getnetworkdata -D CurrentSim`)
  — that's Corrade behaviour, not the menu.
- Applies to `botctrl` v1.0.4 (upstream `VERSION="1.0.4"`).

## License

MIT — same as upstream BotControl. Upstream copyright © 2025-2026 Truth & Beauty
Lab; this overlay (the menu and the WAS-dialect patch) is provided under the
same MIT license.
