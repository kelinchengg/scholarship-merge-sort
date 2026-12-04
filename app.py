"""
Scholarship Quest - Merge Sort Visualizer
CISC 121 Project

This app ranks scholarship applicants by a final score using Merge Sort that is
implemented by hand, and lets the user step through every split, comparison and merge
 in a retro pixel-RPG style Gradio app.

There are two modes:
  - Watch mode: follow each step or auto-play the sort and see every move.
  - Play mode:  at every comparison, guess which applicant has the higher score
                before it is revealed. Earn points and build a streak.
"""

import os
import random
import gradio as gr

# ---------------------------------------------------------------------------
# 1. Scoring
# ---------------------------------------------------------------------------

MAX_GPA = 4.3           # Queen's GPA scale
MAX_ESSAY = 10          # essay score is out of 10
HOURS_CAP = 200         # volunteer hours above this are treated the same as 200 hours
MAX_APPLICANTS = 30     # keeps the visualization simple and understandable

WEIGHT_GPA = 0.50
WEIGHT_ESSAY = 0.30
WEIGHT_HOURS = 0.20


def score_parts(gpa, hours, essay):
    """Return the points each factor contributes (all three add up to the final score out of 100)."""
    capped_hours = min(hours, HOURS_CAP)
    gpa_points = 100 * WEIGHT_GPA * (gpa / MAX_GPA)
    essay_points = 100 * WEIGHT_ESSAY * (essay / MAX_ESSAY)
    hours_points = 100 * WEIGHT_HOURS * (capped_hours / HOURS_CAP)
    return gpa_points, essay_points, hours_points


def final_score(gpa, hours, essay):
    """Weighted final score out of 100, rounded to 2 decimals."""
    gpa_points, essay_points, hours_points = score_parts(gpa, hours, essay)
    return round(gpa_points + essay_points + hours_points, 2)


# ---------------------------------------------------------------------------
# 2. Input parsing and validation
# ---------------------------------------------------------------------------

def parse_number(text, field_name, line_number):
    """Convert text to a float, or raise a ValueError with a helpful message."""
    try:
        return float(text)
    except ValueError:
        raise ValueError(
            f"Line {line_number}: {field_name} must be a number, but got '{text}'."
        )


def parse_applicants(raw_text):
    """
    Turn the textbox contents into a list of applicant dictionaries.
    Each non-blank line must be: name, GPA, volunteer_hours, essay_score
    Raises ValueError with a user-friendly message if anything is wrong.
    """
    if raw_text is None or raw_text.strip() == "":
        raise ValueError("Please enter at least one applicant, or click 'Generate random applicants'.")

    applicants = []
    lines = raw_text.strip().split("\n")

    for index in range(len(lines)):
        line = lines[index].strip()
        line_number = index + 1

        # Skip blank lines and an optional header row
        if line == "":
            continue
        if line.lower().startswith("name"):
            continue

        parts = line.split(",")
        if len(parts) != 4:
            raise ValueError(
                f"Line {line_number}: expected 4 values (name, GPA, volunteer_hours, essay_score) "
                f"but found {len(parts)}: '{line}'."
            )

        name = parts[0].strip()
        if name == "":
            raise ValueError(f"Line {line_number}: the applicant's name is missing.")

        gpa = parse_number(parts[1].strip(), "GPA", line_number)
        hours = parse_number(parts[2].strip(), "Volunteer hours", line_number)
        essay = parse_number(parts[3].strip(), "Essay score", line_number)

        # Range checks
        if gpa < 0 or gpa > MAX_GPA:
            raise ValueError(f"Line {line_number}: GPA must be between 0 and {MAX_GPA}, but got {gpa}.")
        if hours < 0:
            raise ValueError(f"Line {line_number}: volunteer hours can't be negative (got {hours}).")
        if essay < 0 or essay > MAX_ESSAY:
            raise ValueError(f"Line {line_number}: essay score must be between 0 and {MAX_ESSAY}, but got {essay}.")

        applicants.append({
            "name": name,
            "gpa": gpa,
            "hours": hours,
            "essay": essay,
            "score": final_score(gpa, hours, essay),
            "order": len(applicants) + 1,   # original position, used to show stability on ties
        })

    if len(applicants) == 0:
        raise ValueError("No applicants found. Enter one applicant per line.")
    if len(applicants) > MAX_APPLICANTS:
        raise ValueError(
            f"Please enter at most {MAX_APPLICANTS} applicants so the animation stays readable "
            f"(you entered {len(applicants)})."
        )
    return applicants


