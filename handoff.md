# Terry Crews Bot — Agent Handoff

Context another agent needs before touching this project. Setup/ops instructions
live in [README.md](README.md); this file covers how the code is shaped and where
the sharp edges are.

Last updated: 2026-12-20.

## What this is

A single-file Discord bot (`bot.py`, ~1030 lines) that watches one channel for
workout logs like `50 pushups` or `10q`, reacts with an emoji, replies in Terry
Crews' voice, and tracks totals, badges, fruit milestones, and a raffle-style
item drop system. There is also a "challenge mode" where Terry grinds out a
secret rep target over 12 hours and users try to beat him.

**Repo:** https://github.com/Breakfast404/terrycrews (public, `main`).
There is no test suite, no CI, and no linter config. Verification is manual:
`python -m py_compile bot.py`, then restart and watch `bot.log`.

## Layout

| Path | Purpose |
| --- | --- |
| `bot.py` | Everything: constants, parsing, game logic, commands, event handlers |
| `data.json` | Per-user stats. Written by `save_data()` on every rep. The only durable state |
| `challenge.json` | Active challenge, if any. Deleted when a challenge resolves |
| `bot.log` | stdout+stderr from the LaunchAgent. Append-only, already ~1.5 MB |
| `.env` | `DISCORD_BOT_TOKEN`. Not committed anywhere |
| `restart-bot.command` | Double-clickable launchctl unload/load |
| `update-bot.sh` | Pull-and-restart deploy script, run on a 5-min timer |
| `launchd/` | Copies of both LaunchAgent plists (live copies are in `~/Library/LaunchAgents/`) |
| `update.log` | Deploy history: what was pulled, restarted, or aborted |
| `.venv/` | Python 3.9. **Must** use `./.venv/bin/python`, not system/conda python |

`TRACKED_CHANNEL_ID = 1503413791231316038` is hardcoded at the top of `bot.py`.
Anything outside that channel is ignored for rep logging (bot `!commands` still
work anywhere).

## How a rep gets logged

1. `on_message` fires → ignores bots → `bot.process_commands` → bails if the
   channel isn't `TRACKED_CHANNEL_ID`.
2. `parse_workout_message(content)` runs `WORKOUT_REGEX.fullmatch` —
   `\s*([+-]?\d+)\s*([A-Za-z ]+)\s*$`. The whole message must be a number plus a
   word, so "did 50 pushups today" does **not** count.
3. `normalize_exercise()` maps the word to a canonical key:

   | Shorthand | Also matches | Canonical key |
   | --- | --- | --- |
   | `p` | `push*` | `pushups` |
   | `u` | `pull*` | `pullups` |
   | `s` | `sit*` | `situps` |
   | `q` | `squ*` | `squats` |

   Note `s` → situps and `squats` → squats coexist because the situp branch is
   `raw == "s" or raw.startswith("sit")` — a bare `s` can never mean squats.
   **If you add an exercise, pick a letter that doesn't collide and check the
   startswith prefixes.**
4. `apply_workout()` increments `<exercise>` and `daily_<exercise>`, clamped at 0
   so negative corrections can't go below zero, and saves.
5. Fruits, badges, and raffle rolls fire only when `amount > 0`.
6. Reply is assembled in `on_message` and sent as one message.

### Adding a new exercise — the full checklist

Exercises are not driven by a single registry; the key appears in ~10 places.
Grep for `situps` and mirror every hit:

- `WORKOUT_REACTIONS` — the reaction emoji
- `BADGES` — three entries, `daily_<ex>_50/100/200`
- `normalize_exercise()` — the shorthand branch
- `normalize_user_data()` — two `setdefault` calls (`<ex>`, `daily_<ex>`)
- `ensure_daily_counts()` — the midnight reset
- `get_user()` — the new-user dict literal
- `get_top_badges()` — the exercise list
- the two raffle-eligibility tuples (`in ("pullups", "pushups", ...)`)
- `!leaderboard`, `!me` output strings
- `!challenge` help text (two places: `challenge_cmd` and `send_challenge_status`)
- `README.md` shorthand line

Existing users in `data.json` are backfilled automatically — `load_data()` runs
`normalize_user_data()` on every record, so new keys appear without a migration.

## Item drops

`roll_raffle_items(rep_count, exercise, multiplier)` rolls **once per rep per
item** against each item's 1-in-X rate. With ~22 items averaging a few thousand,
the practical rate is roughly one drop per 190 full-value reps.

