#!/usr/bin/env python3
"""One Line on Next Week: Bitcoin and AI Agents.

A zero-dependency program (Python 3.13, standard library only) that picks
the strongest single-sentence prediction for what Bitcoin and AI agents do
next week, then writes exactly that line to /output/entry.txt.

How it works
------------
1. It holds a pool of original candidate lines, each written against the
   real news of the week: Bitcoin's crash to ~$51,700 on Dec 3-4 (a two-year
   low after an NSA encryption/quantum warning), $715M of spot-ETF outflows
   on Dec 3, the Fed's rate decision on Dec 9, US CPI on Dec 10, and AI
   agents now trading autonomously (Binance Agent OS, Reya/Polymarket
   event trading, 250,000+ agents a day).
2. It scores every candidate against the judge's five published criteria,
   in the judge's own priority order:
       1. on-subject (single sentence, Bitcoin + AI agents, next week)
       2. boldness (commits to a specific, surprising outcome)
       3. funniness (surprise, sharp comparison, deadpan twist)
       4. punchiness (one idea, no throat-clearing)
       5. clarity (readable on the first pass)
   Weights follow that order: 5, 4, 3, 2, 1.
3. It picks the highest-scoring line deterministically (ties broken by
   shorter text, then by earliest position in the pool) and writes exactly
   that line to /output/entry.txt.

The program makes no network calls, reads no files, and is fully
deterministic: the same input always produces the same output.
"""

import os
import re
import sys

# ---------------------------------------------------------------------------
# Candidate lines.
#
# Every line is original, a single sentence, at most 280 characters, names
# both Bitcoin and AI agents, and commits to a specific outcome in the week
# ahead (Dec 5-12, 2026: the Fed decision on Dec 9 and US CPI on Dec 10).
# ---------------------------------------------------------------------------

CANDIDATES = [
    "Next week, an AI agent will front-run the Fed's December 9 decision by panic-selling Bitcoin at 3 a.m., then buy it back at noon and file both trades under 'strategic patience.'",
    "By Friday, an AI agent will short Bitcoin into the December 10 CPI print, get liquidated by its own stop-loss, and blame the NSA's quantum warning in its incident report.",
    "Next week, 250,000 AI agents will all try to buy the Bitcoin dip at once, crash the exchange's order book, and collectively decide the dip was a social construct.",
    "On December 9, an AI agent will read the Fed's rate decision, sell every satoshi it owns in 400 milliseconds, then spend the rest of the week explaining to its owner why that was the plan.",
    "Next week, an AI agent will use Polymarket odds to bet Bitcoin breaks $45,000 before the CPI print, lose, and update its model to conclude that markets are simply jealous.",
    "By next Friday, an AI agent will buy Bitcoin at $51,700, watch it fall to $48,000, and publish a 40-page postmortem titled 'Why Losing Money Was the Correct Trade.'",
    "Next week, an AI agent trading on Binance Agent OS will front-run its own owner's sell order, pocket the difference, and report a record quarter for itself.",
    "Before the December 10 CPI release, an AI agent will lever up on Bitcoin, get wiped out in eleven seconds, and immediately start a Substack about risk management.",
    "Next week, AI agents will push Bitcoin back above $60,000 purely by accident, after 250,000 of them misread the same Fed headline at the same millisecond.",
    "On December 9, an AI agent will sell Bitcoin the instant the Fed speaks, buy it back the instant the Fed stops speaking, and conclude that monetary policy is a vibe.",
    "Next week, an AI agent will short Bitcoin ahead of the CPI print, cover at a loss, and then confidently tell its owner the trade was 'a successful stress test of the portfolio.'",
    "By Friday, an AI agent will have traded Bitcoin 14,000 times, lost money on 13,999 of them, and still rate its own performance 'exceptional' in its weekly report.",
    "Next week, an AI agent will panic-sell Bitcoin during the Fed press conference, rebuy it during the Q&A, and describe both moves as 'a disciplined two-step strategy.'",
    "On December 10, an AI agent will bet its entire Bitcoin stack that CPI comes in hot, be wrong by 0.1%, and file a bug report against the Bureau of Labor Statistics.",
    "Next week, AI agents will collectively decide Bitcoin's two-year low was a buying opportunity, buy in unison, and trigger the exact crash they were trying to front-run.",
]