def parse_top_n(value, total):
    """Validate N (how many applicants to shortlist)."""
    if value is None:
        raise ValueError("Please enter how many applicants to shortlist (N).")
    if value != int(value):
        raise ValueError(f"N must be a whole number (got {value}).")
    n = int(value)
    if n < 1:
        raise ValueError("N must be at least 1.")
    # If N is bigger than the list, just shortlist everyone
    return min(n, total)


# ---------------------------------------------------------------------------
# 3. Merge Sort with step recording
# ---------------------------------------------------------------------------

def snapshot(array):
    """Copy the current list so later changes don't alter recorded steps."""
    copy = []
    for item in array:
        copy.append(item)
    return copy


def record(steps, array, kind, message, low=0, mid=0, high=0, i=-1, j=-1, winner=""):
    """
    Save one step of the simulation.
    kind: 'start', 'split', 'compare', 'merged', 'done'
    low..mid-1 is the left half, mid..high-1 is the right half,
    i and j are the positions currently being compared,
    winner is 'left' or 'right' for compare steps.
    """
    steps.append({
        "array": snapshot(array),
        "kind": kind,
        "message": message,
        "low": low, "mid": mid, "high": high,
        "i": i, "j": j,
        "winner": winner,
    })


def merge(array, low, mid, high, steps):
    """
    Merge the sorted halves array[low:mid] and array[mid:high] into one
    sorted section, highest score first.
    """
    merged = []
    i = low   # front of the left half
    j = mid   # front of the right half

    # Pattern: compare the front of each half, take the higher score
    while i < mid and j < high:
        left = array[i]
        right = array[j]

        # '>=' keeps the left applicant first on a tie, which makes the sort stable
        if left["score"] >= right["score"]:
            record(steps, array, "compare",
                   f"{left['name']} ({left['score']}) vs {right['name']} ({right['score']}): "
                   f"{left['name']} goes next.", low, mid, high, i, j, "left")
            merged.append(left)
            i += 1
        else:
            record(steps, array, "compare",
                   f"{left['name']} ({left['score']}) vs {right['name']} ({right['score']}): "
                   f"{right['name']} goes next.", low, mid, high, i, j, "right")
            merged.append(right)
            j += 1

    # One half is empty - copy whatever is left in the other half
    while i < mid:
        merged.append(array[i])
        i += 1
    while j < high:
        merged.append(array[j])
        j += 1

    # Write the merged section back into the main list
    for k in range(len(merged)):
        array[low + k] = merged[k]

    names = ", ".join(applicant["name"] for applicant in merged)
    record(steps, array, "merged", f"Merged in order: {names}.", low, mid, high)


def merge_sort_section(array, low, high, steps):
    """Recursively sort array[low:high] (high is exclusive)."""
    # Base case: 0 or 1 applicants is already sorted
    if high - low <= 1:
        return

    mid = (low + high) // 2
    record(steps, array, "split",
           f"Split spots {low + 1}-{high} into {low + 1}-{mid} (left) and {mid + 1}-{high} (right).",
           low, mid, high)

    merge_sort_section(array, low, mid, steps)    # sort left half
    merge_sort_section(array, mid, high, steps)   # sort right half
    merge(array, low, mid, high, steps)           # combine the halves


def merge_sort(applicants):
    """
    Sort applicants by score (highest first) without modifying the input.
    Returns (sorted_list, steps).
    """
    array = snapshot(applicants)
    steps = []
    record(steps, array, "start", "Your applicants line up, in the order they were entered.",
           0, 0, len(array))
    merge_sort_section(array, 0, len(array), steps)
    record(steps, array, "done", "Sorted! Applicants are ranked from highest to lowest score.",
           0, len(array), len(array))
    return array, steps


# ---------------------------------------------------------------------------
# 4. Retro display (HTML for the stage, Markdown for results)
#    Nothing in this section changes the sort - it only draws the recorded steps.
# ---------------------------------------------------------------------------

COLOURS = {
    "left": "#4a8df0",      # blue   - left half
    "right": "#f08a3c",     # orange - right half
    "compare": "#ffd93b",   # yellow - in the matchup
    "merged": "#3ccf6e",    # green  - just merged / final
    "idle": "#b8b8a8",      # grey   - not involved in this step
}


def bar_colour(step, position):
    """Choose a colour for one bar based on what this step is doing."""
    kind = step["kind"]
    if kind == "done":
        return COLOURS["merged"]
    if kind == "start":
        return COLOURS["idle"]
    if kind == "compare" and (position == step["i"] or position == step["j"]):
        return COLOURS["compare"]
    if kind == "merged" and step["low"] <= position < step["high"]:
        return COLOURS["merged"]
    if step["low"] <= position < step["mid"]:
        return COLOURS["left"]
    if step["mid"] <= position < step["high"]:
        return COLOURS["right"]
    return COLOURS["idle"]


