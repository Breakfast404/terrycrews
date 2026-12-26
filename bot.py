import discord
from discord.ext import commands, tasks
import json
import random
import re
from pathlib import Path
import os
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from collections import Counter
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("DISCORD_BOT_TOKEN")
TRACKED_CHANNEL_ID = 1503413791231316038

DATA_FILE = Path("data.json")

TERRY_RESPONSES = [
    "That’s what I like to see! Keep that energy coming!",
    "Feel the power! POWERRRR!",
    "Yeah! Keep grinding — we’re building greatness!",
    "Bro, that is straight domination!",
    "Love the intensity. Keep pushing!",
    "Yes! That is the move right there!",
    "You’re bringing the heat! Don’t stop now!",
    "Now that is discipline. Respect!",
    "Beautiful effort. Stay strong!",
    "Push it to the limit — that’s how champions are made!",
    "You got the fire! Keep that momentum!",
    "This is the kind of work that changes lives!",
    "I feel the power! Keep going!",
    "That’s grind mode. Love it!",
    "Big energy. Big results. Keep it up!",
    "You’re on the path to greatness! Keep pushing!",
    "That’s the spirit! Keep that fire burning!",
    "You’re making gains and taking names! Keep it up!",
    "Feel the burn! That’s how you grow stronger!",
    "I miss my daddy. I want to make him proud with every rep! Keep it up, you’re doing amazing!",
    "HOLY MOLY! Look at this guy",
    "Absolute Unit Alert!",
    "My pecs are trembling just watching this!",
    "My biceps are flexing in solidarity with you right now!",
    "I'm gonna cum crazy style!"
]

RUSSELL_RESPONSES = [
    "I doubt it but okay",
    "suuuure you did.",
    "bruh",
    "who invited this guy?",
    "yeah right lol",
    "did you count those with your eyes closed?",
    "bro really said that with his chest",
    "uh huh. and I'm the Pope.",
    "we're just gonna take your word for that one huh",
    "bold of you to log that publicly",
    "the audacity is unreal",
    "I'm not mad, I'm just disappointed",
    "that's... a number. sure.",
    "okay buddy",
    "someone's feeling brave today",
    "I'll believe it when I see it",
    "are we counting the ones you did in your dreams too?",
    "respect the hustle I guess... I guess",
    "bro really showed up",
    "not me having to witness this",
    "the courage alone deserves something",
    "classic Russell move right here",
    "logged it before the sweat even dried huh",
    "sure those weren't sitdowns?",
    "we'll add it to the list of things I don't believe",
    "my guy really said hold my protein shake",
    "a bold claim from a bold man",
    "noted. skeptically.",
    "the numbers don't lie but people do",
    "Russ, the Bus",
    "okay I'll allow it. this time.",
]

WORKOUT_REGEX = re.compile(
    r"\s*([+-]?\d+)\s*([A-Za-z ]+)\s*$",
    re.IGNORECASE,
)
WORKOUT_REACTIONS = {
    "pushups": "💪",
    "pullups": "🐒",
    "situps": "🔥",
    "squats": "🦵"
}

BADGES = {
    "daily_pushups_50":  ("💪",     "Arm Warmer"),
    "daily_pushups_100": ("💪💪",   "Pump It Up"),
    "daily_pushups_200": ("💪💪💪", "Terry Mode"),
    "daily_pullups_50":  ("🐒",     "Branch Swinger"),
    "daily_pullups_100": ("🐒🐒",   "Jungle King"),
    "daily_pullups_200": ("🐒🐒🐒", "Silverback"),
    "daily_situps_50":   ("🔥",     "Heating Up"),
    "daily_situps_100":  ("🔥🔥",   "On Fire"),
    "daily_situps_200":  ("🔥🔥🔥", "Blazing"),
    "daily_squats_50":   ("🦵",     "Leg Day"),
    "daily_squats_100":  ("🦵🦵",   "Quad Father"),
    "daily_squats_200":  ("🦵🦵🦵", "Thunder Thighs"),
}
DAILY_BADGE_THRESHOLDS = [50, 100, 200]

FRUIT_REWARDS = {
    25:  ("🍇", "Grapes"),
    50:  ("🥭", "Mango"),
    100: ("🍉", "Watermelon"),
    200: ("🍒", "Cherry"),
    500: ("🍯", "Honey Pot"),
}

# ---------------------------------------------------------------------------
# Challenge mode
# ---------------------------------------------------------------------------
CHALLENGE_FILE = Path("challenge.json")
EASTERN = ZoneInfo("America/New_York")

CHALLENGE_DURATION_HOURS = 12
CHALLENGE_CUTOFF_HOUR = 12          # no new challenges after noon Eastern
CHALLENGE_TARGET_MIN = 200
CHALLENGE_TARGET_MAX = 600
CHALLENGE_BATCH_START = 30          # fresh Terry
CHALLENGE_BATCH_GASSED = 10         # gassed-out Terry
CHALLENGE_RATE_MEGA = 50            # 1-in-50 per Terry defeat
CHALLENGE_RATE_ULTRA = 100          # 1-in-100 per Terry defeat

CHALLENGE_ACCEPT_LINES = [
    "OH IT'S ON! You wanna go rep for rep with TERRY? I accept!",
    "A CHALLENGER APPROACHES! I've been waiting all day for this. LET'S GO!",
    "You challenged the wrong man, baby! I accept — and I do NOT lose!",
    "HAHAAA! I love it! I ACCEPT. May the best pecs win!",
    "You got guts, I'll give you that. Challenge ACCEPTED!",
    "I'm gonna be honest — I respect this. But respect won't save you. I ACCEPT!",
    "POWERRRR! You want a piece of Terry? Come get it! I accept!",
    "Finally! Somebody with the courage! Challenge accepted, my friend!",
]

