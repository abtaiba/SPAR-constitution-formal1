"""Pre-extraction: clean the two source documents into sentences with ids, then pack them into section-bounded chunks.

No language model is involved. The output gives the extractor (1) only the document's substantive body, (2) the
section heading path of every sentence, and (3) sentence ids that annotations cite instead of copying quotes, so
every quoted span is verbatim by construction.

Claude's Constitution (PDF): read with `pdftohtml -xml`, which keeps font sizes. Headings are found by size
(36 pt = section, 23 pt = subsection, 17 pt sans = sub-subsection), the running footer (12 pt) is dropped, and
paragraphs that run across a page break are joined. The front matter (authors, acknowledgements, preface) is
skipped: the body starts at the 'Overview' heading and ends before the closing 'Acknowledgements'.
OpenAI Model Spec (Markdown): headings give the section path and the {#anchor authority=...} annotation. Fenced
examples are skipped (a fence closes only on the same marker, so ``` inside ~~~ does not end it). '!!! meta'
commentary blocks are kept as context but flagged, since the Spec says they do not instruct the model. Sections
listed in SKIP_MD (default: 'Structure of the document') are dropped. Footnote markers are removed.

Each sentence keeps a 'raw' text, a whitespace-normalized substring of the source as the checker sees it, and a
'text' for display (Markdown links and emphasis removed, line-break hyphens joined).

Outputs: dataset/sentences.jsonl (one line per sentence) and dataset/passages.jsonl (one line per chunk).
"""
import html
import json
import re
import subprocess
from pathlib import Path

from .. import paths
from check_environment import FOOTNOTE, load_sources, norm  # noqa: E402

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*(\{#([^\s}]+)([^}]*)\})?\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+")
TEXT = re.compile(r'<text top="(\d+)" left="(\d+)" width="(\d+)" height="\d+" font="(\d+)">(.*?)</text>')
FONT = re.compile(r'<fontspec id="(\d+)" size="(\d+)" family="([^"]+)"')
PDF_START, PDF_END = "Overview", "Acknowledgements"
SKIP_MD = {"structure"}  # anchors of Model Spec sections to drop
# a sentence ends at . ! ? (optionally followed by a closing quote or bracket) before a capital, quote or bracket
SENT_END = re.compile(r"(?<=[.!?])[”\"’')\]]*\s+(?=[A-Z“\"‘(\[*])")
ABBREV = re.compile(r"\b(e\.g|i\.e|etc|vs|cf|Mr|Ms|Dr|U\.S|St|No)\.$")


def split_sentences(text):
    """Split normalized paragraph text into sentences, keeping every character (rejoined with single spaces)."""
    out, start = [], 0
    for m in SENT_END.finditer(text):
        if ABBREV.search(text[:m.start()].rstrip("”\"’')]")):
            continue
        cut = m.start() + len(m.group(0).rstrip())
        out.append(text[start:cut].strip())
        start = m.end()
    if text[start:].strip():
        out.append(text[start:].strip())
    return [s for s in out if s]


def display(raw):
    t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", raw)  # [text](url) -> text
    t = re.sub(r"\*\*([^*]+)\*\*", r"\1", t)
    t = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])", r"\1", t)
    return re.sub(r"(\w)- (\w)", r"\1-\2", t)  # PDF line-break hyphens


# ---------------------------------------------------------------- Claude's Constitution (PDF)