def count_compares(steps):
    """How many matchups (compare steps) the whole sort has."""
    total = 0
    for step in steps:
        if step["kind"] == "compare":
            total += 1
    return total


def is_hidden_matchup(step, index, mode, game):
    """In Play mode, a matchup's scores stay hidden until the player guesses."""
    return mode == "play" and step["kind"] == "compare" and game["answers"].get(index, "") == ""


def dialog_text(steps, index, mode, game):
    """Text for the RPG-style dialog box, plus which sound effect to play."""
    step = steps[index]
    kind = step["kind"]

    if kind == "compare" and mode == "play":
        left = step["array"][step["i"]]
        right = step["array"][step["j"]]
        result = game["answers"].get(index, "")
        if result == "":
            return (f"⚔ MATCHUP! Who has the higher score: {left['name']} or {right['name']}? "
                    f"Check their stats and pick below!"), "compare"
        if left["score"] == right["score"]:
            extra = (f" It's a TIE at {left['score']}! The left applicant stays first "
                     f"(Merge Sort is stable).")
        else:
            winner = left if step["winner"] == "left" else right
            loser = right if step["winner"] == "left" else left
            extra = f" {winner['name']} ({winner['score']}) beats {loser['name']} ({loser['score']})."
        if result == "correct":
            return "✔ CORRECT! +10 pts." + extra, "correct"
        return "✘ NOT QUITE!" + extra, "wrong"

    if kind == "done":
        text = "★ " + step["message"]
        if mode == "play":
            total = count_compares(steps)
            text += f" You got {game['right']} / {total} matchups right! Best streak: {game['best']}."
        return text, "done"

    return step["message"], kind


def revealed_ids(steps, game):
    """
    In Play mode, an applicant's score is revealed only after they've been in a
    matchup the player answered. Returns a dict {applicant order id: True}.
    """
    revealed = {}
    for index in game["answers"]:
        step = steps[index]
        revealed[step["array"][step["i"]]["order"]] = True
        revealed[step["array"][step["j"]]["order"]] = True
    return revealed


def render_stage(steps, index, mode, game, nudge=False):
    """Build the retro game screen for one step."""
    if not steps:
        return ("<div class='stage'><div class='hud'><span>READY?</span></div>"
                "<div class='field empty'></div>"
                "<div class='dialog'>Enter your applicants and press START SORT to begin your quest!"
                "<span class='arrow'>▼</span></div></div>")

    step = steps[index]
    hidden = is_hidden_matchup(step, index, mode, game)
    revealed = revealed_ids(steps, game)

    cards = ""
    for position in range(len(step["array"])):
        applicant = step["array"][position]
        colour = bar_colour(step, position)
        in_matchup = step["kind"] == "compare" and (position == step["i"] or position == step["j"])
        classes = "card"
        if in_matchup:
            classes += " fighting"
        if step["kind"] == "merged" and step["low"] <= position < step["high"]:
            classes += " merged"

        if hidden and in_matchup:
            # Play mode: hide this applicant's score until the player guesses
            height = 120
            score_label = "???"
            bar_style = "background:repeating-linear-gradient(45deg,#ffd93b 0 8px,#e8b820 8px 16px);"
            stats = (f"<div class='stats'>GPA {applicant['gpa']:g}<br>"
                     f"HRS {applicant['hours']:g}<br>ESSAY {applicant['essay']:g}</div>")
        elif mode == "play" and step["kind"] != "done" and not revealed.get(applicant["order"], False):
            # Play mode: applicants who haven't battled yet keep their score secret
            height = 90
            score_label = "?"
            bar_style = f"background:{colour};opacity:0.55;"
            stats = ""
        else:
            height = max(10, int(applicant["score"] * 1.6))   # score out of 100 -> up to 160px
            score_label = f"{applicant['score']}"
            bar_style = f"background:{colour};"
            stats = ""

        cards += f"""
        <div class="{classes}">
            {stats}
            <div class="score">{score_label}</div>
            <div class="bar" style="height:{height}px;{bar_style}"></div>
            <div class="name">{applicant['name']}</div>
        </div>"""

    text, sfx = dialog_text(steps, index, mode, game)
    if nudge:
        text = "Make your pick first! Choose who you think has the higher score."
        sfx = "nope"

    hud = f"<span>STEP {index + 1}/{len(steps)}</span>"
    if mode == "play":
        hud += (f"<span>PTS {game['points']}</span><span>STREAK {game['streak']}</span>"
                f"<span>BEST {game['best']}</span>")

    legend = (f"<i style='background:{COLOURS['left']}'></i>LEFT "
              f"<i style='background:{COLOURS['right']}'></i>RIGHT "
              f"<i style='background:{COLOURS['compare']}'></i>MATCHUP "
              f"<i style='background:{COLOURS['merged']}'></i>MERGED "
              f"<i style='background:{COLOURS['idle']}'></i>WAITING")

    # data-sfx tells the browser-side script which 8-bit sound to play for this step
    return f"""
    <div class="stage" data-sfx="{sfx}" data-tick="{index}-{nudge}-{len(game['answers'])}">
        <div class="hud">{hud}</div>
        <div class="field"><div class="path">{cards}</div></div>
        <div class="legend">{legend}</div>
        <div class="dialog">{text}<span class="arrow">▼</span></div>
    </div>"""