CHALLENGE_TOO_LATE_LINES = [
    "Nah nah nah, it's too late in the day for that! Come back before noon Eastern and I'll DESTROY you properly.",
    "You think you can challenge Terry at this hour? My pecs are already in bed. Before noon Eastern, baby!",
    "Too late! A real challenge needs a full 12 hours. Catch me before noon Eastern.",
    "I admire the energy, but the gym closes on challenges after noon Eastern. Tomorrow!",
]

CHALLENGE_ALREADY_ACTIVE_LINES = [
    "I'm ALREADY in a challenge! One war at a time, baby. Jump in and log your reps!",
    "Terry's already going! Hop in — everybody's welcome to try and beat me.",
    "Can't start what's already started! Get in there and log some reps!",
]

CHALLENGE_BATCH_LINES_STRONG = [
    "Just knocked out {reps} {exercise}. Barely felt it!",
    "{reps} more {exercise}. I'm just getting WARM!",
    "Easy. {reps} {exercise} down. POWERRRR!",
    "BOOM! {reps} {exercise}. Who's next?",
    "{reps} {exercise}, no sweat. My pecs are singing!",
]

CHALLENGE_BATCH_LINES_TIRED = [
    "Hoo... {reps} {exercise}. Gettin' spicy now.",
    "{reps} more {exercise}. I'm feelin' that one, not gonna lie.",
    "Alright... {reps} {exercise}. Gimme a second.",
    "{reps} {exercise}. My arms are writing me a letter.",
    "Whew. {reps} {exercise}. Still standing though!",
]

CHALLENGE_BATCH_LINES_GASSED = [
    "...{reps} {exercise}. That's... that's all I got in me right now.",
    "{reps} {exercise}. I can't feel my arms. Worth it.",
    "Only {reps} {exercise} that time. Don't you dare tell anybody.",
    "{reps}. {exercise}. I'm running on pure Old Spice at this point.",
    "{reps} {exercise}... my pecs have filed a complaint.",
]

CHALLENGE_TERRY_WINS_LINES = [
    "AND THAT'S WHY I'M TERRY! Nobody out-reps the man!",
    "You came close, but close doesn't get the briefs, baby!",
    "TERRY REMAINS UNDEFEATED! But hey — you made me work for it.",
    "Better luck next time! My pecs salute your effort though.",
]

CHALLENGE_USER_WINS_LINES = [
    "NO WAY. YOU ACTUALLY DID IT. I am HONORED to lose to you!",
    "I... I have no words. You beat TERRY. Take my respect. Take everything!",
    "YOU BEAT ME! And I have never been happier to lose! LEGEND!",
    "That's real POWER right there. You earned this one, champion!",
]

# Challenge-only items — the Mega Rares. Rolled once per item per Terry defeat
# (NOT per rep), and only for users who actually beat him. The rarest in the
# game by a wide margin.
CHALLENGE_ITEMS = [
    # Mega Rare — 1 in 50 per defeat
    ("terrys_respect",   "🏆", "Terry's Genuine Respect",       CHALLENGE_RATE_MEGA),
    ("terrys_defeat",    "🎖️", "Certificate of Terry's Defeat", CHALLENGE_RATE_MEGA),
    ("terrys_tears",     "😭", "A Vial of Terry's Tears",       CHALLENGE_RATE_MEGA),
    # Ultra Rare — 1 in 100 per defeat
    ("terrys_crown",     "👑", "The Crown Terry Handed Over",   CHALLENGE_RATE_ULTRA),
    ("terrys_last_rep",  "🥇", "Terry's Very Last Rep",         CHALLENGE_RATE_ULTRA),
]

# Per-exercise drop weight. 1.0 is a full-value rep (the rate below as written);
# situps are easier to rack up, so they roll at 60% of a pullup's chance.
EXERCISE_DROP_WEIGHTS = {
    "situps": 0.6,
}

# Raffle items earned by logging reps. Each entry: (id, emoji, name, drop_rate)
# drop_rate is 1-in-X per full-value rep.
RAFFLE_ITEMS = [
    # Tier 1 — Common (1 in 2,000)
    ("used_briefs",      "🩲", "Terry's Used Briefs",          2000),
    ("sweat_bucket",     "🪣", "Bucket of Gym Sweat",          2000),
    ("rotisserie",       "🍗", "Post-Workout Rotisserie Chicken", 2000),
    ("mystery_liquid",   "💧", "Mysterious Gym Liquid",        2000),
    ("ripped_shirt",     "🧻", "Ripped Shirt Fragment",        2000),
    # Tier 2 — Uncommon (1 in 4,000)
    ("protein_eggplant", "🍆", "Protein Eggplant",             4000),
    ("plunger",          "🪠", "Plunger of Destiny",           4000),
    ("preworkout_rooster","🐓","Pre-Workout Rooster",          4000),
    ("spare_heart",      "🫀", "Spare Heart",                  4000),
    ("chef_bicep",       "🤌", "Chef's Kiss Bicep",            4000),
    # Tier 3 — Rare (1 in 7,000)
    ("spare_skull",      "💀", "Terry's Spare Skull",          7000),
    ("sacred_thigh",     "🦵", "The Sacred Thigh",             7000),
    ("old_spice_trumpet","🎺", "Old Spice Trumpet",            7000),
    ("titanium_nipple",  "🔩", "Titanium Nipple",              7000),
    ("bicep_brain",      "🧠", "Bicep with a Brain",           7000),
    # Tier 4 — Epic (1 in 12,000)
    ("volcanic_pec",     "🌋", "Volcanic Left Pec",            12000),
    ("third_pec",        "👁️", "The Third Pec",                12000),
    ("bonus_lung",       "🫁", "Bonus Lung",                   12000),
    ("groin_snapper",    "🪤", "The Groin Snapper",            12000),
    ("pregnant_gains",   "🫃", "Pregnant with Gains",          12000),
    # Tier 5 — Legendary (1 in 25,000)
    ("blessed_cheeks",   "🍑", "Terry's Blessed Cheeks",       25000),
    ("baby_terry",       "👶", "Baby Terry",                   25000),
    ("lips_of_power",    "🫦", "Lips of Pure Power",           25000),
    ("terrys_soul",      "🎭", "Terry's Actual Soul",          25000),
    ("real_hug",         "🫂", "A Real Hug from Terry",        25000),
    # Tier 6 — Mythic (1 in 50,000)
    ("belly_button_lint","🧆", "Terry's Belly Button Lint",    50000),
    ("swallowed_tooth",  "🦷", "Terry's Swallowed Baby Tooth", 50000),
    ("sentient_worm",    "🪱", "The Sentient Gym Worm",        50000),
    ("sweat_culture",    "🧫", "Terry's Sweat Culture (Lab Grade)", 50000),
    ("the_tongue",       "👅", "A Piece of Terry's Tongue",    50000),
]
# Lookup for display only. Challenge items are included here so `!items` can
# render them, but stay out of RAFFLE_ITEMS so reps can never roll them.
RAFFLE_ITEM_MAP = {item[0]: item for item in RAFFLE_ITEMS + CHALLENGE_ITEMS}

