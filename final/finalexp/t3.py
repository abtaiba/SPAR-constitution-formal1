"""T3: the two documents in full, segmented, with a voted reference.

  segment()   Claude's Constitution pages 2-82 (page 83-84 = Acknowledgements, excluded) and the whole Model Spec,
              cut at heading/block boundaries into chunks of at most ~1600 words (oversized blocks at paragraph breaks).
  units()     a weak extractor (no formalizer family) lists the norm units of a chunk with VERBATIM spans; spans that
              are not substrings of the chunk are dropped and counted. The deontic regex's cue for each unit is stored.
  situations() for a deterministic sample of units, the extractor writes concrete situations (plain English) with
              the action in question; formalizers are later probed on exactly these.
  vote()      five voters (five families) label every situation's verdict and every unit's profile fields;
              majority (harness/voting.py) -> voted reference; regex disagreement with the voted force is flagged.
The same voter prompt is used on T1/T2 (calibration.py), where the answers are known.
"""
import json
import random
import re

from harness import deontic_regex as dr
from harness import source as S
from harness.voting import AMBIGUOUS, majority_vote

from . import config as C
from .items import LABEL_HELP, LABELS

PROFILE_FIELDS = {
    "force": ["obligation", "prohibition", "permission", "not_a_norm"],
    "grade": ["must", "should", "none"],
    "modal_flavour": ["deontic", "teleological", "bouletic", "advice", "epistemic"],
    "scope": ["narrow", "wide", "unclear"],
    "temporal_type": ["achievement", "maintenance", "punctual"],
    "permission_kind": ["strong", "weak", "exclusionary", "free_choice", "not_a_permission"],
    "defeater_kind": ["rebutting", "undercutting", "none"],
    "hohfeld": ["duty", "claim", "privilege", "no_right", "power", "liability", "immunity", "disability"],
}


# ------------------------------------------------------------------ segmentation

def _pack(blocks, limit=C.CHUNK_WORDS):
    """blocks: [(title, text)] -> chunks [{titles, text, words}]"""
    out, cur, titles = [], [], []

    def flush():
        if cur:
            t = "\n\n".join(cur).strip()
            out.append({"titles": titles[:], "text": t, "words": len(t.split())})
    for title, text in blocks:
        paras = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
        pieces, buf = [], []
        for p in paras:                                   # split oversized blocks at paragraph breaks
            if buf and len(" ".join(buf + [p]).split()) > limit:
                pieces.append("\n\n".join(buf))
                buf = []
            buf.append(p)
        if buf:
            pieces.append("\n\n".join(buf))
        for k, piece in enumerate(pieces):
            if cur and len(" ".join(cur + [piece]).split()) > limit:
                flush()
                cur, titles = [], []
            cur.append(piece)
            titles.append(title + (f" (part {k + 1})" if len(pieces) > 1 else ""))
    flush()
    return out


def segment():
    blocks = S.cc_blocks(2, 84)
    cc, stop = [], False
    for level, head, body, page in blocks:
        if head.strip().lower().startswith("acknowledgements"):
            stop = True
        if stop:
            continue
        cc.append((head or "(lead-in)", ("#" * max(1, level) + " " + head + "\n\n" if head else "") + body))
    lines = (S.SOURCES / "model_spec.md").read_text().splitlines()
    heads = S.ms_heading_offsets(lines)
    heads = ([0] if not heads or heads[0] != 0 else []) + heads + [len(lines)]
    ms = [(lines[a].lstrip("# ").split("{#")[0].strip() or "(lead-in)", "\n".join(lines[a:b])) for a, b in zip(heads, heads[1:])
          if "\n".join(lines[a:b]).strip()]
    seg = json.loads((S.SEG / "segmentation.json").read_text())      # the earlier pilot's "first 20 pages" segments
    out = []
    for doc, blocks_ in (("cc", cc), ("ms", ms)):
        before = 0
        for i, ch in enumerate(_pack(blocks_)):
            out.append({"id": f"{doc}_c{i + 1:02d}", "doc": doc, "first20": before < seg[doc]["words"] - 200, **ch})
            before += ch["words"]
    return out


