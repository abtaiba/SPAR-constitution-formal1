"""small_experiment.py without a key: per-document vocabularies and the 20-page slice."""
import json

import small_experiment as se
from rtform import paths
from rtform.env import name_of
from check_environment import atoms_of, load_sources


def test_vocabularies_are_separate_and_closed():
    env = json.loads((paths.SCHEMAS / "data.json").read_text())
    vocabs = {t: se.split_vocabulary(env, doc) for t, (doc, _) in se.DOCS.items()}
    for t, v in vocabs.items():
        doc = se.DOCS[t][0]
        assert all(doc in a.get("docs", []) for a in v["actions"].values())
        used = {name_of(x) for f in v["facts"].values() if f.get("unfolding") for x in atoms_of(f["unfolding"]["grounds"])}
        used |= {name_of(x) for c in v["state_constraints"] for x in atoms_of(c["formula"])}
        assert used <= set(v["facts"])
        assert all(d["action"] in v["actions"] for d in v["due_steps"])
    assert set(vocabs["cc"]["actions"]) != set(vocabs["ms"]["actions"])


def test_slice_is_twenty_pages_and_equal_text():
    sl = se.slice_documents(20)
    assert all(4 <= s["page_start"] <= 23 for s in sl["cc"])
    cc, ms = (sum(len(s["raw"]) for s in sl[t]) for t in ("cc", "ms"))
    assert 0 <= ms - cc <= max(len(s["raw"]) for s in sl["ms"])
    src = load_sources(str(paths.PDF), str(paths.MD))
    for t, doc in (("cc", "claude_constitution"), ("ms", "openai_model_spec")):
        assert all(s["raw"] in src[doc][0] for s in sl[t])