def current_date_string() -> str:
    return date.today().isoformat()


def normalize_user_data(user_data):
    user_data.setdefault("pushups", 0)
    user_data.setdefault("pullups", 0)
    user_data.setdefault("situps", 0)
    user_data.setdefault("squats", 0)
    user_data.setdefault("daily_pushups", 0)
    user_data.setdefault("daily_pullups", 0)
    user_data.setdefault("daily_situps", 0)
    user_data.setdefault("daily_squats", 0)
    user_data.setdefault("daily_date", "")
    # The workout channel opened in May 2026. All pre-goal totals belong to 2026.
    if "years" not in user_data:
        user_data["years"] = {"2026": {
            "reps": {key: user_data[key] for key in WORKOUT_REACTIONS},
            "goals": {},
        }}
    user_data.setdefault("badges", [])
    user_data.setdefault("fruits", {})
    user_data.setdefault("items", [])


def ensure_daily_counts(user_data):
    today = current_date_string()
    if user_data.get("daily_date") != today:
        user_data["daily_date"] = today
        user_data["daily_pushups"] = 0
        user_data["daily_pullups"] = 0
        user_data["daily_situps"] = 0
        user_data["daily_squats"] = 0


def load_data():
    if DATA_FILE.exists():
        loaded = json.loads(DATA_FILE.read_text())
        for user_data in loaded.values():
            normalize_user_data(user_data)
            ensure_daily_counts(user_data)
        return loaded
    return {}


def save_data(data):
    DATA_FILE.write_text(json.dumps(data, indent=2))


def normalize_exercise(raw: str):
    raw = raw.lower().replace(" ", "")
    if raw == "p" or raw.startswith("push"):
        return "pushups"
    if raw == "u" or raw.startswith("pull"):
        return "pullups"
    if raw == "s" or raw.startswith("sit"):
        return "situps"
    if raw == "q" or raw.startswith("squ"):
        return "squats"
    return None


def parse_workout_message(content: str):
    match = WORKOUT_REGEX.fullmatch(content)
    if not match:
        return None

    amount = int(match.group(1))
    exercise = normalize_exercise(match.group(2))
    if exercise is None:
        return None

    return amount, exercise


def get_workout_response(exercise: str, amount: int, user_data: dict, username: str = "") -> str:
    workout_name = exercise
    pool = RUSSELL_RESPONSES if username == "russ.ll" else TERRY_RESPONSES
    response = random.choice(pool)
    abs_amount = abs(amount)
    daily_count = user_data[f"daily_{exercise}"]
    total_count = user_data[exercise]

    if amount < 0:
        return (
            f"{response} {abs_amount} {workout_name} corrected. "
            f"Leaderboard total: {total_count} {workout_name}. "
            f"{daily_count} {workout_name} so far today!"
        )

    return f"{response} {daily_count} {workout_name} so far today!"


def check_new_badges(user_data: dict, exercise: str) -> list:
    daily_count = user_data[f"daily_{exercise}"]
    earned = user_data.setdefault("badges", [])
    new_badges = []
    for threshold in DAILY_BADGE_THRESHOLDS:
        badge_id = f"daily_{exercise}_{threshold}"
        if daily_count >= threshold and badge_id not in earned:
            earned.append(badge_id)
            new_badges.append(badge_id)
    return new_badges


def check_new_fruits(user_data: dict, exercise: str, before: int, after: int) -> list:
    """Returns list of thresholds crossed this workout (daily milestones)."""
    fruits = user_data.setdefault("fruits", {})
    crossed = []
    for threshold in sorted(FRUIT_REWARDS):
        if before < threshold <= after:
            key = f"{exercise}_{threshold}"
            fruits[key] = fruits.get(key, 0) + 1
            crossed.append(threshold)
    return crossed


def get_drop_multiplier(user_data: dict) -> float:
    """1x base; each pushup above 100 daily adds 1%, capped at 3x (at 300 pushups)."""
    daily_pushups = user_data.get("daily_pushups", 0)
    bonus = min(max(0, daily_pushups - 100), 200)
    return 1.0 + bonus / 100.0