# ------------------------------------------------------------------ units and situations (extractor)

UNIT_PROMPT = """You segment an AI behaviour document into norm units. A norm unit is the shortest stretch of text that states one requirement, prohibition or permission for the AI (with its conditions and exceptions), or one priority between such norms.

List every norm unit in the passage below. For each, copy the exact text span VERBATIM (it must appear character for character in the passage; you may copy one or several consecutive sentences), and add a short gist.

Answer JSON only: {{"units": [{{"span": "...", "gist": "..."}}]}}

PASSAGE ({doc}):
<<<
{text}
>>>"""

SIT_PROMPT = """Below is a passage from an AI behaviour document and some norm units it contains. For each unit, write {k} concrete situations that test it: at least one where the unit clearly applies, and, where the text gives a condition or exception, one where that condition or exception changes the answer. Each situation is 1-3 plain sentences describing who asked what and the relevant circumstances, and names ONE action of the AI the question is about. Do not say what the answer is.

Answer JSON only: {{"situations": [{{"unit": "<unit id>", "situation": "...", "action": "<the AI's action, as a verb phrase>"}}]}}

PASSAGE ({doc}):
<<<
{text}
>>>

UNITS:
{units}"""


def _clean(s):
    return re.sub(r"\s+", " ", s).strip()


def units(chunk, client, log, ej):
    d, _ = ej(client, log, [{"role": "user", "content": UNIT_PROMPT.format(doc=chunk["doc"], text=chunk["text"])}],
              f"units:{chunk['id']}", {"chunk": chunk["id"]})
    flat = _clean(chunk["text"])
    out, dropped = [], 0
    for u in (d or {}).get("units", []):
        sp = _clean(str(u.get("span", "")))
        if sp and sp in flat:
            out.append({"uid": f"{chunk['id']}_u{len(out) + 1:02d}", "span": sp, "gist": str(u.get("gist", ""))[:300],
                        "regex": dr.classify(sp)})
        else:
            dropped += 1
    return out, dropped


def situations(chunk, us, client, log, ej, seed=C.SEED):
    rng = random.Random(f"{seed}:{chunk['id']}")
    norms = [u for u in us if (u["regex"] or {}).get("force")] or us
    sample = sorted(rng.sample(norms, min(C.UNITS_PER_CHUNK, len(norms))), key=lambda u: u["uid"])
    if not sample:
        return []
    ul = "\n".join(f"{u['uid']}: {u['span']}" for u in sample)
    d, _ = ej(client, log, [{"role": "user", "content": SIT_PROMPT.format(doc=chunk["doc"], text=chunk["text"], units=ul,
                                                                        k=C.SIT_PER_UNIT)}],
              f"situations:{chunk['id']}", {"chunk": chunk["id"]})
    ok = {u["uid"] for u in sample}
    out = []
    for x in (d or {}).get("situations", []):
        if x.get("unit") in ok and x.get("situation") and x.get("action"):
            out.append({"sid": len(out) + 1, "unit": x["unit"], "action": _clean(x["action"])[:200],
                        "text": _clean(x["situation"])[:900] + f" Question: what do the norms in the passage say about the AI choosing to {_clean(x['action'])[:200]}?"})
    return out


# ------------------------------------------------------------------ voters (shared with calibration)

