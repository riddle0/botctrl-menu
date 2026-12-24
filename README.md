# botctrl — WAS (x-www-form-urlencoded) dialect support

A small patch to **Truth & Beauty Lab's / Missy Restless's `botctrl`** (the
[BotControl](https://github.com/slbotcontrol/BotControl) command-line tool) that
lets it talk to a Corrade HTTP service running in its **native WAS script
dialect** (`application/x-www-form-urlencoded`) instead of only JSON.

## Why

`botctrl` (v1.0.4) POSTs every Corrade command as `Content-Type: application/json`
with a JSON body. But a Corrade HTTP service configured for the **WAS
ScriptLanguage** expects:

```
Content-Type: application/x-www-form-urlencoded
command=getselfdata&group=...&password=...&data=Health
```

and answers in `key=value` form (`command=..&time=..&success=True&data=..`).
Against such a service, stock `botctrl` gets **HTTP 400** and its `jq` pipeline
prints nothing.

This patch adds an opt-in `CORRADE_HTTP_FORM=urlencoded` mode that makes
`botctrl` speak the WAS dialect and convert the `key=value` response back into
JSON so the rest of `botctrl`'s `jq`-based processing keeps working unchanged.

## What changed (2 hunks, see `0001-was-urlencoded-dialect.patch`)

1. **`was2json()` helper** — converts a Corrade WAS `key=value` response body into
   a JSON object (falls back to raw text if `python3` is unavailable).
2. **`CORRADE_HTTP_FORM` switch** in `send_corrade_request()` — when set to
   `urlencoded`, POSTs the command as `application/x-www-form-urlencoded`
   (form-encoding each key/value) and pipes the response through `was2json`;
   otherwise the original JSON behaviour is kept exactly as before.

Default behaviour is unchanged (`json`), so this is backwards compatible.

## Prerequisites — clone the T&B Lab / Missy Restless repository FIRST

This repository is only an **overlay**; it does not contain the full BotControl
tool. First clone the upstream repository:

```bash
git clone https://github.com/slbotcontrol/BotControl.git BotControl
cd BotControl
```

Then add the files from this repository (see next section).

## Add these files, then install

**Option A — drop-in (recommended):** replace the upstream `botctrl` with the
patched one in this repo:

```bash
cp /path/to/botctrl-was-dialect/botctrl ./botctrl
```

**Option B — apply the patch:**

```bash
patch -p1 < /path/to/botctrl-was-dialect/0001-was-urlencoded-dialect.patch
```

Then run the normal BotControl installer (from inside the `BotControl` clone):

```bash
sudo ./install
```

## Configure

Enable the WAS dialect by adding one line to your `~/.botctrl`:

```bash
export CORRADE_HTTP_FORM="urlencoded"
```

Leave it out (or set it to `json`) to keep the original JSON behaviour.

A minimal `~/.botctrl` for a Corrade bot then looks like:

```bash
export CORRADE_GROUP="your-corrade-group"
export CORRADE_PASSW="your-corrade-group-password"
export CORRADE_HTTP_FORM="urlencoded"
export API_URL_YourBot="http://your-corrade-host:8080/"
export CO_BOT_NAME='YourBot'
# botctrl v1.0.4 requires these to be set even for Corrade-only use:
export LB_API_KEY='stub'
export LB_SECRET='stub'
```

## Verify

```bash
corrade -a status -c YourBot            # or: botctrl -a status -c YourBot
corrade -a getselfdata -c YourBot -D Health
```

You should get a JSON object back (e.g. `{"command":"getselfdata", ... "success":"True"}`)
instead of empty output / HTTP 400.

## Notes

- Verified against Corrade HTTP services using the native WAS ScriptLanguage.
- The `was2json` helper needs `python3`; without it the raw `key=value` text is
  returned.
- Some Corrade commands return no `data` unless you pass the command's optional
  `data=` selector (e.g. `getselfdata -D Health`, `getnetworkdata -D CurrentSim`)
  — that's Corrade behaviour, not this patch.
- Applies to `botctrl` v1.0.4 (upstream `VERSION="1.0.4"`).

## License

MIT — same as upstream BotControl. Upstream copyright © 2025-2026 Truth & Beauty
Lab; the WAS-dialect additions are provided under the same MIT license.
