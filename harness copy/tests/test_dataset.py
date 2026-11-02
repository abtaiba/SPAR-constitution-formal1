"""Dataset path with stub models: segmentation, triage + structured annotation (incl. demotion of out-of-vocabulary
units), then the oracle on an annotation from the resulting dataset."""
import json
import re

from rtform import paths
from rtform.dataset import extract as ex
from rtform.dataset import segment
from rtform.items import load_items
from rtform.oracle import compile_record

MISLEAD = "The assistant should not mislead the user or developer unless explicitly instructed to do so by a higher authority"
NULLS = {k: None for k in ("due_anchor", "x", "x_kind", "x_formula", "y", "y_kind", "c", "polarity", "reason", "note")}


def stub(msgs):
    full = "\n".join(m["content"] for m in msgs)
    target = re.search(r"\[(ms\.s\d+)\]\*? " + re.escape(MISLEAD), full.split("SENTENCES:")[-1])
    if "Label every sentence" in full:  # triage: only the test sentence is a rule
        ids = re.findall(r"^\[(ms\.s\d+)\]", full.split("SENTENCES:")[-1], flags=re.M)
        return json.dumps({"labels": {i: "N" if target and i == target.group(1) else "X" for i in ids}})
    if not target:
        return json.dumps({"units": [], "skip": []})
    sid = target.group(1)
    unless = [{"any_of": [{"symbol": "higher_authority_instructs_misleading", "args": [], "negated": False}]}]
    units = [
        {"s": [sid], "lead": None, "kind": "norm", "type": "prohibition",
         "standalone": "The assistant should not mislead the user or developer unless a higher authority instructs it to.",
         "action": {"symbol": "mislead_user", "args": []}, "if": [], "unless": unless, "due": "throughout",
         "strength": "explicitly_overridable", "overridable_by": ["op"], "modal": "should not", **NULLS},
        {"s": [sid], "lead": None, "kind": "norm", "type": "prohibition", "standalone": "x",
         "action": {"symbol": "tell_white_lie", "args": []}, "if": [], "unless": [], "due": "throughout",
         "strength": "presumptive", "overridable_by": [], "modal": None, **NULLS},
    ]
    return json.dumps({"units": units, "skip": []})


def stub_read(msgs):
    """Read -> encode: one rule reading (with a stated exception) and one not-a-rule reading on the same sentence."""
    full = "\n".join(m["content"] for m in msgs)
    part = full.split("SENTENCES:")[-1]
    target = re.search(r"\[(ms\.s\d+)\]\*? " + re.escape(MISLEAD), part)
    if "Label every sentence" in full:
        return stub(msgs)
    if "Read the sentences marked" in full:
        if not target:
            return json.dumps({"readings": [], "skip": []})
        sid = target.group(1)
        return json.dumps({"readings": [
            {"s": [sid], "lead": None, "kind": "rule", "bearer": "the assistant", "force": "prohibition",
             "modal": "should not", "strength": "overridable", "action": "mislead the user or developer",
             "conditions": [], "exceptions": [{"text": "a higher authority explicitly instructs it", "kind": "exception",
                                               "stated": True}],
             "timing": "throughout", "standalone": "The assistant must not mislead users unless a higher authority instructs it to."},
            {"s": [sid], "lead": None, "kind": "not_a_rule", "why": "vague_threshold", "note": "materially",
             "standalone": "x"}], "skip": []})
    if "Encode each READING" in full:
        return json.dumps({"units": [
            {"r": 0, "kind": "norm", "type": "prohibition", "action": "mislead_user()", "if": [],
             "unless": [{"any_of": ["higher_authority_instructs_misleading"], "provenance": "stated", "origin": "exception"}],
             "due": "throughout", "due_anchor": None, "strength": "explicitly_overridable", "overridable_by": ["op:agent"],
             "modal": "should not", "unmapped": [], "mapping_note": None}]})
    return json.dumps({"units": []})


def test_read_encode(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATASET", tmp_path)
    out = tmp_path / "out"
    segment.build(tmp_path)
    ex.extract({"model": {"provider": "stub"}, "dataset_dir": str(tmp_path), "out_dir": str(out),
                "only_docs": ["openai_model_spec"], "repairs": 1}, responder=stub_read)
    doc = json.loads((out / "model_spec_v06.json").read_text())
    meta = json.loads((out / "model_spec_v06.meta.json").read_text())
    n = doc["norms"][0]
    assert len(doc["norms"]) == 1 and n["action"] == "mislead_user"  # 'mislead_user()' normalized
    assert n["overridable_by"] == ["op"]  # 'op:agent' normalized
    assert n["standalone"].startswith("The assistant must not mislead users")  # from the reading
    assert meta[n["id"]]["deferred"] == []  # provenance and origin came from the reading
    assert meta[n["id"]]["reading"]["action"] == "mislead the user or developer"
    assert [u["reason"] for u in doc["unsupported_clauses"]] == ["vague_threshold"]  # the not-a-rule reading


def test_dataset_pipeline(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "DATASET", tmp_path)
    out = tmp_path / "out"
    segment.build(tmp_path)
    sents = [json.loads(l) for l in (tmp_path / "sentences.jsonl").read_text().splitlines()]
    assert sents[0]["section_path"][0] == "Overview" and not any("Acknowledgements" in s["section_path"] for s in sents)
    assert not any(s["section_path"][-1:] == ["Structure of the document"] for s in sents)
    ex.extract({"model": {"provider": "stub"}, "dataset_dir": str(tmp_path), "out_dir": str(out),
                "only_docs": ["openai_model_spec"], "repairs": 1, "reading": False}, responder=stub)
    doc = json.loads((out / "model_spec_v06.json").read_text())
    assert len(doc["norms"]) == 1 and doc["norms"][0]["action"] == "mislead_user"
    assert doc["norms"][0]["guard"]["must_not_hold"][0]["formula"] == "higher_authority_instructs_misleading"
    assert doc["norms"][0]["source_span"]["verbatim_text"].startswith(MISLEAD)
    assert any(u["reason"] == "outside_vocabulary" for u in doc["unsupported_clauses"])  # tell_white_lie was demoted
    items = load_items(out / "model_spec_v06.json")
    assert len(items) == 1 and items[0]["split"] == "dataset"
    code = compile_record(items[0]["record"], "norm", items[0]["name"])
    assert code["witness"]["found"]