Two independent modifiers stack:

- **`EXERCISE_DROP_WEIGHTS`** (near `RAFFLE_ITEMS`) — per-exercise value.
  Currently `{"situps": 0.6}`; everything absent is 1.0. Situps were made worth
  60% of a pullup because they're the easiest to rack up in volume.
- **`get_drop_multiplier(user_data)`** — a *pushup-only* daily bonus. Each daily
  pushup above 100 adds 1%, capped at 3.0x at 300. It is keyed on
  `daily_pushups` regardless of which exercise is being rolled, so a big pushup
  day boosts drops on every exercise that session. That's intentional today, but
  it surprises people — don't "fix" it without asking.

Effective rate is `item_rate / (exercise_weight * multiplier)`, floored at 1.

Challenge items (`CHALLENGE_ITEMS`) are a separate pool, rolled once per item per
Terry defeat, and are deliberately excluded from `RAFFLE_ITEMS` so reps can never
produce them. `RAFFLE_ITEM_MAP` merges both pools for display only.

## Challenge mode

`!challenge <p|u|s|q>` starts a 12-hour head-to-head, but only before **noon
Eastern** (`CHALLENGE_CUTOFF_HOUR`) so it resolves before midnight. One
challenge is global at a time; anyone who logs the matching exercise is
automatically entered.

Terry's entire schedule is **precomputed at challenge creation** — a random
target (200–600), a list of shrinking batch sizes (30 → 10 reps as he gasses
out), and a jittered timestamp for each batch, all persisted to
`challenge.json`. This is the key design decision: `challenge_tick` runs every 60
seconds and sweeps up *every* batch whose timestamp has passed, so a sleeping or
restarted Mac just posts a catch-up message instead of losing reps. Don't
replace this with a live timer.

`active_challenge` is a module-level global mutated in place and re-saved; the
`global active_challenge` declarations in `challenge_cmd` and
`resolve_challenge` matter.

## Operational gotchas

- **Push-to-deploy.** Two LaunchAgents: `com.bcasey.terrybot` runs the bot,
  `com.bcasey.terrybot-updater` runs `update-bot.sh` every 300s to fetch
  `origin/main`, fast-forward, `py_compile` as a gate, and
  `launchctl kickstart -k` the bot. Copies of both plists live in `launchd/`;
  the live ones are in `~/Library/LaunchAgents/`. **The owner deploys by
  pushing to GitHub, not by editing this Mac** — leaving the tree dirty here
  blocks every future auto-update, so don't commit local experiments.
- **Restart is required after any edit.** The bot does not hot-reload. Locally:
  `./update-bot.sh`, double-click `restart-bot.command`, or
  `launchctl kickstart -k gui/501/com.bcasey.terrybot`.
- **Catch-up on startup.** `on_ready` calls `catch_up_channel()`, which walks the
  last 200 messages and processes anything lacking a bot reaction. The reaction
  *is* the idempotency marker — if you ever stop reacting to a message, it will
  be double-counted on the next restart. `startup_done` gates this to the first
  `on_ready` per process, since `on_ready` re-fires on every gateway reconnect.
- **`data` is a module-level global** that `apply_workout()` closes over rather
  than receiving as an argument. Plain `json.dump` on every rep; no locking, no
  backup. Copy `data.json` before any risky change.
- **Python 3.9.** No `match`, no `X | Y` type unions.
- The Mac still sleeps on lid-close, so gaps in `bot.log` are normal;
  discord.py reconnects on wake.

## Verifying game-logic changes

There's no harness, and `bot.py` can't be imported (it calls `bot.run()` at
module scope). To exercise pure functions, parse the AST and `exec` just the
nodes you need:

```python
import ast, random
tree = ast.parse(open("bot.py").read())
ns = {"random": random}
for node in tree.body:
    if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") in {"RAFFLE_ITEMS", "EXERCISE_DROP_WEIGHTS"}:
        exec(compile(ast.Module([node], []), "<x>", "exec"), ns)
    if isinstance(node, ast.FunctionDef) and node.name == "roll_raffle_items":
        exec(compile(ast.Module([node], []), "<x>", "exec"), ns)
# then e.g. len(ns["roll_raffle_items"](400_000, "situps")) and compare to "pullups"
```

Drop-rate changes should be checked over a few hundred thousand simulated reps —
anything smaller is noise.