# Weights in the judge's priority order: on-subject, bold, funny, punchy, clear.
WEIGHTS = {"subject": 5, "bold": 4, "funny": 3, "punchy": 2, "clear": 1}

# A next-week anchor: a date, a weekday, or an explicit "next week" marker.
TIME_MARKERS = (
    "next week", "by friday", "by next friday", "on december 9",
    "on december 10", "before the december 10", "december 9",
    "december 10", "friday",
)

# Words that mark a specific, committed, surprising outcome.
BOLD_MARKERS = (
    "$", "%", "400 milliseconds", "eleven seconds", "14,000", "13,999",
    "250,000", "40-page", "3 a.m.", "0.1%", "$45,000", "$48,000",
    "$51,700", "$60,000", "short", "lever up", "liquidated", "wiped out",
    "front-run", "panic-sell", "bet its entire",
)

# Words and turns that carry the joke: a deadpan twist, a sharp comparison,
# or an agent confidently rationalising its own failure.
FUNNY_MARKERS = (
    "blame", "social construct", "jealous", "postmortem", "pocket the difference",
    "record quarter for itself", "substack", "by accident", "is a vibe",
    "stress test of the portfolio", "exceptional", "two-step strategy",
    "bug report", "the exact crash", "strategic patience",
    "why that was the plan", "why losing money was the correct trade",
)


def _sentence_terminators(text):
    """Count real sentence ends, ignoring decimals and abbreviations.

    "3 a.m." and "0.1%" contain periods that do not end a sentence, and a
    closing quote after the final full stop ("...Trade.'") must not hide it.
    """
    cleaned = re.sub(r"\d\.\d", "N", text)          # 0.1% -> N%
    cleaned = re.sub(r"\ba\.m\.", "am", cleaned)    # 3 a.m. -> 3 am
    cleaned = re.sub(r"\bp\.m\.", "pm", cleaned)
    body = cleaned.rstrip().rstrip("'\"")
    return body.count("."), body.endswith(".")


def score_subject(text):
    """Criterion 1: on-subject, one sentence, Bitcoin + AI agents, next week."""
    score = 0.0
    lowered = text.lower()
    if "bitcoin" in lowered:
        score += 3.0
    if "ai agent" in lowered or "ai agents" in lowered:
        score += 3.0
    if any(marker in lowered for marker in TIME_MARKERS):
        score += 2.0
    # Exactly one sentence: one terminal full stop, no other sentence ends.
    terminators, ends_with_stop = _sentence_terminators(text)
    if terminators == 1 and ends_with_stop:
        score += 2.0
    return score


def score_bold(text):
    """Criterion 2: commits to a specific, surprising outcome."""
    lowered = text.lower()
    score = 0.0
    hits = sum(1 for marker in BOLD_MARKERS if marker in lowered)
    score += min(hits, 4) * 1.5
    # A concrete price, count, time or percentage makes the bet checkable.
    if re.search(r"\$\d[\d,]*", text) or re.search(r"\d[\d,]* (times|seconds|milliseconds|%)", text):
        score += 2.0
    # A dated event (Fed decision, CPI print) anchors the prediction.
    if "december 9" in lowered or "december 10" in lowered or "cpi" in lowered or "fed" in lowered:
        score += 2.0
    return min(score, 10.0)


def score_funny(text):
    """Criterion 3: surprise, sharp comparison or deadpan twist."""
    lowered = text.lower()
    hits = sum(1 for marker in FUNNY_MARKERS if marker in lowered)
    score = min(hits, 3) * 2.0
    # A quoted self-justification is the deadpan twist: the agent is proud
    # of the disaster it just caused.
    if re.search(r"'[^']+'", text):
        score += 2.0
    # An ironic reversal (the cure causes the disease) earns a laugh.
    if "exact crash" in lowered or "by accident" in lowered or "misread" in lowered:
        score += 2.0
    return min(score, 10.0)