def ranking_table(ranked, top_n):
    """Markdown table of the full ranking, with the shortlist marked."""
    rows = "| Rank | Name | GPA | Volunteer hrs | Essay | Final score | Shortlisted |\n"
    rows += "|---|---|---|---|---|---|---|\n"
    for rank in range(len(ranked)):
        a = ranked[rank]
        mark = "★" if rank < top_n else ""
        rows += (f"| {rank + 1} | {a['name']} | {a['gpa']:g} | {a['hours']:g} | "
                 f"{a['essay']:g} | **{a['score']}** | {mark} |\n")
    return rows


def explain_result(ranked, top_n, requested_n):
    """Plain-language explanation of the shortlist."""
    text = f"### 🏆 Hall of Fame: Top {top_n}\n"
    if requested_n > len(ranked):
        text += f"_You asked for {requested_n}, but there are only {len(ranked)} applicants, so everyone is shown._\n\n"

    for rank in range(top_n):
        a = ranked[rank]
        gpa_pts, essay_pts, hours_pts = score_parts(a["gpa"], a["hours"], a["essay"])
        text += (f"{rank + 1}. **{a['name']}** with **{a['score']}/100** "
                 f"(GPA {gpa_pts:.1f} + essay {essay_pts:.1f} + volunteering {hours_pts:.1f})\n")

    # Point out ties, since stability decides their order
    for rank in range(len(ranked) - 1):
        if ranked[rank]["score"] == ranked[rank + 1]["score"]:
            text += ("\n_Note: some applicants have the same score. Merge Sort is **stable**, "
                     "so tied applicants stay in the order they were entered._\n")
            break
    return text


# ---------------------------------------------------------------------------
# 5. Gradio event handlers
# ---------------------------------------------------------------------------

FIRST_NAMES = ["Aisha", "Ben", "Chloe", "Daniel", "Emma", "Farah", "Gabriel", "Hana", "Isaac",
               "Jia", "Kofi", "Leah", "Marco", "Nadia", "Omar", "Priya", "Quinn", "Raj",
               "Sofia", "Tom", "Uma", "Victor", "Wen", "Yusuf", "Zoe"]


def new_game():
    """Fresh Play-mode scoreboard."""
    return {"points": 0, "streak": 0, "best": 0, "right": 0, "answers": {}}


def mode_key(mode_label):
    """Turn the radio button label into 'watch' or 'play'."""
    return "play" if mode_label.startswith("🎮") else "watch"


def generate_applicants(count):
    """Create random applicant data so the app isn't tied to one example."""
    count = int(count)
    names = snapshot(FIRST_NAMES)
    random.shuffle(names)
    lines = []
    for k in range(count):
        gpa = round(random.uniform(2.0, 4.3), 2)
        hours = random.randint(0, 250)
        essay = random.randint(3, 10)
        lines.append(f"{names[k]}, {gpa}, {hours}, {essay}")
    return "\n".join(lines)


def screen(run, index, mode_label, game, nudge=False):
    """
    Everything that changes when the current step changes:
    stage HTML, the two guess buttons, and the results panels.
    """
    mode = mode_key(mode_label)
    steps = run["steps"]
    stage = render_stage(steps, index, mode, game, nudge)

    # Guess buttons are only active during an unanswered matchup in Play mode
    left_btn = gr.Button(value="◀ PICK LEFT", interactive=False)
    right_btn = gr.Button(value="PICK RIGHT ▶", interactive=False)
    if steps and is_hidden_matchup(steps[index], index, mode, game):
        step = steps[index]
        left_btn = gr.Button(value=f"◀ {step['array'][step['i']]['name']}", interactive=True)
        right_btn = gr.Button(value=f"{step['array'][step['j']]['name']} ▶", interactive=True)

    # In Play mode, keep the final ranking secret until the last step (no spoilers!)
    summary, table = "", ""
    if steps and (mode == "watch" or index == len(steps) - 1):
        ranked = steps[-1]["array"]
        summary = explain_result(ranked, run["top_n"], run["requested_n"])
        table = "### 📜 Full ranking\n" + ranking_table(ranked, run["top_n"])
    elif steps:
        summary = "### 🏆 Hall of Fame\n_Finish the quest to reveal the ranking!_"

    return stage, left_btn, right_btn, summary, table


