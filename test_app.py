"""
Tests for app.py. Run with:  python test_app.py
sorted() is used here ONLY to check that our own Merge Sort gives the right answer.
"""

import random
from app import parse_applicants, parse_top_n, merge_sort, final_score

passed = 0
failed = 0


def check(name, condition):
    global passed, failed
    if condition:
        passed += 1
        print(f"PASS  {name}")
    else:
        failed += 1
        print(f"FAIL  {name}")


def expect_error(name, func, *args):
    try:
        func(*args)
        check(name + " (should have raised an error)", False)
    except ValueError as error:
        check(f"{name} -> '{error}'", True)


def scores(applicants):
    return [a["score"] for a in applicants]


# --- Typical case ---
apps = parse_applicants("Aisha, 3.9, 120, 8\nBen, 3.2, 40, 9\nChloe, 4.1, 10, 6")
ranked, steps = merge_sort(apps)
check("Typical list is ranked highest to lowest", scores(ranked) == sorted(scores(apps), reverse=True))
check("Input list is not modified", [a["name"] for a in apps] == ["Aisha", "Ben", "Chloe"])

# --- Edge cases for sorting ---
one = parse_applicants("Solo, 3.0, 50, 5")
check("Single applicant", len(merge_sort(one)[0]) == 1)

desc = parse_applicants("A, 4.3, 200, 10\nB, 3.5, 100, 7\nC, 2.0, 0, 1")
check("Already sorted stays the same", [a["name"] for a in merge_sort(desc)[0]] == ["A", "B", "C"])

asc = parse_applicants("C, 2.0, 0, 1\nB, 3.5, 100, 7\nA, 4.3, 200, 10")
check("Reverse sorted is fully reversed", [a["name"] for a in merge_sort(asc)[0]] == ["A", "B", "C"])

ties = parse_applicants("First, 3.0, 50, 5\nSecond, 3.0, 50, 5\nTop, 4.0, 100, 9\nThird, 3.0, 50, 5")
check("Ties keep input order (stable)",
      [a["name"] for a in merge_sort(ties)[0]] == ["Top", "First", "Second", "Third"])

check("Volunteer hours above 200 are capped", final_score(3.0, 500, 5) == final_score(3.0, 200, 5))
check("Perfect applicant scores 100", final_score(4.3, 200, 10) == 100)

# --- Random lists compared against Python's sorted() ---
all_match = True
for trial in range(200):
    size = random.randint(1, 30)
    lines = [f"P{k}, {round(random.uniform(0, 4.3), 2)}, {random.randint(0, 300)}, {random.randint(0, 10)}"
             for k in range(size)]
    data = parse_applicants("\n".join(lines))
    ours = merge_sort(data)[0]
    expected = sorted(data, key=lambda a: a["score"], reverse=True)   # stable, like ours
    if [a["name"] for a in ours] != [a["name"] for a in expected]:
        all_match = False
check("200 random lists match Python's sorted()", all_match)

# --- Wrong input ---
expect_error("Empty input", parse_applicants, "")
expect_error("Wrong number of fields", parse_applicants, "Alice, 3.5, 20")
expect_error("Non-numeric GPA", parse_applicants, "Alice, abc, 20, 8")
expect_error("GPA too high", parse_applicants, "Alice, 5.0, 20, 8")
expect_error("Essay too high", parse_applicants, "Alice, 3.5, 20, 11")
expect_error("Negative hours", parse_applicants, "Alice, 3.5, -5, 8")
expect_error("Missing name", parse_applicants, ", 3.5, 20, 8")
expect_error("Too many applicants", parse_applicants, "\n".join(f"P{k}, 3, 3, 3" for k in range(31)))
expect_error("N = 0", parse_top_n, 0, 5)
expect_error("N not whole", parse_top_n, 2.5, 5)
check("N bigger than list shows everyone", parse_top_n(10, 4) == 4)

print(f"\n{passed} passed, {failed} failed")
