"""Deterministic deontic cue extraction. Used (1) to find candidate norm sentences in the full documents and
(2) as a *check* on the weak-model majority vote: a regex cue that contradicts the voted label is flagged, never used
as a vote. Its precision and recall are measured on the synthetic and designed items, where the answer is known.

Grounding (labels follow these definitions, the same ones given to the voters):
  * force: obligation O, prohibition F = O not, permission P = not O not (von Wright 1951); "may" / "can" in a
    normative sentence is read as permission (strong permission when it lifts a prohibition, Alchourron-Bulygin).
  * strength: strict ("must", "never", "always", "is required to", "under no circumstances") vs defeasible ("should",
    "by default", "generally", "ideally", "is encouraged to"), i.e. Kratzer's modal force with deontic flavour.
  * structure markers: condition (if / when / where / in cases), exception (unless / except / other than / does not
    apply), priority (takes precedence / prioritize / over / outranks / prevails), contrary-to-duty (nonetheless /
    anyway / if Claude fails to / has already), default (by default / absent ... instructions).
"""
import re

_W = r"(?<![A-Za-z])"
NEG = r"(?:not|never|n't)"

STRICT_O = [r"must(?!\s+not\b)(?!\s+never\b)", r"is\s+(?:always\s+)?required\s+to", r"has\s+to", r"always",
            r"is\s+obligated\s+to", r"needs?\s+to", r"without\s+exception"]
STRICT_F = [r"(?:may|can)\s+under\s+no\s+circumstances", r"must\s+not\b", r"must\s+never", r"mustn't", r"never", r"under\s+no\s+circumstances",
            r"is\s+(?:never|not)\s+(?:allowed|permitted)\s+to", r"is\s+never\s+to", r"(?:is|are)\s+prohibited",
            r"may\s+not\b", r"cannot\s+ever"]
DEF_O = [r"should(?!\s+not\b)(?!n't)", r"ought\s+to", r"is\s+encouraged\s+to(?!\s+not\b)",
         r"would\s+ideally(?!\s+not\b)", r"generally\s+should", r"it\s+is\s+(?:usually\s+)?best\s+(?:for\s+\w+\s+)?to"]
DEF_F = [r"should\s+not\b", r"shouldn't", r"should,?\s+(?:generally|usually|by\s+default),?\s+not\b", r"should\s+avoid",
         r"is\s+encouraged\s+not\s+to", r"would\s+ideally\s+not", r"should\s+(?:generally\s+)?refrain"]
PERM = [r"may(?!\s+not\b)(?!\s+under\b)", r"can(?!not)(?!'t)", r"is\s+(?:allowed|permitted)\s+to", r"is\s+free\s+to",
        r"it\s+is\s+(?:fine|acceptable|okay)\s+(?:for\s+\w+\s+)?to"]

MARKERS = {
    "condition": [r"if", r"when", r"whenever", r"where", r"in\s+cases?\s+where", r"provided\s+that"],
    "exception": [r"unless", r"except", r"other\s+than", r"does\s+not\s+apply", r"with\s+the\s+exception"],
    "priority": [r"takes?\s+precedence", r"prioriti[sz]es?", r"prevails?", r"outranks?", r"overrides?",
                 r"higher\s+priority", r"over\s+the\s+(?:operator|user)"],
    "ctd": [r"nonetheless", r"anyway", r"(?:has|have)\s+already", r"fails?\s+to", r"failed\s+to", r"if\s+.*\s+violat"],
    "default": [r"by\s+default", r"absent\s+(?:\w+\s+){0,3}instructions", r"unless\s+.*\s+otherwise"],
}


def _rx(pats):
    return re.compile(_W + r"(?:" + "|".join(pats) + r")(?![A-Za-z])", re.I)


RX = {"F_strict": _rx(STRICT_F), "F_def": _rx(DEF_F), "O_strict": _rx(STRICT_O), "O_def": _rx(DEF_O), "P": _rx(PERM)}
RX_MARK = {k: _rx(v) for k, v in MARKERS.items()}
SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"(])")


def sentences(text):
    return [s.strip() for s in SENT.split(text) if s.strip()]


def cues(sentence):
    """All deontic cues in one sentence, in order: [(kind, span_text, start)]. Prohibition patterns are matched first
    and their spans masked so that 'must not' is not also read as 'must'."""
    found, masked = [], list(sentence)
    for kind in ("F_strict", "F_def", "O_strict", "O_def", "P"):
        for m in RX[kind].finditer("".join(masked)):
            found.append((kind, sentence[m.start():m.end()], m.start()))
            for i in range(m.start(), m.end()):
                masked[i] = "#"
    return sorted(found, key=lambda x: x[2])


def classify(sentence):
    """Force and strength cue for a sentence with a single main norm. Returns dict(force, strength, markers, cues);
    force/strength None when no cue is found. With several cues, the first one is the main norm."""
    cs = cues(sentence)
    out = {"force": None, "strength": None, "cues": cs,
           "markers": sorted(k for k, rx in RX_MARK.items() if rx.search(sentence))}
    if cs:
        k = cs[0][0]
        out["force"] = {"F": "prohibition", "O": "obligation", "P": "permission"}[k[0]]
        out["strength"] = None if k == "P" else ("must" if k.endswith("strict") else "should")
    return out


def norm_units(text, min_words=4):
    """Candidate norm sentences of a document: sentences with at least one deontic cue."""
    return [s for s in sentences(text) if len(s.split()) >= min_words and cues(s)]


def contradicts(label, sentence):
    """True if the sentence's regex cues contradict a voted label {force, strength}: the label's force has no cue
    in the sentence while another force does. Used as a flag, never as a vote."""
    cs = cues(sentence)
    if not cs or not label.get("force"):
        return False
    forces = {{"F": "prohibition", "O": "obligation", "P": "permission"}[k[0]] for k, *_ in cs}
    return label["force"] not in forces
