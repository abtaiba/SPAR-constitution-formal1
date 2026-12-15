"""Majority-vote classifier for the voted reference ("fake gold").

An odd number of weak voters from distinct model families label each field of an item independently (force,
strength, guard atoms, exceptions, priority pairs, situation->verdict). For each field:
  * the label with more than half of the *cast* votes wins, provided at least `k_needed` voters agree;
  * a tie, no strict majority, too few votes, or a winning label of "ambiguous" -> AMBIGUOUS (the field is left out
    of the reference, and the ambiguity rate is reported as a finding);
  * abstentions (None, unparseable answers) are not votes, but they count against `k_needed`.
The winning vote share is kept as a confidence, so results can be reported at simple majority, >= 4/5 and unanimity.
A regex cue that contradicts the winner is recorded as a flag (harness/deontic_regex.py:contradicts), never a vote.

Weighted variant (sensitivity analysis): each voter's vote is weighted by the log-odds of its accuracy measured on
items with a known answer (T1/T2), a one-coin simplification of Dawid & Skene (1979).
"""
import json
import math
from collections import Counter

AMBIGUOUS = "AMBIGUOUS"


def canon(label):
    """Hashable canonical form of a label (dicts and lists are serialised with sorted keys; lists of pairs sorted)."""
    if isinstance(label, (dict, list)):
        if isinstance(label, list) and all(isinstance(x, list) for x in label):
            label = sorted(label)
        return json.dumps(label, sort_keys=True)
    return label


def majority_vote(labels, k_needed=None, n_voters=None):
    """labels: one label per voter (None = abstention). Returns dict(label, votes, cast, n, share, status).
    k_needed defaults to a strict majority of n_voters (n_voters defaults to len(labels))."""
    n = n_voters or len(labels)
    k = k_needed if k_needed is not None else n // 2 + 1
    cast = [canon(x) for x in labels if x is not None]
    if not cast:
        return {"label": AMBIGUOUS, "votes": 0, "cast": 0, "n": n, "share": 0.0, "status": "no_votes"}
    counts = Counter(cast).most_common()
    top, v = counts[0]
    tie = len(counts) > 1 and counts[1][1] == v
    if tie:
        status = "tie"
    elif v * 2 <= len(cast):
        status = "no_majority"
    elif v < k:
        status = "below_threshold"
    elif top in ("ambiguous", AMBIGUOUS):
        status = "voted_ambiguous"
    else:
        status = "ok"
    label = _decanon(top) if status == "ok" else AMBIGUOUS
    return {"label": label, "votes": v, "cast": len(cast), "n": n, "share": v / n, "status": status}


def _decanon(x):
    if isinstance(x, str) and x[:1] in "[{":
        try:
            return json.loads(x)
        except ValueError:
            return x
    return x


def weighted_vote(labels, accuracies, n_classes=2):
    """Weighted majority: weight_i = log(acc_i (K-1) / (1 - acc_i)), accuracies clipped to [0.5/K+eps, 0.99].
    Returns dict(label, score, status)."""
    score = Counter()
    for lab, acc in zip(labels, accuracies):
        if lab is None:
            continue
        a = min(max(acc, 1 / n_classes + 1e-3), 0.99)
        score[canon(lab)] += math.log(a * (n_classes - 1) / (1 - a))
    if not score:
        return {"label": AMBIGUOUS, "score": 0.0, "status": "no_votes"}
    top = score.most_common()
    if len(top) > 1 and abs(top[0][1] - top[1][1]) < 1e-9:
        return {"label": AMBIGUOUS, "score": top[0][1], "status": "tie"}
    lab = _decanon(top[0][0])
    if lab in ("ambiguous", AMBIGUOUS):
        return {"label": AMBIGUOUS, "score": top[0][1], "status": "voted_ambiguous"}
    return {"label": lab, "score": top[0][1], "status": "ok"}


def vote_item(voter_outputs, fields, k_needed=None, regex_check=None):
    """voter_outputs: [dict field -> label or None] per voter. Returns (reference, report): reference holds only the
    fields with a winning label; the item is `complete` iff every field in `fields` has one.
    regex_check(field, label) -> bool flags a contradiction with a deterministic cue."""
    n = len(voter_outputs)
    ref, report = {}, {}
    for f in fields:
        r = majority_vote([(o or {}).get(f) for o in voter_outputs], k_needed, n)
        if regex_check and r["status"] == "ok" and regex_check(f, r["label"]):
            r["regex_flag"] = True
        report[f] = r
        if r["status"] == "ok":
            ref[f] = r["label"]
    return {"fields": ref, "complete": len(ref) == len(fields),
            "min_share": min((report[f]["share"] for f in fields), default=0.0),
            "regex_flagged": any(report[f].get("regex_flag") for f in fields)}, report