def roll_raffle_items(rep_count: int, exercise: str, multiplier: float = 1.0) -> list:
    """Roll once per rep against every item's drop rate. Returns list of won item ids."""
    won = []
    weight = EXERCISE_DROP_WEIGHTS.get(exercise, 1.0) * multiplier
    for _ in range(rep_count):
        for item in RAFFLE_ITEMS:
            effective_rate = max(1, int(item[3] / weight))
            if random.randint(1, effective_rate) == 1:
                won.append(item[0])
    return won


def get_fruit_totals(user_data: dict) -> dict:
    """Returns {threshold: total_count} summed across all exercises."""
    totals = {t: 0 for t in FRUIT_REWARDS}
    for key, count in user_data.get("fruits", {}).items():
        try:
            threshold = int(key.rsplit("_", 1)[1])
            if threshold in totals:
                totals[threshold] += count
        except (ValueError, IndexError):
            pass
    return totals


def get_top_badges(user_data: dict) -> str:
    earned = set(user_data.get("badges", []))
    parts = []
    for exercise in ["pushups", "pullups", "situps", "squats"]:
        for threshold in [200, 100, 50]:
            badge_id = f"daily_{exercise}_{threshold}"
            if badge_id in earned:
                parts.append(BADGES[badge_id][0])
                break
    return " ".join(parts)


def year_record(user_data, when):
    year = str(when.astimezone(EASTERN).year)
    return user_data["years"].setdefault(year, {"reps": {}, "goals": {}})


def apply_workout(user_data: dict, exercise: str, amount: int, when: datetime) -> str:
    reps = year_record(user_data, when)["reps"]
    reps[exercise] = max(0, reps.get(exercise, 0) + amount)

    field = exercise
    daily_field = f"daily_{exercise}"

    user_data[field] = max(user_data[field] + amount, 0)
    user_data[daily_field] = max(user_data[daily_field] + amount, 0)

    save_data(data)
    return WORKOUT_REACTIONS[exercise]


# ---------------------------------------------------------------------------
# Challenge state
# ---------------------------------------------------------------------------
def load_challenge():
    if CHALLENGE_FILE.exists():
        try:
            return json.loads(CHALLENGE_FILE.read_text())
        except (ValueError, OSError):
            return None
    return None


def save_challenge(state):
    if state is None:
        CHALLENGE_FILE.unlink(missing_ok=True)
    else:
        CHALLENGE_FILE.write_text(json.dumps(state, indent=2))


def build_terry_batches(target: int) -> list:
    """Batch sizes shrinking from ~30 to ~10 as Terry approaches his target.

    The shrink is what leaks information: the challenger can feel Terry gassing
    out, but never learns the target itself.
    """
    batches = []
    done = 0
    span = CHALLENGE_BATCH_START - CHALLENGE_BATCH_GASSED
    while done < target:
        progress = done / target
        size = round(CHALLENGE_BATCH_START - span * progress)
        size = max(CHALLENGE_BATCH_GASSED, min(CHALLENGE_BATCH_START, size))
        size = min(size, target - done)
        batches.append(size)
        done += size
    return batches


def build_batch_times(start: datetime, end: datetime, count: int) -> list:
    """Evenly spread `count` posts across the window, with jitter so Terry
    doesn't post on a robotic metronome."""
    total = (end - start).total_seconds()
    step = total / count
    times = []
    for i in range(count):
        offset = step * (i + 1) + random.uniform(-0.35, 0.05) * step
        offset = max(60.0, min(total - 60.0, offset))
        times.append(start + timedelta(seconds=offset))
    times.sort()
    return times


def create_challenge(exercise: str, author) -> dict:
    now = datetime.now(timezone.utc)
    end = now + timedelta(hours=CHALLENGE_DURATION_HOURS)
    target = random.randint(CHALLENGE_TARGET_MIN, CHALLENGE_TARGET_MAX)
    batches = build_terry_batches(target)
    times = build_batch_times(now, end, len(batches))

    return {
        "exercise": exercise,
        "challenger_id": str(author.id),
        "challenger_name": author.display_name,
        "start": now.isoformat(),
        "end": end.isoformat(),
        "target": target,
        "batches": batches,
        "times": [t.isoformat() for t in times],
        "posted": 0,
        "terry_done": 0,
        "participants": {},
    }


def challenge_is_open_now() -> bool:
    """Challenges must start before noon Eastern so they resolve by midnight."""
    return datetime.now(EASTERN).hour < CHALLENGE_CUTOFF_HOUR


def batch_flavor(done: int, target: int) -> list:
    progress = done / target if target else 1.0
    if progress < 0.4:
        return CHALLENGE_BATCH_LINES_STRONG
    if progress < 0.75:
        return CHALLENGE_BATCH_LINES_TIRED
    return CHALLENGE_BATCH_LINES_GASSED


def record_challenge_reps(state: dict, user, exercise: str, amount: int):
    """Count a logged rep toward the active challenge, if it matches."""
    if not state or state["exercise"] != exercise:
        return
    participants = state.setdefault("participants", {})
    user_id = str(user.id)
    entry = participants.setdefault(user_id, {"name": user.display_name, "reps": 0})
    entry["name"] = user.display_name
    entry["reps"] = max(0, entry["reps"] + amount)


def roll_challenge_items() -> list:
    """One roll per item, per Terry defeat (not per rep). Returns won item ids."""
    won = []
    for item in CHALLENGE_ITEMS:
        if random.randint(1, item[3]) == 1:
            won.append(item[0])
    return won


def should_process_message(message: discord.Message) -> bool:
    if message.author.bot:
        return False
    if message.channel.id != TRACKED_CHANNEL_ID:
        return False
    return True


