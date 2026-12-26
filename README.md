# Terry Crews Workout Bot

A Discord bot that tracks pushups/pullups/situps/squats, hands out badges, fruit rewards,
and rare raffle-item drops, and cheers you on (or roasts you) with Terry-flavored
encouragement.

## Setup (macOS)

The bot runs from a project-local virtual environment.

```bash
# One-time: create the venv and install dependencies
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

Add your Discord bot token to a `.env` file in this folder:

```
DISCORD_BOT_TOKEN=your_token_here
WEBHOOK_URL=
```

Get the token from the [Discord Developer Portal](https://discord.com/developers/applications)
→ your app → **Bot** → **Reset Token**.

## Running manually

Always use the venv's Python (not the system/conda `python`):

```bash
./.venv/bin/python bot.py
```

## Auto-start on login (recommended)

A macOS **LaunchAgent** starts the bot automatically every time you log in,
restarts it if it crashes, and writes logs to `bot.log`.

- **LaunchAgent file:** `~/Library/LaunchAgents/com.bcasey.terrybot.plist`
- **Logs:** `bot.log` in this folder

The bot only runs while you're logged in — it stops on logout/shutdown and
comes back on next login. For always-on hosting you'd need a dedicated server.

### Sleep behavior

The LaunchAgent wraps the bot in `caffeinate -i`, which prevents the Mac from
idle-sleeping for exactly as long as the bot is running. This keeps the Discord
connection alive instead of dropping every time the machine dozes off.

Caveats:

- **Closing the lid still sleeps the Mac.** `caffeinate -i` only blocks *idle*
  sleep, not lid-close or manual sleep.
- It costs battery. To disable, remove the `caffeinate` and `-i` entries from
  `ProgramArguments` in the plist, then restart the bot.

Confirm it's actively holding sleep off:

```bash
pmset -g assertions | grep caffeinate
```

While the Mac *is* asleep the bot cannot stay connected — sleep shuts down the
network stack. On wake, discord.py reconnects automatically and any reps logged
in the meantime are caught up on the next process start.

### Everyday commands

Check it's running:

```bash
launchctl list | grep terrybot
```

Watch live logs:

```bash
tail -f bot.log
```

Stop it (until next login):

```bash
launchctl unload ~/Library/LaunchAgents/com.bcasey.terrybot.plist
```

Start it again:

```bash
launchctl load ~/Library/LaunchAgents/com.bcasey.terrybot.plist
```

Turn off auto-start permanently: run the `unload` command above, then delete
`~/Library/LaunchAgents/com.bcasey.terrybot.plist`.

### Deploying a change (push-to-deploy)

This Mac is a deploy target, not a workspace: push to
[GitHub](https://github.com/Breakfast404/terrycrews) and it picks the change up
on its own.

```bash
git push                      # from wherever you edit
```

A second LaunchAgent (`com.bcasey.terrybot-updater`) runs `update-bot.sh` every
**5 minutes**. When `origin/main` is ahead it fast-forwards, syntax-checks
`bot.py`, installs new `requirements.txt` deps if that file changed, and restarts
the bot. Docs-only pushes don't trigger a restart.

Worst case your change is live 5 minutes after the push. To apply it right now:

```bash
./update-bot.sh
```

Watch what the updater is doing:

```bash
tail -f update.log
```

A push that breaks `bot.py` **will not take the bot down** — the updater
compiles it first and leaves the running process alone on the old code, logging
the error to `update.log`. Fix it and push again.

Guard rails worth knowing:

- The updater only fast-forwards. If you ever edit files *on this Mac*, the pull
  stops and logs `ABORT: uncommitted local changes` until the tree is clean
  (`git checkout .`).
- Local-only state (`.env`, `data.json`, `challenge.json`, the logs) is
  gitignored, so a pull never touches your stats or token.

### After editing `bot.py` locally

Restart the bot to pick up your changes. Easiest: **double-click `restart-bot.command`**.

Or from the terminal:

```bash
launchctl unload ~/Library/LaunchAgents/com.bcasey.terrybot.plist
launchctl load ~/Library/LaunchAgents/com.bcasey.terrybot.plist
```

## Bot commands

Type these in the tracked Discord channel:

| Command        | What it does                                      |
| -------------- | ------------------------------------------------- |
| `<number> <exercise>` | Log reps, e.g. `50 pushups`, `20 u`, `-10 situps` |
| `!challenge p\|u\|s\|q` | Challenge Terry head-to-head for 12 hours  |
| `!challenge status` | Terry's current total, time left, live standings |
| `!leaderboard` | Top 10 by total pushups                           |
| `!goal` | Show 2027 progress for all four exercises |
| `!goal 2000p` | Set or replace a yearly target. Use p for pushups, u for pullups, s for situps, q for squats. Set targets in advance. Only workouts posted during 2027 Eastern time count, including reps logged before setting a target. |
| `!me`          | Your totals, today's counts, badges, and fruits   |
| `!badges`      | Your full badge collection                        |
| `!items`       | Everyone's collected raffle items                 |
| `!droprates`   | Raffle drop rates by tier                         |

Logging accepts shorthand: `p` = pushups, `u` = pullups, `s` = situps, `q` = squats
(e.g. `10q` is 10 squats).
Negative numbers correct mistakes (e.g. `-10 pushups`).

Every rep rolls for raffle items, but not all reps are worth the same: situps roll
at **60%** of a pullup's chance (`EXERCISE_DROP_WEIGHTS` in `bot.py`). Pushups,
pullups, and squats are full value.

## Files

| File                    | Purpose                                    |
| ----------------------- | ------------------------------------------ |
| `bot.py`                | The bot                                    |
| `data.json`             | Persisted user stats (auto-created/updated) |
| `.env`                  | Secrets — your bot token (not committed)   |
| `requirements.txt`      | Python dependencies                        |
| `restart-bot.command`   | Double-click to restart the bot            |
| `bot.log`               | Runtime logs                               |

## Challenge mode

`!challenge p` (or `u` / `s` / `q`) throws down against Terry.

- **Cutoff:** Terry refuses any challenge started **after noon Eastern**, so a
  12-hour challenge always resolves by midnight ET.
- **One at a time, everyone joins.** A challenge is global. While it's live,
  anyone who logs that exercise is automatically competing — no signup. A second
  `!challenge` gets a voice line telling you to jump into the current one.
- **Terry's target is secret**, randomized 200–600. You never see the number.
  You infer it from his batch sizes: he opens at ~30 reps and grinds down to
  ~10 as he gasses out, with voice lines that get progressively more pathetic.
  He always finishes exactly his target by the deadline.
- **Beat his total** (strictly greater) to win. Ties go to Terry.
- **`!challenge status`** shows Terry's current count, time remaining, and who's
  ahead — without revealing his target.

### Mega Rares

Beating Terry is the *only* way to get these. They cannot drop from reps at any
rate — they live outside `RAFFLE_ITEMS` entirely, so `roll_raffle_items` is
structurally incapable of producing them.

Each item rolls **once per Terry defeat — not per rep**:

| Tier       | Rate           | Items                                              |
| ---------- | -------------- | -------------------------------------------------- |
| Mega Rare  | 1 in 50/defeat | 🏆 Terry's Genuine Respect, 🎖️ Certificate of Terry's Defeat, 😭 A Vial of Terry's Tears |
| Ultra Rare | 1 in 100/defeat | 👑 The Crown Terry Handed Over, 🥇 Terry's Very Last Rep |

Rolls are independent, so a single defeat can theoretically yield more than one.
Overall odds per defeat: **~7.6%** of getting anything, **~0.25%** of two or more.

State lives in `challenge.json` (separate from `data.json`, whose top-level keys
must stay user IDs). It is deleted when a challenge resolves.

### Sleep and challenges

Terry's whole 12-hour rep schedule is precomputed at `!challenge` time, so sleep
can't cheat you. If the Mac is asleep when reps were due, the ticker sweeps up
every missed batch on wake and posts one consolidated catch-up message. Terry
always reaches his target regardless of downtime, and the deadline stays
wall-clock.

## Notes for future edits

`on_ready` fires again on **every gateway reconnect**, not just at startup. The
`startup_done` flag in `bot.py` gates the channel catch-up so it runs once per
process — without it, every sleep/wake cycle re-announces and re-scans the
channel. Keep that guard in place if you add more startup logic.

## Sending messages as Terry

DM Terry from the Discord application owner's account. These commands are
ignored in servers and for other users.

- `!say Nice work today!` posts to the tracked workout channel.
- `!send 1503413791231316038 Nice work today!` targets a server text channel
  by ID. Enable Developer Mode in Discord's Advanced settings, then right-click
  the destination channel and choose Copy Channel ID.

Both you and Terry need permission to view and post in the destination.
Terry sends the text under his bot account without pinging mentions and DMs
you a link to the posted message. Attachments are not forwarded.