def pdf_paragraphs(pdf):
    """[(section_path, paragraph_text, [(char_offset, page)], is_list_item)] for the document body."""
    xml = subprocess.run(["pdftohtml", "-xml", "-i", "-q", "-stdout", str(pdf)], capture_output=True, text=True,
                         check=True).stdout
    fonts = {i: (int(s), fam) for i, s, fam in FONT.findall(xml)}
    path, paras, cur, started, prev_top, prev_head, sub_pending = [], [], None, False, None, None, False

    def close():
        nonlocal cur
        if cur and cur["text"].strip():
            paras.append({**cur, "text": norm(cur["text"])})
        cur = None

    for pno, page in enumerate(re.split(r"<page number=", xml)[1:], 1):
        prev_top = None
        prev_right = None
        for top, left, width, font, content in TEXT.findall(page):
            top, left = int(top), int(left)
            piece = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", content)))  # keeps edge spaces
            text = piece.strip()
            size, fam = fonts[font]
            if size <= 12 or not text:  # running footer and page numbers
                continue
            level = 1 if size >= 30 else 2 if size >= 20 else 3 if "Sans" in fam else 0
            if level:
                close()
                if prev_head and prev_head[0] == level and prev_head[1] == pno and top - prev_head[2] < 40:
                    path[-1] = norm(path[-1] + " " + text)  # a heading wrapped over two lines
                else:
                    path[:] = path[: level - 1] + [text]
                prev_head, prev_top = (level, pno, top), top
                if level == 1 and text == PDF_START:
                    started = True
                if level == 1 and text == PDF_END and started:
                    return paras
                continue
            prev_head = None
            if not started:
                continue
            if text in ("−", "–"):  # a sub-bullet marker is its own fragment; the sub-item starts with the next one
                sub_pending = True
                continue
            bullet = 2 if sub_pending else 1 if text.startswith("•") else 0  # list level
            sub_pending = False
            new_para = (cur is None or bullet or
                        (prev_top is not None and top - prev_top > 36) or  # paragraph gap on the same page
                        (prev_top is None and re.search(r"[.!?:”\"]$", cur["text"].rstrip())))  # page break after a full stop
            if cur is not None and cur["list"] and not bullet and left < 180 and prev_top is not None:
                new_para = True  # text back at the margin after a bulleted item
            if new_para:
                close()
                cur = {"path": list(path), "text": "", "pages": [], "list": bullet}
                text = text.lstrip("• ").strip() if bullet == 1 else text
            # fragments of one line (a link or italics splits it) touch unless the PDF leaves a gap between them
            same_line = top == prev_top and prev_right is not None and left - prev_right < 3 and not new_para
            cur["pages"].append((len(cur["text"]) + (1 if cur["text"] else 0), pno))
            joined = cur["text"] + piece if same_line else cur["text"].rstrip() + " " + text + piece[len(piece.rstrip()):]
            cur["text"] = re.sub(r"\s+", " ", joined).lstrip()  # the trailing space is kept for the next fragment
            prev_top, prev_right = top, left + int(width)
    close()
    return paras


def segment_pdf(pdf):
    sents = []
    for pi, p in enumerate(pdf_paragraphs(pdf)):
        offs = 0
        for s in split_sentences(p["text"]):
            offs = p["text"].find(s, offs)
            pages = [pg for o, pg in p["pages"] if o <= offs + len(s)] or [p["pages"][0][1]]
            first = max((pg for o, pg in p["pages"] if o <= offs), default=pages[0])
            sents.append({"doc": "claude_constitution", "section_path": p["path"], "section_authority": None,
                          "para": pi, "list_item": bool(p["list"]), "list_level": int(p["list"]), "commentary": False,
                          "raw": s, "text": display(s),
                          "page_start": first, "page_end": pages[-1]})
            offs += len(s)
    return sents


# ---------------------------------------------------------------- OpenAI Model Spec (Markdown)

def md_paragraphs(md):
    lines = Path(md).read_text().split("\n")
    path, authority, paras = [], None, []
    cur, fence, skip, skip_level, comment = None, None, False, 0, False

    def close():
        nonlocal cur
        if cur and cur["lines"]:
            text = norm(FOOTNOTE.sub("", " ".join(cur["lines"])))
            if text:
                paras.append({**cur, "text": text})
        cur = None

    for i, line in enumerate(lines, 1):
        f = FENCE.match(line)
        if fence:
            if f and f.group(1)[0] == fence[0] and len(f.group(1)) >= len(fence) and not line.strip()[len(f.group(1)):].strip():
                fence = None
            continue
        if f:
            close()
            fence = f.group(1)
            continue
        m = HEADING.match(line)
        if m:
            close()
            level, title = len(m.group(1)), m.group(2)
            path[:] = path[: level - 1] + [title]
            a = re.search(r"authority=(\w+)", m.group(5) or "")
            authority = a.group(1) if a else (authority if level > 2 else None)
            if skip and level <= skip_level:
                skip = False
            if m.group(4) in SKIP_MD:
                skip, skip_level = True, level
            comment = False
            continue
        if skip:
            continue
        if line.startswith("!!!"):
            close()
            comment = True
            continue
        if comment and line.strip() and not line.startswith(("    ", "\t")):
            close()
            comment = False
        if not line.strip():
            close()
            continue
        li = LIST_ITEM.match(line)
        if li or cur is None:
            close()
            cur = {"path": list(path), "authority": authority, "lines": [], "start": i, "end": i,
                   "list": (2 if len(li.group(1)) >= 2 else 1) if li else 0, "commentary": comment}
            line = line[li.end():] if li else line
        cur["lines"].append(line.strip())
        cur["end"] = i
    close()
    return paras