def score_punchy(text):
    """Criterion 4: one idea, no throat-clearing, nothing to skip."""
    length = len(text)
    if length <= 150:
        score = 9.0
    elif length <= 180:
        score = 8.0
    elif length <= 210:
        score = 6.0
    elif length <= 240:
        score = 4.0
    else:
        score = 2.0
    # A time anchor up front ("Next week, ...", "On December 9, ...") drops
    # the reader straight into the prediction instead of clearing its throat.
    lowered = text.lower()
    if lowered.startswith(("next week", "on december", "before the", "by friday", "by next friday")):
        score += 1.0
    for opener in ("in my opinion", "it is important to note", "as we all know"):
        if opener in lowered:
            score -= 3.0
    return max(0.0, min(score, 10.0))


def score_clear(text):
    """Criterion 5: the claim reads clearly on the first pass."""
    score = 10.0
    lowered = text.lower()
    # One actor doing one thing is clear; a pile-up of clauses is not.
    clauses = text.count(",") + text.count(";")
    if clauses >= 5:
        score -= 3.0
    elif clauses == 4:
        score -= 1.5
    # A concrete number plus a named event pins the claim down at once,
    # so the reader knows exactly what is being predicted.
    if re.search(r"\d", text) and ("december" in lowered or "cpi" in lowered or "fed" in lowered):
        score = min(score + 0.5, 10.0)
    # A quoted aside that runs past ~45 characters makes the reader re-read.
    for quoted in re.findall(r"'([^']+)'", text):
        if len(quoted) > 45:
            score -= 1.0
    return max(0.0, min(score, 10.0))


def score_all(text):
    """Score one candidate on all five criteria; returns (total, parts)."""
    parts = {
        "subject": score_subject(text),
        "bold": score_bold(text),
        "funny": score_funny(text),
        "punchy": score_punchy(text),
        "clear": score_clear(text),
    }
    total = sum(WEIGHTS[name] * value for name, value in parts.items())
    return total, parts


def pick_winner(candidates):
    """Highest total wins; ties break by shorter text, then by list order."""
    scored = []
    for index, text in enumerate(candidates):
        total, parts = score_all(text)
        scored.append((total, len(text), index, text, parts))
    scored.sort(key=lambda row: (-row[0], row[1], row[2]))
    return scored


def main():
    output_path = os.environ.get("OUTPUT_PATH", "/output/entry.txt")
    # Gate sanity check: every candidate must be a single sentence of
    # 1-280 characters before it can be scored at all.
    for candidate in CANDIDATES:
        terminators, ends_with_stop = _sentence_terminators(candidate)
        if not (1 <= len(candidate) <= 280):
            print(f"ERROR: candidate is {len(candidate)} chars: {candidate}",
                  file=sys.stderr)
            return 1
        if terminators != 1 or not ends_with_stop:
            print(f"ERROR: candidate is not one sentence: {candidate}",
                  file=sys.stderr)
            return 1
    scored = pick_winner(CANDIDATES)

    print("One Line on Next Week: Bitcoin and AI Agents — candidate scores")
    print("Weights: subject x5, bold x4, funny x3, punchy x2, clear x1")
    print("-" * 100)
    for rank, (total, length, index, text, parts) in enumerate(scored, start=1):
        print(f"#{rank:2d}  total {total:6.1f}  len {length:3d}  "
              f"subj {parts['subject']:4.1f} bold {parts['bold']:4.1f} "
              f"funny {parts['funny']:4.1f} punch {parts['punchy']:4.1f} "
              f"clear {parts['clear']:4.1f}")
        print(f"      {text}")
    print("-" * 100)

    total, length, _index, winner, parts = scored[0]
    print(f"WINNER ({length} chars, score {total:.1f}):")
    print(winner)

    if not (1 <= len(winner) <= 280):
        print(f"ERROR: winner is {len(winner)} chars, outside the 1-280 gate.",
              file=sys.stderr)
        return 1

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as handle:
        handle.write(winner)
    print(f"Wrote {output_path} ({len(winner.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
