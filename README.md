# Scholarship Quest — Merge Sort Visualizer

## Chosen Problem
A scholarship committee has a list of applicants, each with a GPA, number of volunteer hours, and an essay score. This app calculates one **final score** per applicant, ranks every applicant from highest to lowest using **Merge Sort**, and shows the **top N** shortlist. Each step of the sort is animated so that anyone can follow along and understand the sorting algorithm. 

## Chosen Algorithm: Merge Sort
**Why it fits:**
- **Stable:** applicants with the same final score keep their original order such as order of application. This gives a fair, predictable tie-break.
- **Predictable speed:** the time complexity will always be O(n log n), regardless of whether the list is already sorted or reverse sorted.
- **Easy to visualize:** the "split into halves, then merge back in order" pattern maps clearly onto a step-by-step display.

**Preconditions / assumptions:**
- Merge Sort does not need **pre-sorted input**. Any order will work.
- Every applicant must have valid numbers in range. This will be checked before sorting; see Input Validation.
- Sorting uses only the final score. Ties are kept in input order, maintaining stability.

**What the user sees during the simulation:**
- 🟦 / 🟧 **Split:** the current section is divided into a left half (blue) and right half (orange).
- 🟨 **Matchup (compare):** the two applicants (one from each half) being compared bounce in yellow.
- 🟩 **Merged:** the new sorted section flashes green after a merge finishes.
- ⬜ **Waiting:** grey applicants aren't involved in the current step.
- A dialog box explains every step in plain language; a HUD shows the step counter.
- Controls: First / Back / Next / Last, an **Auto-play** with a speed slider, and sound effects.

**There are two modes:**
- **Watch mode:** step through or autoplay the whole sort with all scores visible.
- **Play mode:** at every matchup, the two scores are hidden and only the stats (GPA, hours, essay) are shown. The player guesses which applicant has the higher final score, earning +10 points per correct guess and building a streak. Scores are revealed only after an applicant has been in a matchup, and the final ranking stays hidden until the end. This turns every comparison Merge Sort makes into a question, so the player learns both the scoring formula and the merge step. This adds a 'game' element which can provide entertainment to users.

## Final Score Formula
Each factor is scaled to 0–1, then weighted:

```
final_score = 100 × ( 0.50 × (GPA / 4.3)
                    + 0.30 × (essay_score / 10)
                    + 0.20 × (min(volunteer_hours, 200) / 200) )
```