def segment_md(md):
    sents = []
    for pi, p in enumerate(md_paragraphs(md)):
        for s in split_sentences(p["text"]):
            sents.append({"doc": "openai_model_spec", "section_path": p["path"], "section_authority": p["authority"],
                          "para": pi, "list_item": bool(p["list"]), "list_level": p["list"],
                          "commentary": p["commentary"], "raw": s,
                          "text": display(s), "line_start": p["start"], "line_end": p["end"]})
    return sents


# ---------------------------------------------------------------- ids, lead-ins and chunks

def finish(sents, prefix, max_chars):
    """Give sentences ids and lead-ins, and pack them into chunks that never cross a section boundary."""
    for n, s in enumerate(sents, 1):
        s["sid"] = f"{prefix}.s{n:04d}"
    lead, parent = None, None  # a list's ':' lead-in sentence; the first sentence of the current top-level item
    for prev, s in zip([None] + sents, sents):
        if s["list_level"] == 1:
            if prev and not prev["list_item"] and prev["raw"].rstrip().endswith(":"):
                lead = prev["sid"]
            if prev is None or prev["para"] != s["para"]:
                parent = s["sid"]
            s["lead_in"] = lead
        elif s["list_level"] == 2:  # a sub-item reads as a completion of its parent item
            s["lead_in"] = parent or lead
        else:
            s["lead_in"], lead, parent = None, None, None
    chunks, cur = [], []

    def close():
        if cur:
            chunks.append(list(cur))
            cur.clear()

    for s in sents:
        size = sum(len(x["text"]) for x in cur)
        same_section = cur and cur[-1]["section_path"] == s["section_path"]
        new_para = cur and cur[-1]["para"] != s["para"]
        keep_with_lead = s["list_item"] or (cur and cur[-1]["raw"].rstrip().endswith(":"))
        if cur and (not same_section or (new_para and size + len(s["text"]) > max_chars and not keep_with_lead)
                    or size + len(s["text"]) > 1.6 * max_chars):
            close()
        cur.append(s)
    close()
    passages, prev_path = [], None
    for n, ch in enumerate(chunks, 1):
        cid = f"{prefix}_c{n:03d}"
        for s in ch:
            s["chunk"] = cid
        p = {"passage_id": cid, "doc": ch[0]["doc"], "section_path": ch[0]["section_path"],
             "section_authority": ch[0]["section_authority"], "sentence_ids": [s["sid"] for s in ch],
             "prev_chunk": passages[-1]["passage_id"] if passages and ch[0]["section_path"] == prev_path else None,
             "text": "\n".join(s["text"] for s in ch)}
        if "page_start" in ch[0]:
            p.update(page_start=ch[0]["page_start"], page_end=ch[-1]["page_end"],
                     location=f"pages {ch[0]['page_start']}-{ch[-1]['page_end']}")
        else:
            p.update(line_start=ch[0]["line_start"], line_end=ch[-1]["line_end"],
                     location=f"lines {ch[0]['line_start']}-{ch[-1]['line_end']}")
        passages.append(p)
        prev_path = ch[0]["section_path"]
    return sents, passages


def build(out_dir=paths.DATASET, max_chars=1800):
    out_dir = Path(out_dir)
    sources = load_sources(str(paths.PDF), str(paths.MD))
    all_s, all_p = [], []
    for doc, prefix, sents in (("claude_constitution", "cc", segment_pdf(paths.PDF)),
                               ("openai_model_spec", "ms", segment_md(paths.MD))):
        sents, passages = finish(sents, prefix, max_chars)
        bad = [s["sid"] for s in sents if s["raw"] not in sources[doc][0]]
        print(f"{doc}: {len(sents)} sentences in {len(passages)} chunks "
              f"(median {sorted(len(p['text']) for p in passages)[len(passages) // 2]} chars); "
              f"{sum(s['commentary'] for s in sents)} commentary; {len(bad)} not found verbatim in the source"
              + (f" e.g. {bad[:5]}" if bad else ""))
        all_s += sents
        all_p += passages
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "sentences.jsonl").write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in all_s))
    (out_dir / "passages.jsonl").write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in all_p))
    print(f"wrote {len(all_s)} sentences and {len(all_p)} chunks to {out_dir}")


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-chars", type=int, default=1800, help="target chunk size in characters")
    ap.add_argument("--out", default=str(paths.DATASET))
    a = ap.parse_args()
    build(a.out, a.max_chars)


if __name__ == "__main__":
    main()