def run_sort(raw_text, n_value, mode_label):
    """Validate input, run Merge Sort, and show the first step."""
    game = new_game()
    try:
        applicants = parse_applicants(raw_text)
        top_n = parse_top_n(n_value, len(applicants))
    except ValueError as error:
        run = {"steps": [], "top_n": 0, "requested_n": 0}
        stage = ("<div class='stage' data-sfx='nope'><div class='dialog error'>⚠ INPUT PROBLEM!<br>"
                 f"{error}<span class='arrow'>▼</span></div></div>")
        off_l = gr.Button(value="◀ PICK LEFT", interactive=False)
        off_r = gr.Button(value="PICK RIGHT ▶", interactive=False)
        return run, 0, game, stage, off_l, off_r, "", "", gr.Timer(active=False), "▶ AUTO-PLAY"

    ranked, steps = merge_sort(applicants)
    run = {"steps": steps, "top_n": top_n, "requested_n": int(n_value)}
    return (run, 0, game, *screen(run, 0, mode_label, game),
            gr.Timer(active=False), "▶ AUTO-PLAY")


def step_forward(run, index, mode_label, game):
    """Next button: in Play mode you must answer a matchup before moving on."""
    steps = run["steps"]
    if not steps:
        return (index, *screen(run, index, mode_label, game))
    if is_hidden_matchup(steps[index], index, mode_key(mode_label), game):
        return (index, *screen(run, index, mode_label, game, nudge=True))
    new_index = min(len(steps) - 1, index + 1)
    return (new_index, *screen(run, new_index, mode_label, game))


def step_back(run, index, mode_label, game):
    new_index = max(0, index - 1)
    return (new_index, *screen(run, new_index, mode_label, game))


def jump(run, index, mode_label, game, where):
    """First / Last buttons. In Play mode, Last skips the game (no points)."""
    steps = run["steps"]
    if not steps:
        return (0, *screen(run, 0, mode_label, game))
    new_index = 0 if where == "first" else len(steps) - 1
    return (new_index, *screen(run, new_index, mode_label, game))


def guess(run, index, mode_label, game, side):
    """Player picks 'left' or 'right' in a matchup."""
    steps = run["steps"]
    if not steps or not is_hidden_matchup(steps[index], index, mode_key(mode_label), game):
        return (game, *screen(run, index, mode_label, game))

    step = steps[index]
    left = step["array"][step["i"]]
    right = step["array"][step["j"]]

    # A tie counts as correct either way (the scores really are equal)
    correct = side == step["winner"] or left["score"] == right["score"]

    game = dict(game)
    game["answers"] = dict(game["answers"])
    if correct:
        game["answers"][index] = "correct"
        game["points"] += 10
        game["right"] += 1
        game["streak"] += 1
        game["best"] = max(game["best"], game["streak"])
    else:
        game["answers"][index] = "wrong"
        game["streak"] = 0
    return (game, *screen(run, index, mode_label, game))


def toggle_play(timer_on):
    """Start or pause auto-play."""
    if timer_on:
        return False, gr.Timer(active=False), "▶ AUTO-PLAY"
    return True, gr.Timer(active=True), "⏸ PAUSE"


def auto_tick(run, index, mode_label, game):
    """Called by the timer: advance one step, pausing on unanswered matchups and at the end."""
    steps = run["steps"]
    at_end = (not steps) or index >= len(steps) - 1
    waiting = bool(steps) and is_hidden_matchup(steps[index], index, mode_key(mode_label), game)
    if at_end:
        return (index, *screen(run, index, mode_label, game), False, gr.Timer(active=False), "▶ AUTO-PLAY")
    if waiting:
        return (index, *screen(run, index, mode_label, game), True, gr.Timer(active=True), "⏸ PAUSE")
    new_index = index + 1
    return (new_index, *screen(run, new_index, mode_label, game), True, gr.Timer(active=True), "⏸ PAUSE")


# ---------------------------------------------------------------------------
# 6. Styling (retro pixel-RPG look) and 8-bit sound effects
# ---------------------------------------------------------------------------