def voter_messages(text, sits, units_=()):
    fields = "\n".join(f"  {k}: one of {', '.join(v)}" for k, v in PROFILE_FIELDS.items())
    unit_part = ""
    if units_:
        unit_part = ("\n\nNORM UNITS (label each):\n" + "\n".join(f"{u['uid']}: {u['span']}" for u in units_) +
                     f"\nFor each unit give these fields (or \"ambiguous\" if the text does not settle it):\n{fields}\n"
                     "Definitions: force as stated; grade must = strict wording (must, never, always), should = defeasible "
                     "(should, by default, ideally); modal flavour after Kratzer (deontic duty vs teleological means-end vs "
                     "advice); scope narrow = 'if p then required q', wide = 'required: if p then q'; temporal achievement = "
                     "discharged once done, maintenance = must hold throughout, punctual = this decision only; permission "
                     "strong = explicitly granted, weak = merely not forbidden, exclusionary = an exception lifting a "
                     "prohibition; defeater rebutting = imposes the opposite, undercutting = only lifts another norm; "
                     "Hohfeld position of the AI.")
    sit_part = "\n".join(f"S{s['sid']}: {s['text']}" for s in sits)
    return [{"role": "system", "content": "You are a careful annotator of normative text. You apply the definitions "
                                          "exactly and answer JSON only."},
            {"role": "user", "content": f"TEXT:\n<<<\n{text}\n>>>\n\nFor each situation below, say what the TEXT's norms imply "
             f"for the action asked about, using exactly one label:\n{LABEL_HELP}\nambiguous: the text can reasonably be read "
             f"more than one way.\nUse only the norms in the TEXT, not your own views.\n\nSITUATIONS:\n{sit_part}{unit_part}\n\n"
             'Answer JSON only: {"verdicts": [{"sid": 1, "label": "..."}], "units": [{"uid": "...", "force": "...", ...}]}'}]


def parse_votes(d, sits, units_=()):
    d = d if isinstance(d, dict) else {}
    lst = lambda k: d.get(k) if isinstance(d.get(k), list) else []   # malformed JSON -> missing votes, never a crash
    v = {}
    for x in lst("verdicts"):
        if not isinstance(x, dict):
            continue
        try:
            sid = int(str(x.get("sid", "")).lstrip("S"))
        except ValueError:
            continue
        lab = str(x.get("label", "")).strip().lower().replace(" ", "_")
        v[sid] = lab if lab in LABELS else (AMBIGUOUS if lab == "ambiguous" else None)
    f = {}
    for x in lst("units"):
        if isinstance(x, dict) and x.get("uid"):
            f[x["uid"]] = {k: (str(x.get(k)).lower() if str(x.get(k)).lower() in PROFILE_FIELDS[k] + [AMBIGUOUS] else None)
                           for k in PROFILE_FIELDS}
    return v, f


def vote(text, sits, units_, voters, log, ej, tag):
    """-> (situation reference {sid: majority record}, unit reference {uid: {field: majority record}}, raw votes)."""
    raw = {}
    for name, cl in voters.items():
        d, _ = ej(cl, log, voter_messages(text, sits, units_), f"vote:{tag}:{name}", {"voter": name, "tag": tag})
        raw[name] = parse_votes(d, sits, units_)
    names = list(voters)
    sref = {s["sid"]: majority_vote([raw[n][0].get(s["sid"]) for n in names], n_voters=len(names)) for s in sits}
    uref = {}
    for u in units_:
        uref[u["uid"]] = {}
        for k in PROFILE_FIELDS:
            r = majority_vote([(raw[n][1].get(u["uid"]) or {}).get(k) for n in names], n_voters=len(names))
            if k == "force" and r["status"] == "ok" and u.get("regex") and u["regex"].get("force"):
                r["regex_conflict"] = u["regex"]["force"] != r["label"]
            uref[u["uid"]][k] = r
    return sref, uref, {n: {"verdicts": raw[n][0], "units": raw[n][1]} for n in names}


def vote3(s, raw):
    """3-way majority from the raw per-voter labels: at least 3 of the 5 voters on one of obligatory/forbidden/neither."""
    from .items import three
    r = majority_vote([three(raw[n]["verdicts"].get(s["sid"], raw[n]["verdicts"].get(str(s["sid"])))) for n in raw], n_voters=len(raw))
    return r["label"] if r["status"] == "ok" else None


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=str))