| Factor | Range | Weight | Reason                                                                                                |
|---|---|---|-------------------------------------------------------------------------------------------------------|
| GPA | 0.0 – 4.3 | 50% | Academic merit is the main scholarship criterion (Queen's uses a 4.3 scale).                          |
| Essay score | 0 – 10 | 30% | Captures interests and character traits that grades don't show.                                       |
| Volunteer hours | 0+ (capped at 200) | 20% | Rewards community involvement. The cap stops one large number from outweighing the other factors. |

Final scores range from 0 to 100 and are rounded to 2 decimals for display.

## Demo
**Watch mode** (sort in progress):

![Watch mode](screenshots/watch-mode.png)

**Play mode** (matchup):

![Play mode](screenshots/play-mode.png)

**Play mode result:**

![Play mode result](screenshots/play-mode-result.png)

**Final ranking:**

![Final ranking](screenshots/final-ranking.png)

**Error message** (invalid input):

![Error message](screenshots/error.png)

**Demo video:**

[![Demo video](https://img.youtube.com/vi/zz0oqd1qhOk/0.jpg)](https://youtu.be/zz0oqd1qhOk)

## Problem Breakdown & Computational Thinking

### Decomposition
1. Read the applicant list (inputted, or randomly generated).
2. Validate each row (correct number of fields, numeric values, values in range).
3. Calculate each applicant's final score.
4. Merge sort the applicants by final score (highest first), recording every split, compare, and merge as a step.
5. Display the steps one at a time in the GUI.
6. Display the full ranking and the top N shortlist, with an explanation of the result.

### Pattern Recognition
- The same **split** step repeats on each half until every sublist has 1 applicant. This is because a list of 1 is already sorted.
- The same **merge** step repeats at every level. Each half is already sorted, so the highest score in each half is always at the front. The algorithm compares those two front applicants and moves the higher score into the merged list. It keeps doing this until one half runs out, then adds the remaining applicants from the other half (as they're already in order).

### Abstraction
- **What is shown to the user:** applicant names and final scores, which sublist is being split, which two applicants are being compared, the merged result, and the final ranking.

- **What is hidden from the user:** list indexes, the recursion call stack, memory copies, and the raw calculations. The formula used is explained once in the UI instead of at every step.

### Algorithm Design
- **Input (GUI):** a textbox where each line is `name, GPA, volunteer_hours, essay_score`, a "Generate random applicants" button, and a number box for **N**.
- **Process:** validate → calculate scores → Merge Sort with step recording.
- **Output (GUI):** a step viewer (Back / Next / Autoplay), the full ranking table, the top N shortlist, and a plain-language summary (e.g. "The top 3 applicants are…").
- No data files are needed: applicants and their info are typed in or randomly generated with the Random Party button

**Data types:** each applicant is a dictionary `{"name": str, "gpa": float, "hours": float, "essay": float, "score": float}`. The applicant list is a Python `list` of these dictionaries. Each recorded step is a dictionary describing the action and a snapshot of the sublists.

### Flowchart
```mermaid
flowchart TD
    A[User enters applicants or clicks Generate] --> B[User sets Top N and clicks Sort]
    B --> C{Input valid?}
    C -- No --> D[Show helpful error message] --> A
    C -- Yes --> E[Calculate final score for each applicant]
    E --> F[Merge Sort: split list into halves]
    F --> G{Sublist size is 1?}
    G -- No --> F
    G -- Yes --> H[Merge: compare front of left and right halves]
    H --> I[Move higher score into result, record step]
    I --> J{Both halves empty?}
    J -- No --> H
    J -- Yes --> K{Whole list merged?}
    K -- No --> H
    K -- Yes --> L[Show step-by-step simulation]
    L --> M[Show full ranking + Top N + explanation]
```

## Steps to Run locally
```bash
git clone https://github.com/kelinchengg/scholarship-merge-sort.git
cd scholarship-merge-sort
pip install -r requirements.txt
python app.py
```
Then open the local URL printed in the terminal (usually http://127.0.0.1:7860).

## Render Link

https://scholarship-quest.onrender.com/

Note: this uses Render's free tier; the app may a little bit to wake up

## Testing
| # | Test case | Input | Expected Output                     | Actual Output                                                                                    | Pass? |
|---|---|---|-------------------------------------|--------------------------------------------------------------------------------------------------|---|
| 1 | Typical list | 6 mixed applicants | Ranked highest → lowest score       | Ranked Farah 82.56, Daniel 81.7, Aisha 81.35, Emma 81.35, Ben 68.21, Chloe 66.67                 | ✅ |
| 2 | Empty input | (blank) | Error message                       | "Please enter at least one applicant, or click 'Generate random applicants'."                    | ✅ |
| 3 | Single applicant | 1 row | Ranked list of 1, no crash          | Returned list of 1, no crash                                                                     | ✅ |
| 4 | Already sorted | Scores high → low | Same order returned                 | Order unchanged (A, B, C)                                                                        | ✅ |
| 5 | Reverse sorted | Scores low → high | Fully reversed                      | Reversed to A, B, C                                                                              | ✅ |
| 6 | Tied scores | 3 applicants with identical scores | Ties keep input order (stable)      | First, Second, Third stayed in input order                                                       | ✅ |
| 7 | Non-numeric value | `Alice, abc, 20, 8` | Error naming the line and field     | "Line 1: GPA must be a number, but got 'abc'."                                                   | ✅ |
| 8 | Out of range | GPA 5.0 / essay 11 | Error explaining the valid range    | "Line 1: GPA must be between 0 and 4.3, but got 5.0." / "…essay score must be between 0 and 10…" | ✅ |
| 9 | Wrong field count | `Alice, 3.5, 20` | Error: expected 4 fields            | "Line 1: expected 4 values … but found 3"                                                        | ✅ |
| 10 | N larger than list | N = 10, 4 applicants | Shows all 4, no crash               | Shortlisted all 4                                                                                | ✅ |
| 11 | N = 0 | N = 0 | Error: N must be at least 1         | "N must be at least 1."                                                                          | ✅ |
| 12 | Matches Python's sort | 200 random lists | Same as `sorted(..., reverse=True)` | All 200 matched                                                                                  | ✅ |

All tests are automated in `test_app.py`. The function `sorted()` is used only there in order to test the output and correctness of my Merge sort algorithm.    

![Test results](screenshots/tests.png)

## Author & AI Acknowledgment
- **Author:** _Kelin Cheng_
- **AI use:** _I used Claude (Anthropic) throughout this project. Level 4 AI was utilized; AI generated the code for both the algorithm and problem-solving sections (scoring, input validation) and the visual and game sections (retro display, styling and sound effects, and Gradio layout). It also aided me in creating the automated tests in `test_app.py` and the first draft of this README. Ultimately, I chose the scholarship shortlist problem and merge sort, came up with the scoring weightings, and directed the gamification and retro visual style. I set up the GitHub repository and Render deployment, ran and tested the app, and reviewed and edited the code and README. I am fully responsible for the accuracy and integrity of the submitted work._
- **Sources:** 
  - _Claude (Anthropic): AI assistance, as described above_
  - _[Gradio documentation](https://www.gradio.app/docs): GUI library_
  - _[Google Fonts](https://fonts.google.com/): "Press Start 2P" and "VT323" pixel fonts_
  - _CISC 121 lecture notes on Merge Sort (Queen's University, Fall 2026)_
  - _[Render](https://render.com/): app hosting_
  - _Visual style inspired by retro handheld RPG games_
