#!/usr/bin/env python3
"""Build and validate an editable academic PPTX from a deck plan.

Usage:
    python build_deck.py --plan deck_plan.json --out deck.pptx \
        [--template template.pptx] [--render] [--render-dir render/]

Input deck_plan.json (see SKILL.md section 8/9 for the full schema):

{
  "title": "Deck title",
  "pages": [
    {
      "page": 1,
      "narrative_role": "title",       # title/question/background/methods/
                                        # results/discussion/limitations/
                                        # conclusion/references
      "claim": "One-sentence page claim",
      "key_points": ["point 1", "point 2"],
      "figures": ["Fig. 2"],            # optional figure labels to cite
      "tables": ["Table 1"],            # optional table labels to cite
      "speaker_note": "What to say"
    }
  ]
}

Behaviour:
  * If --template is given, reuse its master/layouts and fill placeholders
    (title/body/picture) per slide; never add new layouts or touch the master.
  * Otherwise build a clean 16:9 deck with title/body placeholders.
  * Write speaker notes to the notes slide.
  * Print a per-slide overflow estimate (chars vs. placeholder area) to stdout
    and write render_check.json next to the deck.
  * With --render, export PDF/PNG via LibreOffice when available.

This is a helper, not an answer: the agent remains responsible for content
accuracy, evidence mapping, and honouring the output contract.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

try:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.enum.text import PP_ALIGN
except ImportError:
    print("python-pptx is required: pip install python-pptx", file=sys.stderr)
    sys.exit(2)

ROLE_TO_LAYOUT_HINT = {
    "title": "title",
    "question": "content",
    "background": "content",
    "methods": "content",
    "results": "content",
    "discussion": "content",
    "limitations": "content",
    "conclusion": "content",
    "references": "content",
}

# Heuristic chars that fit a standard 16:9 body placeholder at 18pt.
# Deliberately conservative so the check flags pages that need review.
CHARS_PER_BODY_BOX = 700


def pick_layout(prs, role):
    """Choose an existing layout without creating a new one."""
    for layout in prs.slide_layouts:
        name = (layout.name or "").lower()
        if role == "title" and ("title" in name or layout == prs.slide_layouts[0]):
            return layout
        if role != "title" and "content" in name:
            return layout
    return prs.slide_layouts[0]


def fill_placeholders(slide, page, out_path):
    """Fill title and body placeholders that already exist on the layout."""
    title_ph = None
    body_ph = None
    picture_ph = None
    for ph in slide.placeholders:
        fmt = ph.placeholder_format
        idx = fmt.idx if fmt is not None else -1
        if idx == 0 and title_ph is None:
            title_ph = ph
        elif idx in (1,) and body_ph is None:
            body_ph = ph
        elif fmt and fmt.type is not None and "PICTURE" in str(fmt.type):
            picture_ph = picture_ph or ph
    if title_ph is not None:
        title_ph.text = page.get("claim") or page.get("title") or (
            page.get("narrative_role") or "Slide"
        )
    if body_ph is not None:
        tf = body_ph.text_frame
        tf.clear()
        lines = list(page.get("key_points") or [])
        cite = ", ".join([x for x in (page.get("figures") or []) + (page.get("tables") or []) if x])
        if cite:
            lines.append(f"证据：{cite}")
        first = True
        for line in lines:
            p = tf.paragraphs[0] if first else tf.add_paragraph()
            first = False
            p.text = line
            p.level = 0
    if picture_ph is not None:
        # Do not fabricate figures: leave the placeholder untouched and note it.
        return picture_ph
    return None


def estimate_overflow(page):
    n = len("".join(page.get("key_points") or []))
    body = max(n, 0)
    body += 30 * (len(page.get("figures") or []) + len(page.get("tables") or []))
    return {"page": page.get("page"), "body_chars": body,
            "limit_chars": CHARS_PER_BODY_BOX,
            "likely_overflow": body > CHARS_PER_BODY_BOX}


def build(plan_path, template_path, out_path, render_dir):
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    prs = Presentation(template_path) if template_path else Presentation()
    # 16:9 when building from scratch.
    if not template_path:
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)
    checks = []
    for page in plan.get("pages") or []:
        role = page.get("narrative_role") or "content"
        layout = pick_layout(prs, role)
        slide = prs.slides.add_slide(layout)
        fill_placeholders(slide, page, out_path)
        note = page.get("speaker_note") or ""
        if note:
            slide.notes_slide.notes_text_frame.text = note
        checks.append(estimate_overflow(page))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    prs.save(out_path)
    check_path = Path(out_path).with_suffix("").with_name(
        Path(out_path).stem + ".render_check.json")
    check_path.write_text(json.dumps({"plan": str(plan_path),
                                      "template": template_path,
                                      "slide_count": len(plan.get("pages") or []),
                                      "checks": checks},
                                     ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out_path} ({len(plan.get('pages') or [])} slides)")
    flagged = [c for c in checks if c.get("likely_overflow")]
    for c in flagged:
        print(f"  page {c['page']}: body may overflow "
              f"({c['body_chars']}/{c['limit_chars']} chars) — review")
    if render_dir:
        render(prs, out_path, render_dir)
    return out_path


def render(prs, out_path, render_dir):
    """Export PDF/PNG previews with LibreOffice if available."""
    out_dir = Path(render_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    try:
        subprocess.run(
            ["libreoffice", "--headless", "--convert-to", "pdf",
             "--outdir", str(out_dir), str(out_path)],
            check=True, capture_output=True, timeout=180)
        pdf = out_dir / (Path(out_path).stem + ".pdf")
        print(f"rendered {pdf}")
    except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        print(f"render skipped or failed: {e}", file=sys.stderr)


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--template")
    ap.add_argument("--render", action="store_true")
    ap.add_argument("--render-dir", default="render")
    args = ap.parse_args(argv)
    build(args.plan, args.template, args.out, args.render_dir if args.render else None)


if __name__ == "__main__":
    main(sys.argv[1:])