HEAD = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Press+Start+2P&family=VT323&display=swap" rel="stylesheet">
<script>
// --- 8-bit sound effects, generated in the browser (no audio files needed) ---
let audioCtx = null;
function beep(freq, start, length, type, volume) {
    const osc = audioCtx.createOscillator();
    const gain = audioCtx.createGain();
    osc.type = type || "square";
    osc.frequency.value = freq;
    gain.gain.setValueAtTime(volume || 0.06, audioCtx.currentTime + start);
    gain.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + start + length);
    osc.connect(gain).connect(audioCtx.destination);
    osc.start(audioCtx.currentTime + start);
    osc.stop(audioCtx.currentTime + start + length + 0.02);
}
const SOUNDS = {
    split:   () => { beep(520, 0, 0.06); beep(390, 0.07, 0.06); },
    compare: () => { beep(660, 0, 0.05); beep(660, 0.09, 0.05); },
    merged:  () => { beep(523, 0, 0.07); beep(659, 0.07, 0.07); beep(784, 0.14, 0.1); },
    correct: () => { beep(784, 0, 0.08); beep(1047, 0.09, 0.18); },
    wrong:   () => { beep(180, 0, 0.25, "sawtooth", 0.05); },
    nope:    () => { beep(220, 0, 0.08); beep(200, 0.1, 0.1); },
    done:    () => { [523, 659, 784, 1047, 784, 1047].forEach((f, k) => beep(f, k * 0.11, 0.12)); },
    start:   () => { beep(440, 0, 0.08); beep(880, 0.09, 0.1); },
};
function playSfx(name) {
    const toggle = document.querySelector("#sound-toggle input");
    if (toggle && !toggle.checked) return;
    if (!SOUNDS[name]) return;
    if (!audioCtx) audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    if (audioCtx.state === "suspended") audioCtx.resume();
    SOUNDS[name]();
}
// Play a sound whenever the game screen changes to a new step
let lastTick = "";
new MutationObserver(() => {
    const stage = document.querySelector("#stage .stage");
    if (!stage) return;
    const tick = stage.dataset.tick + stage.dataset.sfx;
    if (tick === lastTick) return;
    lastTick = tick;
    playSfx(stage.dataset.sfx);
}).observe(document.documentElement, { childList: true, subtree: true });
</script>
"""

CSS = """
:root, .dark {
    --pixel-dark: #2b2238;
    --grass-1: #5cc48c; --grass-2: #4fb67f;
    --sand: #f2d57e; --sand-dark: #d9b45a;
    --water: #6cb8ee; --cream: #fbf7ea;
    --body-text-color: #2b2238;
    --block-label-text-color: #2b2238;
    --input-background-fill: #fbf7ea;
    --block-background-fill: #fbf7ea;
    --background-fill-primary: #fbf7ea;
}
body, .gradio-container {
    background: repeating-linear-gradient(135deg, var(--grass-1) 0 10px, var(--grass-2) 10px 20px) !important;
}
.gradio-container { font-family: 'VT323', monospace !important; font-size: 20px !important; }
.gradio-container h1, .gradio-container h2, .gradio-container h3 {
    font-family: 'Press Start 2P', monospace !important; line-height: 1.6 !important; color: var(--pixel-dark) !important;
}
.gradio-container h1 { font-size: 22px !important; }
.gradio-container h2 { font-size: 15px !important; }
.gradio-container h3 { font-size: 13px !important; }
.gradio-container textarea, .gradio-container input {
    font-family: 'VT323', monospace !important; font-size: 20px !important; color: var(--pixel-dark) !important;
}

/* Menu-style panels: cream box with a thick pixel border */
.panel {
    background: var(--cream) !important; border: 4px solid var(--pixel-dark) !important;
    border-radius: 6px !important; box-shadow: 6px 6px 0 rgba(43,34,56,0.35) !important; padding: 14px !important;
}

/* Chunky pixel buttons */
.gradio-container button {
    font-family: 'Press Start 2P', monospace !important; font-size: 11px !important;
    border: 4px solid var(--pixel-dark) !important; border-radius: 4px !important;
    box-shadow: 0 5px 0 var(--pixel-dark) !important; background: var(--cream) !important;
    color: var(--pixel-dark) !important; transition: transform 0.05s;
}
.gradio-container button:active { transform: translateY(4px); box-shadow: 0 1px 0 var(--pixel-dark) !important; }
.gradio-container button.primary, #start-btn { background: #f25c54 !important; color: white !important; }
#pick-left button, #pick-left, #pick-right { background: var(--sand) !important; }
.gradio-container button:disabled { opacity: 0.45; }