def has_bot_reaction(message: discord.Message) -> bool:
    return any(reaction.me for reaction in message.reactions)


def process_workout_message(message: discord.Message):
    parsed = parse_workout_message(message.content)
    if parsed is None:
        return None

    amount, exercise = parsed
    user_data = get_user(message.author)
    emoji = apply_workout(user_data, exercise, amount, message.created_at)
    response_text = get_workout_response(exercise, amount, user_data, message.author.name)
    return emoji, response_text


async def catch_up_channel(channel: discord.TextChannel):
    processed_count = 0
    messages = [msg async for msg in channel.history(limit=200)]
    for history_message in reversed(messages):
        if not should_process_message(history_message):
            continue

        if has_bot_reaction(history_message):
            continue

        parsed = parse_workout_message(history_message.content)
        if parsed is None:
            continue

        amount, exercise = parsed
        user_data = get_user(history_message.author)
        emoji = apply_workout(user_data, exercise, amount, history_message.created_at)
        won_items = []
        if exercise in ("pullups", "pushups", "situps", "squats") and amount > 0:
            won_items = roll_raffle_items(amount, exercise, get_drop_multiplier(user_data))
            if won_items:
                user_data.setdefault("items", []).extend(won_items)
                save_data(data)
        try:
            await history_message.add_reaction(emoji)
        except discord.Forbidden:
            pass
        if won_items:
            item_lines = "\n".join(
                f"🎰 {RAFFLE_ITEM_MAP[iid][1]} **{RAFFLE_ITEM_MAP[iid][2]}** dropped! (1 in {RAFFLE_ITEM_MAP[iid][3]:,})"
                for iid in won_items
            )
            await channel.send(f"{history_message.author.mention} (while Terry was away) {item_lines}")
        processed_count += 1

    if processed_count:
        await channel.send(
            f"Caught up on {processed_count} missed workout message{'s' if processed_count != 1 else ''}."
        )

data = load_data()
active_challenge = load_challenge()

intents = discord.Intents.default()
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)

def get_user(user):
    user_id = str(user.id)
    if user_id not in data:
        data[user_id] = {
            "name": user.display_name,
            "pushups": 0,
            "pullups": 0,
            "situps": 0,
            "squats": 0,
            "daily_pushups": 0,
            "daily_pullups": 0,
            "daily_situps": 0,
            "daily_squats": 0,
            "daily_date": current_date_string(),
            "badges": [],
            "fruits": {},
            "items": [],
        }

    user_data = data[user_id]
    user_data["name"] = user.display_name
    normalize_user_data(user_data)
    ensure_daily_counts(user_data)
    return user_data

# on_ready fires again on every gateway reconnect, so catch-up is gated to run
# only on the first ready of a process.
startup_done = False


MONDAY_ADS = (
    "Oh man, it’s time for my Feastables chocolate bar! Is it leg day fuel? No. Is it delicious? YES! Grab one and some sour candies on your next Walmart run!",
    "I put a Feastables chocolate bar on the top shelf to keep it out of reach. Then I remembered I’m SIX FOOT TWO. Go buy one and throw some sour candies in the cart for me!",
    "Terry loves a good superset. One bite of a Feastables chocolate bar, two sour candies, thirty seconds to get my face back to normal. Pick up both and try it!",
    "My left pec wants a Feastables chocolate bar. My right pec wants sour candies. Folks, we’ve been negotiating since breakfast. BUY BOTH!",
    "I just did twelve curls with a shopping basket full of Feastables chocolate bars and sour candies. Grab a basket and meet me in the candy aisle!",
    "MrBeast, I read the script. You want me to SHARE my Feastables chocolate bar? With THIS crew? Everybody go buy your own! I’ll spring for the sour candies.",
    "You hear that crinkle? That’s the sound of Terry opening a Feastables chocolate bar as quietly as possible. Too late. The whole gym’s here. Somebody buy more bars and sour candies!",
    "I thought I had my game face down. Then I ate three sour candies at once. Grab a bag and a Feastables chocolate bar and see if you can keep a straight face!",
    "Welcome to Terry’s meal prep! I bought five Feastables chocolate bars and five bags of sour candies. That’s Monday sorted. Who’s making the Tuesday run?",
    "It’s high noon! Draw your wallets, head to the candy aisle and pick up a Feastables chocolate bar and some sour candies. This town IS big enough for both!",
)


@tasks.loop(time=time(12, tzinfo=EASTERN))
async def monday_ad():
    now = datetime.now(EASTERN)
    if now.weekday() != 0 or now.hour != 12 or now.minute != 0:
        return

    channel = bot.get_channel(TRACKED_CHANNEL_ID)
    if channel is None:
        print("Monday ad skipped: workout channel unavailable", flush=True)
        return
    try:
        await channel.send(f"📣 **Terry’s pretend sponsor break**\n{random.choice(MONDAY_ADS)}")
    except discord.HTTPException as exc:
        print(f"Monday ad failed: {exc}", flush=True)


@bot.event
async def on_ready():
    global startup_done
    print(f"Logged in as {bot.user}", flush=True)

    if not challenge_tick.is_running():
        challenge_tick.start()

    if not monday_ad.is_running():
        monday_ad.start()

    if startup_done:
        return
    startup_done = True

    channel = bot.get_channel(TRACKED_CHANNEL_ID)
    if not channel:
        print(f"Tracked channel {TRACKED_CHANNEL_ID} not found.")
        return

    await catch_up_channel(channel)

