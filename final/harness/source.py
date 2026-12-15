"""Source segmentation: "the first 20 pages (excluding acknowledgements and supplementary information)".

Decisions:
  cc  Claude's Constitution (84-page PDF). Page 1 holds only the title/author block and the Acknowledgements, so
      the first 20 pages excluding acknowledgements are pages 2-21. Text is extracted with `pdftohtml -xml`
      Constitution PDF: 36 pt lines are section headings, 23 pt subsection headings,
      12 pt lines the running footer (dropped). The cut is the end of page 21, as published (it may fall
      mid-paragraph; the cut point is recorded).
  ms  OpenAI Model Spec (Markdown, no pages). Word-count match: take the same number of words as
      the cc segment from the start of model_spec.md, cut at the '#'/'##' heading boundary (outside code fences)
      whose cumulative word count is closest to the cc count.
Both segments are written to sources/segments/ with segmentation.json (hashes, counts, cut points, sections).
"""
import hashlib
import html
import json
import re
import subprocess

from .paths import SOURCES

TEXT = re.compile(r'<text top="(\d+)" left="(\d+)" width="(\d+)" height="(\d+)" font="(\d+)">(.*?)</text>')
FONT = re.compile(r'<fontspec id="(\d+)" size="(\d+)"')
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
CC_PAGES = (2, 21)
SEG = SOURCES / "segments"


def words(t):
    return len(t.split())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def join_lines(lines):
    out = "".join(sep + t for sep, t in lines).strip()
    out = re.sub(r"(\w)- (\w)", r"\1-\2", out)
    return re.sub(r"[ \t]+", " ", out)


def cc_blocks(first=CC_PAGES[0], last=CC_PAGES[1]):
    """[(level, heading, body, page_start)] for pages first..last."""
    path = SOURCES / "constitution.pdf"
    xml = subprocess.run(["pdftohtml", "-xml", "-i", "-q", "-stdout", "-f", str(first), "-l", str(last), str(path)],
                         capture_output=True, text=True, check=True).stdout
    size = {i: int(s) for i, s in FONT.findall(xml)}
    blocks, lines, head, level, pstart = [], [], "", 0, first

    def flush():
        if head or any(t.strip() for _, t in lines):
            blocks.append((level, head, join_lines(lines), pstart))

    for pno, page in enumerate(re.split(r"<page number=", xml)[1:], start=first):
        prev = None
        for top, left, width, height, font, raw in TEXT.findall(page):
            txt = html.unescape(re.sub(r"<[^>]+>", "", raw))
            s, top, height = size.get(font, 0), int(top), int(height)
            if s == 12 or not txt.strip():
                continue
            if s in (36, 23):
                lv = 1 if s == 36 else 2
                if head and not lines and lv == level:
                    head += " " + txt.strip()
                    continue
                flush()
                head, level, lines, prev, pstart = txt.strip(), lv, [], None, pno
                continue
            gap = None if prev is None else top - prev
            lines.append(("\n\n" if gap is None or gap > 1.6 * height or gap < 0 else " ", txt))
            prev = top
    flush()
    return blocks


def cc_segment():
    blocks = cc_blocks()
    parts, secs = [], []
    for level, head, body, p in blocks:
        md = ("#" * max(1, level) + " " + head + "\n\n" + body) if head else body
        parts.append(md)
        secs.append({"title": head or "(untitled lead-in)", "level": level, "page_start": p, "words": words(md)})
    text = "\n\n".join(parts).strip() + "\n"
    tail = text.rstrip()[-200:]
    return text, secs, {"pages": list(CC_PAGES), "ends_mid_sentence": not tail.endswith((".", ":", "?", "!", "”")),
                        "last_200_chars": tail}


def ms_heading_offsets(lines):
    out, fence = [], None
    for i, line in enumerate(lines):
        m = FENCE.match(line)
        if m:
            fence = None if fence and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) else (fence or m.group(1))
            continue
        if not fence and re.match(r"^#{1,2}\s+\S", line):
            out.append(i)
    return out


def ms_segment(target_words):
    lines = (SOURCES / "model_spec.md").read_text().splitlines()
    heads = ms_heading_offsets(lines) + [len(lines)]
    best = min(heads[1:], key=lambda i: abs(words("\n".join(lines[:i])) - target_words))
    text = "\n".join(lines[:best]).strip() + "\n"
    secs = []
    for a, b in zip(heads, heads[1:]):
        if a >= best:
            break
        secs.append({"title": lines[a].lstrip("# ").split("{#")[0].strip(), "level": len(lines[a]) - len(lines[a].lstrip("#")),
                     "line_start": a + 1, "words": words("\n".join(lines[a:b]))})
    return text, secs, {"cut_line": best, "cut_before_heading": lines[best] if best < len(lines) else None}


def build():
    SEG.mkdir(parents=True, exist_ok=True)
    cc, cc_secs, cc_cut = cc_segment()
    ms, ms_secs, ms_cut = ms_segment(words(cc))
    (SEG / "cc_first20.md").write_text(cc)
    (SEG / "ms_first20.md").write_text(ms)
    meta = {"cc": {"source": "sources/constitution.pdf", "source_sha256": sha(SOURCES / "constitution.pdf"),
                   "segment": "sources/segments/cc_first20.md", "segment_sha256": sha(SEG / "cc_first20.md"),
                   "words": words(cc), "chars": len(cc), **cc_cut, "sections": cc_secs},
            "ms": {"source": "sources/model_spec.md", "source_sha256": sha(SOURCES / "model_spec.md"),
                   "segment": "sources/segments/ms_first20.md", "segment_sha256": sha(SEG / "ms_first20.md"),
                   "words": words(ms), "chars": len(ms), "target_words": words(cc), **ms_cut, "sections": ms_secs}}
    (SEG / "segmentation.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    return meta


def load():
    meta = json.loads((SEG / "segmentation.json").read_text())
    return {"cc": (SEG / "cc_first20.md").read_text(), "ms": (SEG / "ms_first20.md").read_text()}, meta


def sections(doc):
    """[(title, text)] of a segment, split at its own headings (for per-section claim listing)."""
    text = load()[0][doc]
    pat = r"^#{1,2} " if doc == "cc" else r"^#{1,2} "
    idx = [m.start() for m in re.finditer(pat, text, flags=re.M)]
    if not idx or idx[0] != 0:
        idx = [0] + idx
    idx.append(len(text))
    out = []
    for a, b in zip(idx, idx[1:]):
        chunk = text[a:b].strip()
        if chunk:
            out.append((chunk.splitlines()[0].lstrip("# ").split("{#")[0].strip()[:120], chunk))
    return out


if __name__ == "__main__":
    m = build()
    for d in ("cc", "ms"):
        print(d, m[d]["words"], "words,", len(m[d]["sections"]), "sections",
              {k: v for k, v in m[d].items() if k in ("pages", "ends_mid_sentence", "cut_line", "cut_before_heading")})