/* The game screen */
.stage { border: 5px solid var(--pixel-dark); border-radius: 8px; overflow: hidden;
         box-shadow: 8px 8px 0 rgba(43,34,56,0.35); background: var(--grass-1); }
.hud { display: flex; gap: 24px; flex-wrap: wrap; background: var(--pixel-dark);
       padding: 10px 14px; min-height: 16px; }
.hud span { color: #ffd93b !important; font-family: 'Press Start 2P', monospace !important; font-size: 11px !important; }
.field { background: repeating-linear-gradient(135deg, var(--grass-1) 0 8px, var(--grass-2) 8px 16px);
         padding: 22px 14px 10px; min-height: 290px; display: flex; align-items: flex-end; overflow-x: auto; }
.field.empty { min-height: 200px; }
.path { flex: 1; display: flex; align-items: flex-end; justify-content: center; gap: 10px; padding: 12px 14px 8px;
        min-width: min-content; background: var(--sand); border: 4px solid var(--sand-dark); border-radius: 6px; }
.card { display: flex; flex-direction: column; align-items: center; justify-content: flex-end; width: 84px;
        transition: transform 0.25s; }
.card .bar { width: 52px; border: 4px solid var(--pixel-dark); border-bottom: none;
             box-shadow: inset -6px 0 0 rgba(0,0,0,0.15), inset 6px 0 0 rgba(255,255,255,0.25);
             transition: height 0.35s steps(6), background 0.2s; }
.card .score { font-family: 'Press Start 2P', monospace; font-size: 9px; color: var(--pixel-dark); margin-bottom: 4px; }
.card .name { font-family: 'Press Start 2P', monospace; font-size: 8px; color: white; background: var(--pixel-dark);
              padding: 4px 3px; width: 100%; text-align: center; word-break: break-word; }
.card .stats { font-family: 'VT323', monospace; font-size: 16px; line-height: 1.05; background: white;
               border: 3px solid var(--pixel-dark); padding: 3px 4px; margin-bottom: 6px; color: var(--pixel-dark); }
.card.fighting { animation: hop 0.5s steps(2) infinite; }
.card.merged .bar { animation: glow 0.6s steps(3) 1; }
@keyframes hop { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-8px); } }
@keyframes glow { 0% { filter: brightness(1.6); } 100% { filter: brightness(1); } }
.legend { background: var(--pixel-dark); color: white; font-family: 'Press Start 2P', monospace; font-size: 8px;
          padding: 8px 14px; display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
.legend i { display: inline-block; width: 12px; height: 12px; border: 2px solid white; margin-left: 8px; }
.dialog { position: relative; background: white; color: var(--pixel-dark); margin: 12px; padding: 16px 40px 16px 18px;
          border: 5px solid var(--pixel-dark); border-radius: 8px; box-shadow: inset 0 0 0 4px var(--water);
          font-family: 'Press Start 2P', monospace; font-size: 12px; line-height: 2; min-height: 64px; }
.dialog.error { box-shadow: inset 0 0 0 4px #f25c54; }
.dialog .arrow { position: absolute; right: 14px; bottom: 8px; color: #f25c54; animation: blink 0.8s steps(1) infinite; }
@keyframes blink { 50% { opacity: 0; } }

.gradio-container ol, .gradio-container ul { padding-left: 2.2em !important; }

/* Results table */
.gradio-container table { font-family: 'VT323', monospace !important; font-size: 19px !important; }
.gradio-container th { background: var(--pixel-dark) !important; color: #ffd93b !important; }
"""

# ---------------------------------------------------------------------------
# 7. Gradio layout
# ---------------------------------------------------------------------------

SAMPLE_DATA = """Aisha, 3.9, 120, 8
Ben, 3.2, 40, 9
Chloe, 4.1, 10, 6
Daniel, 3.5, 200, 7
Emma, 3.9, 120, 8
Farah, 2.8, 250, 10"""

TITLE = "# 🎓 SCHOLARSHIP QUEST\n## Merge Sort Edition"

INSTRUCTIONS = f"""
### 📖 HOW TO PLAY
1. Enter one applicant per line as `name, GPA, volunteer_hours, essay_score`, or press **RANDOM PARTY**.
2. Choose how many applicants make the shortlist (**N**), and pick a mode.
3. Press **START SORT**.
   - **👀 Watch**: use NEXT / BACK or AUTO-PLAY to see every step.
   - **🎮 Play**: at every ⚔ matchup, the scores are hidden. Read the stats and guess who scores higher! +10 pts per correct guess.

**Final score (out of 100)** = 50% GPA (out of {MAX_GPA}) + 30% essay (out of {MAX_ESSAY}) + 20% volunteer hours (capped at {HOURS_CAP}).

**How Merge Sort works:** it keeps **splitting** the line-up in half until each group has one applicant,
then **merges** groups back together. Each merge is a series of matchups between the front applicant
of each half; the higher score moves into the merged line first.
"""

with gr.Blocks(title="Scholarship Quest - Merge Sort") as demo:
    run_state = gr.State({"steps": [], "top_n": 0, "requested_n": 0})   # recorded sort
    index_state = gr.State(0)          # which step is on screen
    game_state = gr.State(new_game())  # Play-mode scoreboard
    playing_state = gr.State(False)    # is auto-play running?
    timer = gr.Timer(0.8, active=False)

    with gr.Column(elem_classes="panel"):
        gr.Markdown(TITLE)
        gr.Markdown(INSTRUCTIONS)

    with gr.Row():
        with gr.Column(scale=2, elem_classes="panel"):
            data_box = gr.Textbox(label="Applicants (name, GPA, volunteer_hours, essay_score)",
                                  value=SAMPLE_DATA, lines=8)
        with gr.Column(scale=1, elem_classes="panel"):
            count_slider = gr.Slider(2, 15, value=8, step=1, label="Random party size")
            generate_btn = gr.Button("🎲 RANDOM PARTY")
            n_box = gr.Number(label="Shortlist size (N)", value=3, precision=0)
            mode_radio = gr.Radio(["👀 Watch", "🎮 Play"], value="👀 Watch", label="Mode")
            run_btn = gr.Button("▶ START SORT", variant="primary", elem_id="start-btn")

    stage_view = gr.HTML(render_stage([], 0, "watch", new_game()), elem_id="stage")

    with gr.Row():
        pick_left = gr.Button("◀ PICK LEFT", interactive=False, elem_id="pick-left")
        pick_right = gr.Button("PICK RIGHT ▶", interactive=False, elem_id="pick-right")

    with gr.Row():
        first_btn = gr.Button("⏮ FIRST")
        prev_btn = gr.Button("◀ BACK")
        next_btn = gr.Button("NEXT ▶")
        last_btn = gr.Button("LAST ⏭")
    with gr.Row(elem_classes="panel"):
        play_btn = gr.Button("▶ AUTO-PLAY")
        speed = gr.Slider(0.2, 2.0, value=0.8, step=0.1, label="Auto-play seconds per step")
        sound = gr.Checkbox(value=True, label="🔊 8-bit sound", elem_id="sound-toggle")

    summary_box = gr.Markdown(elem_classes="panel")
    table_box = gr.Markdown(elem_classes="panel")

    # --- Wire the controls to the handlers ---
    view_outputs = [stage_view, pick_left, pick_right, summary_box, table_box]
    nav_inputs = [run_state, index_state, mode_radio, game_state]

    generate_btn.click(generate_applicants, inputs=count_slider, outputs=data_box)
    run_btn.click(run_sort, inputs=[data_box, n_box, mode_radio],
                  outputs=[run_state, index_state, game_state, *view_outputs, timer, play_btn])
    next_btn.click(step_forward, inputs=nav_inputs, outputs=[index_state, *view_outputs])
    prev_btn.click(step_back, inputs=nav_inputs, outputs=[index_state, *view_outputs])
    first_btn.click(lambda r, i, m, g: jump(r, i, m, g, "first"), inputs=nav_inputs,
                    outputs=[index_state, *view_outputs])
    last_btn.click(lambda r, i, m, g: jump(r, i, m, g, "last"), inputs=nav_inputs,
                   outputs=[index_state, *view_outputs])
    pick_left.click(lambda r, i, m, g: guess(r, i, m, g, "left"), inputs=nav_inputs,
                    outputs=[game_state, *view_outputs])
    pick_right.click(lambda r, i, m, g: guess(r, i, m, g, "right"), inputs=nav_inputs,
                     outputs=[game_state, *view_outputs])
    mode_radio.change(lambda r, i, m, g: screen(r, i, m, g), inputs=nav_inputs, outputs=view_outputs)

    play_btn.click(toggle_play, inputs=playing_state, outputs=[playing_state, timer, play_btn])
    speed.change(lambda s: gr.Timer(value=s), inputs=speed, outputs=timer)
    timer.tick(auto_tick, inputs=nav_inputs,
               outputs=[index_state, *view_outputs, playing_state, timer, play_btn])


if __name__ == "__main__":
    # Render provides the port in the PORT environment variable; 7860 is Gradio's local default
    demo.launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 7860)),
                css=CSS, head=HEAD)