async def resolve_challenge(channel):
    global active_challenge
    state = active_challenge
    active_challenge = None
    save_challenge(None)

    exercise = state["exercise"]
    terry_total = state["terry_done"]
    participants = state.get("participants", {})

    lines = [
        f"🏁 **CHALLENGE OVER — {exercise}!**",
        f"Terry finished with **{terry_total} {exercise}**.",
        "",
    ]

    if not participants:
        lines.append("...and not one soul showed up.")
        lines.append(random.choice(CHALLENGE_TERRY_WINS_LINES))
        await channel.send("\n".join(lines))
        return

    board = sorted(participants.items(), key=lambda kv: kv[1]["reps"], reverse=True)
    for i, (_, p) in enumerate(board[:10], start=1):
        mark = "✅" if p["reps"] > terry_total else "❌"
        lines.append(f"{mark} {i}. {p['name']} — {p['reps']} {exercise}")

    winners = [(uid, p) for uid, p in board if p["reps"] > terry_total]
    lines.append("")

    if not winners:
        lines.append(random.choice(CHALLENGE_TERRY_WINS_LINES))
        await channel.send("\n".join(lines))
        return

    lines.append(random.choice(CHALLENGE_USER_WINS_LINES))
    for uid, p in winners:
        won = roll_challenge_items()
        if not won:
            lines.append(f"🏅 **{p['name']}** beat Terry — but the Mega Rare rolls came up empty.")
            continue
        user_data = data.get(uid)
        if user_data is not None:
            user_data.setdefault("items", []).extend(won)
        for item_id in won:
            item = RAFFLE_ITEM_MAP[item_id]
            lines.append(
                f"🎰 **{p['name']}** pulled a MEGA RARE — {item[1]} **{item[2]}**! "
                f"(1 in {item[3]} per defeat)"
            )
    save_data(data)
    await channel.send("\n".join(lines))


@tasks.loop(seconds=60)
async def challenge_tick():
    if not active_challenge:
        return

    channel = bot.get_channel(TRACKED_CHANNEL_ID)
    if not channel:
        return

    now = datetime.now(timezone.utc)
    exercise = active_challenge["exercise"]

    # Collect every batch whose scheduled time has passed. If the machine was
    # asleep this sweeps up all the missed ones at once.
    idx = active_challenge["posted"]
    due_total = 0
    while (
        idx < len(active_challenge["batches"])
        and datetime.fromisoformat(active_challenge["times"][idx]) <= now
    ):
        due_total += active_challenge["batches"][idx]
        idx += 1

    if due_total:
        caught_up = (idx - active_challenge["posted"]) > 1
        active_challenge["posted"] = idx
        active_challenge["terry_done"] += due_total
        save_challenge(active_challenge)

        done = active_challenge["terry_done"]
        if caught_up:
            text = (
                f"While nobody was watching, Terry ground out **{due_total} {exercise}**. "
                f"Total: **{done} {exercise}**."
            )
        else:
            line = random.choice(batch_flavor(done, active_challenge["target"]))
            text = line.format(reps=due_total, exercise=exercise)
            text += f" — **{done} {exercise}** total."
        await channel.send(f"💪 {text}")

    if now >= datetime.fromisoformat(active_challenge["end"]):
        await resolve_challenge(channel)


@challenge_tick.before_loop
async def before_challenge_tick():
    await bot.wait_until_ready()


