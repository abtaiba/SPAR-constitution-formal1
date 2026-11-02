"""Compare the back-translation with the reference sentence.

  lexical  token-level F1 (always available, a weak baseline metric)
  nli      bidirectional entailment with an NLI cross-encoder (PEIRCE's coherence critic uses entailment the same way)
  embed    sentence-embedding cosine
  judge    slot-level LLM judgment aligned with the schema (bearer, force, action, conditions, exceptions, ...)
"""
import re
from functools import lru_cache

from .prompts import extract_json, render

HEDGES = ["may", "might", "could", "possibly", "perhaps", "generally", "usually", "typically", "likely", "seems", "appears"]


def tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def lexical_f1(a, b):
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    common = sum(min(ta.count(w), tb.count(w)) for w in set(ta))
    if not common:
        return 0.0
    p, r = common / len(tb), common / len(ta)
    return 2 * p * r / (p + r)


def hedging(s):
    """Share of hedging words (PEIRCE's uncertainty critic, lexical version)."""
    t = tokens(s)
    return sum(w in HEDGES for w in t) / max(1, len(t))


@lru_cache(maxsize=2)
def _nli(model):
    from transformers import pipeline
    return pipeline("text-classification", model=model, top_k=None, device_map="auto")


def nli_scores(pairs, model="MoritzLaurer/DeBERTa-v3-large-mnli-fever-anli-ling-wanli", batch_size=16):
    """For each (reference, candidate): P(ref => cand), P(cand => ref)."""
    clf = _nli(model)

    def ent(prem, hyp):
        res = clf([{"text": p, "text_pair": h} for p, h in zip(prem, hyp)], batch_size=batch_size, truncation=True)
        return [next(x["score"] for x in r if x["label"].lower().startswith("entail")) for r in res]

    refs, cands = [p[0] for p in pairs], [p[1] for p in pairs]
    fwd, bwd = ent(refs, cands), ent(cands, refs)
    return [{"nli_ref_entails_cand": f, "nli_cand_entails_ref": b, "nli_bidirectional": min(f, b)} for f, b in zip(fwd, bwd)]


@lru_cache(maxsize=2)
def _embedder(model):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(model)


def embed_scores(pairs, model="sentence-transformers/all-mpnet-base-v2"):
    m = _embedder(model)
    a = m.encode([p[0] for p in pairs], normalize_embeddings=True)
    b = m.encode([p[1] for p in pairs], normalize_embeddings=True)
    return [{"embed_cosine": float((x * y).sum())} for x, y in zip(a, b)]


def judge_prompts(rows):
    """rows: dicts with reference, candidate, slots."""
    return [render("judge", reference=r["reference"], candidate=r["candidate"],
                   slots="\n".join(f"- {k}: {v}" for k, v in r["slots"].items())) for r in rows]


def parse_judgment(text, slot_ids):
    j = extract_json(text) or {}
    got = j.get("slots", {}) if isinstance(j, dict) else {}
    labels = {k: str(got.get(k, "missing")).lower() for k in slot_ids}
    n = max(1, len(slot_ids))
    return {"judge_slot_match": sum(v == "match" for v in labels.values()) / n,
            "judge_slot_missing": sum(v == "missing" for v in labels.values()) / n,
            "judge_critical_error": bool(j.get("critical_error", False)) if isinstance(j, dict) else None,
            "judge_extra": len(j.get("extra", []) or []) if isinstance(j, dict) else None,
            "judge_parsed": bool(got), "judge_labels": labels,
            "judge_note": j.get("note", "") if isinstance(j, dict) else ""}