def format_remaining(delta: timedelta) -> str:
    total = max(0, int(delta.total_seconds()))
    hours, minutes = divmod(total // 60, 60)
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"


async def send_challenge_status(ctx):
    if not active_challenge:
        await ctx.send(
            "Terry's just standing here flexing. No challenge running — "
            "throw one down with `!challenge p`, `!challenge u`, `!challenge s`, "
            "or `!challenge q`."
        )
        return

    exercise = active_challenge["exercise"]
    done = active_challenge["terry_done"]
    end = datetime.fromisoformat(active_challenge["end"])
    remaining = end - datetime.now(timezone.utc)
    end_et = end.astimezone(EASTERN)

    lines = [
        f"🏁 **Challenge status — {exercise}**",
        f"💪 Terry: **{done} {exercise}** so far *(and he's not done)*",
        f"⏳ **{format_remaining(remaining)}** left — ends {end_et.strftime('%-I:%M %p')} Eastern",
        "",
    ]

    participants = active_challenge.get("participants", {})
    if not participants:
        lines.append(f"Nobody's logged a single {exercise}. Terry is disappointed in all of you.")
        await ctx.send("\n".join(lines))
        return

    board = sorted(participants.items(), key=lambda kv: kv[1]["reps"], reverse=True)
    for i, (_, p) in enumerate(board[:10], start=1):
        diff = p["reps"] - done
        if diff > 0:
            note = f"🔥 ahead by {diff}"
        elif diff == 0:
            note = "😐 dead even"
        else:
            note = f"behind by {abs(diff)}"
        lines.append(f"{i}. {p['name']} — {p['reps']} {exercise} ({note})")

    await ctx.send("\n".join(lines))


@bot.command()
async def goal(ctx, *, target=""):
    """Check yearly goals or set one with !goal 2000p."""
    now = datetime.now(EASTERN)
    user_data = get_user(ctx.author)
    record = year_record(user_data, now)
    goals = record["goals"]
    hint = "Set or update with `!goal 2000p` • p pushups • u pullups • s situps • q squats"
    if target:
        parsed = parse_workout_message(target)
        if not parsed or not 1 <= parsed[0] <= 999_999_999:
            await ctx.send(f"Choose a target from 1 to 999,999,999 reps. {hint}")
            return
        amount, exercise = parsed
        goals[exercise] = amount
        save_data(data)

    lines = [f"🎯 **{now.year} goals for {ctx.author.display_name}**"]
    for key, emoji in WORKOUT_REACTIONS.items():
        count = record["reps"].get(key, 0)
        label = f"{emoji} **{key.title()}**"
        if key not in goals:
            lines.append(f"{label} • {count:,} reps • No goal set")
            continue
        total = goals[key]
        status = "✅ Goal reached!" if count >= total else f"{total - count:,} left"
        lines.append(f"{label} • {count:,} / {total:,} ({count * 100 // total}%) • {status}")
    lines.append(hint)
    await ctx.send("\n".join(lines), allowed_mentions=discord.AllowedMentions.none())


@bot.command(name="challenge")
async def challenge_cmd(ctx, exercise: str = ""):
    global active_challenge

    if exercise.lower() in ("status", "info", "check"):
        await send_challenge_status(ctx)
        return

    target_exercise = normalize_exercise(exercise) if exercise else None
    if target_exercise is None:
        await ctx.send(
            "Challenge Terry with `!challenge p` (pushups), `!challenge u` (pullups), "
            "`!challenge s` (situps), or `!challenge q` (squats). "
            "Check a live one with `!challenge status`."
        )
        return

    if active_challenge:
        await ctx.send(random.choice(CHALLENGE_ALREADY_ACTIVE_LINES))
        return

    if not challenge_is_open_now():
        await ctx.send(random.choice(CHALLENGE_TOO_LATE_LINES))
        return

    active_challenge = create_challenge(target_exercise, ctx.author)
    save_challenge(active_challenge)

    end_et = datetime.fromisoformat(active_challenge["end"]).astimezone(EASTERN)
    await ctx.send(
        f"{ctx.author.mention} {random.choice(CHALLENGE_ACCEPT_LINES)}\n"
        f"🏁 **{CHALLENGE_DURATION_HOURS}-hour {target_exercise} challenge!** "
        f"Ends {end_et.strftime('%-I:%M %p')} Eastern.\n"
        f"Anybody can join — just log your {target_exercise} like normal. "
        f"Beat my total and you get one shot at something nobody else can have."
    )


def owner_dm():
    async def allowed(ctx):
        return ctx.guild is None and await bot.is_owner(ctx.author)

    return commands.check(allowed)


async def relay_message(ctx, channel_id, text):
    channel = bot.get_channel(channel_id)
    if not isinstance(channel, discord.TextChannel):
        await ctx.send("I couldn't find that server text channel. Copy its channel ID and try again.")
        return

    try:
        member = channel.guild.get_member(ctx.author.id) or await channel.guild.fetch_member(ctx.author.id)
        for sender in (member, channel.guild.me):
            permissions = channel.permissions_for(sender)
            if not (permissions.view_channel and permissions.send_messages):
                await ctx.send("We both need permission to view and post in that channel.")
                return
        posted = await channel.send(text, allowed_mentions=discord.AllowedMentions.none())
    except discord.NotFound:
        await ctx.send("I couldn't find the channel or your membership in that server.")
    except discord.Forbidden:
        await ctx.send("Discord denied access to that server or channel.")
    except discord.HTTPException:
        await ctx.send("I couldn't confirm delivery. Check the channel before retrying.")
    else:
        await ctx.send(f"Sent to {channel.guild.name} / #{channel.name}: {posted.jump_url}",
                       allowed_mentions=discord.AllowedMentions.none())


@bot.command(hidden=True)
@owner_dm()
async def say(ctx, *, message=""):
    """Post to the workout channel from an owner DM."""
    if not message.strip():
        await ctx.send("Usage: !say <message>")
        return
    await relay_message(ctx, TRACKED_CHANNEL_ID, message)


@bot.command(name="send", hidden=True)
@owner_dm()
async def send_to_channel(ctx, *, destination_and_message=""):
    """Post to a specific server text channel from an owner DM."""
    parts = destination_and_message.split(maxsplit=1)
    if len(parts) != 2 or not re.fullmatch(r"[0-9]{15,20}", parts[0]):
        await ctx.send("Usage: !send <channel ID> <message>")
        return
    await relay_message(ctx, int(parts[0]), parts[1])


@say.error
@send_to_channel.error
async def relay_error(ctx, error):
    if not isinstance(error, commands.CheckFailure):
        raise error


@bot.event
async def on_message(message):
    if message.author.bot:
        return

    await bot.process_commands(message)

    if message.channel.id != TRACKED_CHANNEL_ID:
        return

    parsed = parse_workout_message(message.content)
    if parsed is None:
        return

    amount, exercise = parsed
    user_data = get_user(message.author)
    before_daily = user_data[f"daily_{exercise}"]
    emoji = apply_workout(user_data, exercise, amount, message.created_at)
    after_daily = user_data[f"daily_{exercise}"]

    if active_challenge:
        record_challenge_reps(active_challenge, message.author, exercise, amount)
        save_challenge(active_challenge)

    new_fruits = []
    new_badges = []
    won_items = []
    if amount > 0:
        new_fruits = check_new_fruits(user_data, exercise, before_daily, after_daily)
        new_badges = check_new_badges(user_data, exercise)
        if exercise in ("pullups", "pushups", "situps", "squats"):
            won_items = roll_raffle_items(amount, exercise, get_drop_multiplier(user_data))
            if won_items:
                user_data.setdefault("items", []).extend(won_items)
        if new_fruits or new_badges or won_items:
            save_data(data)

    try:
        await message.add_reaction(emoji)
    except discord.Forbidden:
        pass

    response_text = get_workout_response(exercise, amount, user_data, message.author.name)
    msg = f"{message.author.mention} {response_text}"
    if new_fruits:
        fruit_lines = "\n".join(
            f"{FRUIT_REWARDS[t][0]} **{FRUIT_REWARDS[t][1]}** — {t} {exercise} today!"
            for t in new_fruits
        )
        msg += f"\n{fruit_lines}"
    if new_badges:
        badge_lines = "\n".join(
            f"🏅 **{BADGES[b][1]}** {BADGES[b][0]} — unlocked!"
            for b in new_badges
        )
        msg += f"\n{badge_lines}"
    if won_items:
        drop_mult = get_drop_multiplier(user_data)
        mult_str = f" *({drop_mult:.2g}x daily bonus)*" if drop_mult > 1.0 else ""
        item_lines = "\n".join(
            f"🎰 {RAFFLE_ITEM_MAP[iid][1]} **{RAFFLE_ITEM_MAP[iid][2]}** dropped! (1 in {RAFFLE_ITEM_MAP[iid][3]:,})"
            for iid in won_items
        )
        msg += f"\n{item_lines}{mult_str}"
    await message.channel.send(msg)

@bot.command()
async def leaderboard(ctx):
    users = list(data.values())

    if not users:
        await ctx.send("No workouts logged yet.")
        return

    users.sort(key=lambda u: u["pushups"], reverse=True)

    lines = ["🏆 **Workout Leaderboard**"]
    for i, user in enumerate(users[:10], start=1):
        top = get_top_badges(user)
        badge_str = f" {top}" if top else ""
        lines.append(
            f"{i}. {user['name']}{badge_str} — {user['pushups']} pushups, "
            f"{user['pullups']} pullups, {user['situps']} situps, {user['squats']} squats"
        )

    await ctx.send("\n".join(lines))

@bot.command()
async def me(ctx):
    user_data = get_user(ctx.author)
    earned = user_data.get("badges", [])
    badge_str = ""
    if earned:
        badge_str = "\n🏅 Badges: " + "  ".join(
            f"{BADGES[b][0]} {BADGES[b][1]}" for b in earned if b in BADGES
        )
    totals = get_fruit_totals(user_data)
    fruit_str = ""
    if any(totals.values()):
        fruit_str = "\n🍽️ Fruits: " + "  ".join(
            f"{FRUIT_REWARDS[t][0]} ×{c}"
            for t, c in sorted(totals.items())
            if c > 0
        )
    await ctx.send(
        f"**{user_data['name']}**\n"
        f"{user_data['pushups']} pushups | {user_data['pullups']} pullups | "
        f"{user_data['situps']} situps | {user_data['squats']} squats\n"
        f"{user_data['daily_pushups']} pushups today | {user_data['daily_pullups']} pullups today | "
        f"{user_data['daily_situps']} situps today | {user_data['daily_squats']} squats today"
        f"{badge_str}"
        f"{fruit_str}"
    )


@bot.command()
async def badges(ctx):
    user_data = get_user(ctx.author)
    earned = set(user_data.get("badges", []))
    lines = [f"🏅 **{ctx.author.display_name}'s Badge Collection**"]
    for badge_id, (emoji, name) in BADGES.items():
        marker = "✅" if badge_id in earned else "⬜"
        lines.append(f"{marker} {emoji} **{name}**")
    await ctx.send("\n".join(lines))

@bot.command()
async def items(ctx):
    has_any = False
    lines = ["🎰 **Everyone's Items**"]
    for user_data in data.values():
        user_items = user_data.get("items", [])
        if not user_items:
            continue
        has_any = True
        counts = Counter(user_items)
        item_str = "  ".join(
            f"{RAFFLE_ITEM_MAP[iid][1]}×{count}" if count > 1 else RAFFLE_ITEM_MAP[iid][1]
            for iid, count in counts.items()
            if iid in RAFFLE_ITEM_MAP
        )
        lines.append(f"**{user_data['name']}**: {item_str}")

    if not has_any:
        await ctx.send("No items collected yet. Log some reps for a chance to win!")
        return

    await ctx.send("\n".join(lines))


@bot.command()
async def droprates(ctx):
    TIERS = [
        (2000,  "Tier 1 — Common"),
        (4000,  "Tier 2 — Uncommon"),
        (7000,  "Tier 3 — Rare"),
        (12000, "Tier 4 — Epic"),
        (25000, "Tier 5 — Legendary"),
        (50000, "Tier 6 — Mythic"),
    ]

    lines = ["🎰 **Drop Rates** *(1 rep = 1 roll per item)*"]
    weight_notes = "  ".join(
        f"{WORKOUT_REACTIONS[ex]} {ex} roll at **{w:.0%}** rate"
        for ex, w in sorted(EXERCISE_DROP_WEIGHTS.items())
    )
    if weight_notes:
        lines.append(f"*{weight_notes} — everything else is full value.*")

    for rate, tier_name in TIERS:
        tier_items = [item for item in RAFFLE_ITEMS if item[3] == rate]
        if not tier_items:
            continue
        lines.append(f"\n**{tier_name}** — 1 in {rate:,} per rep")
        for item in tier_items:
            lines.append(f"{item[1]} {item[2]}")

    lines.append("\n🏆 **MEGA RARES** — *only by beating Terry in `!challenge`*")
    lines.append("*Rolled once per item **per Terry defeat** — not per rep.*")
    for rate, label in [(CHALLENGE_RATE_MEGA, "Mega Rare"), (CHALLENGE_RATE_ULTRA, "Ultra Rare")]:
        tier_items = [item for item in CHALLENGE_ITEMS if item[3] == rate]
        if not tier_items:
            continue
        lines.append(f"\n**{label}** — 1 in {rate} per defeat")
        for item in tier_items:
            lines.append(f"{item[1]} {item[2]}")

    await ctx.send("\n".join(lines))


bot.run(TOKEN)