"""Generate a printable, self-contained REPORT.html from REPORT.md."""

from __future__ import annotations

import html
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "REPORT.md"
OUTPUT = ROOT / "REPORT.html"
TABLE_RULE = re.compile(r"^\|?[\s:|-]+\|?$")
LIST_ITEM = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def inline_markup(text: str) -> str:
    """Render the small set of inline Markdown constructs used in this report."""
    rendered = html.escape(text, quote=False)
    rendered = re.sub(
        r"`([^`]+)`",
        lambda match: f"<code>{match.group(1)}</code>",
        rendered,
    )
    rendered = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", rendered)
    rendered = re.sub(r"\*(.+?)\*", r"<em>\1</em>", rendered)
    rendered = re.sub(
        r"(https?://[^\s<>&]+)",
        r'<a href="\1">\1</a>',
        rendered,
    )
    return rendered.replace("&lt;br/&gt;", "<br>").replace("&lt;br&gt;", "<br>")


def table_cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def render_blocks(lines: list[str]) -> str:
    output: list[str] = []
    paragraph: list[str] = []
    list_tag: str | None = None
    in_code = False
    code_lines: list[str] = []
    index = 0

    def flush_paragraph() -> None:
        if paragraph:
            output.append("<p>" + " ".join(paragraph) + "</p>")
            paragraph.clear()

    def close_list() -> None:
        nonlocal list_tag
        if list_tag:
            output.append(f"</{list_tag}>")
            list_tag = None

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()

        if stripped.startswith("```"):
            flush_paragraph()
            close_list()
            if in_code:
                output.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
                code_lines.clear()
            in_code = not in_code
            index += 1
            continue
        if in_code:
            code_lines.append(line)
            index += 1
            continue
        if not stripped:
            flush_paragraph()
            close_list()
            index += 1
            continue

        if line.startswith("|") and index + 1 < len(lines) and TABLE_RULE.fullmatch(lines[index + 1].strip()):
            flush_paragraph()
            close_list()
            header = table_cells(line)
            alignments = ["right" if cell.startswith(":") and cell.endswith(":") else "left" for cell in table_cells(lines[index + 1])]
            output.append('<div class="table-wrap"><table><thead><tr>')
            output.extend(f"<th>{inline_markup(value)}</th>" for value in header)
            output.append("</tr></thead><tbody>")
            index += 2
            while index < len(lines) and lines[index].strip().startswith("|"):
                row = table_cells(lines[index])
                output.append("<tr>")
                for column, value in enumerate(row):
                    align = alignments[column] if column < len(alignments) else "left"
                    output.append(f'<td style="text-align:{align}">{inline_markup(value)}</td>')
                output.append("</tr>")
                index += 1
            output.append("</tbody></table></div>")
            continue

        heading = re.match(r"^(#{1,6})\s+(.+)$", stripped)
        if heading:
            flush_paragraph()
            close_list()
            level = len(heading.group(1))
            label = inline_markup(heading.group(2))
            output.append(f"<h{level}>{label}</h{level}>")
            index += 1
            continue

        if re.fullmatch(r"(?:-{3,}|_{3,}|\*{3,})", stripped):
            flush_paragraph()
            close_list()
            output.append("<hr>")
            index += 1
            continue

        if stripped.startswith(">"):
            flush_paragraph()
            close_list()
            output.append(f'<blockquote>{inline_markup(stripped[1:].strip())}</blockquote>')
            index += 1
            continue

        item = LIST_ITEM.match(line)
        if item:
            flush_paragraph()
            tag = "ol" if item.group(2)[0].isdigit() else "ul"
            if list_tag != tag:
                close_list()
                output.append(f"<{tag}>")
                list_tag = tag
            output.append(f"<li>{inline_markup(item.group(3))}</li>")
            index += 1
            continue

        close_list()
        if paragraph and paragraph[-1].endswith("  "):
            paragraph[-1] = paragraph[-1][:-2]
            paragraph.append("<br>" + inline_markup(stripped))
        else:
            paragraph.append(inline_markup(stripped))
            if line.endswith("  "):
                paragraph[-1] += "<br>"
        index += 1

    flush_paragraph()
    close_list()
    if in_code:
        output.append("<pre><code>" + html.escape("\n".join(code_lines)) + "</code></pre>")
    return "\n".join(output)


def make_html(markdown_text: str) -> str:
    """Build the report page with a cover, navigation and print-friendly styles."""
    lines = markdown_text.splitlines()
    divider = next(
        (index for index, line in enumerate(lines) if re.fullmatch(r"\s*---+\s*", line)),
        len(lines),
    )
    cover = render_blocks(lines[:divider])
    body = render_blocks(lines[divider + 1:]) if divider < len(lines) else ""
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Design and Analysis of Algorithms capstone report: Mini Courier Planner.">
  <title>Mini Courier Planner | ETCCDA302 Capstone Report</title>
  <style>
    :root{{--ink:#1d2c32;--muted:#62727a;--navy:#11242e;--teal:#167a72;--mint:#def2e9;--line:#dce5e2;--paper:#fff;--ground:#edf2f0;--gold:#dcad57}}
    *{{box-sizing:border-box}}
    body{{margin:0;background:var(--ground);color:var(--ink);font:16px/1.72 "Segoe UI",Arial,sans-serif}}
    .toolbar{{position:sticky;top:0;z-index:5;display:flex;justify-content:space-between;align-items:center;padding:11px 22px;background:#fff;border-bottom:1px solid var(--line);font-size:13px}}
    .toolbar strong{{color:var(--teal)}} .toolbar button{{border:0;border-radius:8px;background:var(--teal);color:white;padding:9px 14px;font-weight:700;cursor:pointer}}
    .layout{{display:grid;grid-template-columns:230px minmax(0,900px);gap:22px;justify-content:center;align-items:start;padding:24px}}
    nav{{position:sticky;top:72px;background:#fff;border:1px solid var(--line);border-radius:12px;padding:15px;font-size:12px}}
    nav b{{display:block;margin-bottom:8px;color:var(--teal)}} nav a{{display:block;padding:5px 3px;color:var(--muted);text-decoration:none}} nav a:hover{{color:var(--teal)}}
    article{{min-width:0;background:var(--paper);border:1px solid var(--line);border-radius:12px;box-shadow:0 12px 40px #19332a10;overflow:hidden}}
    .cover{{min-height:900px;padding:64px 65px;background:linear-gradient(145deg,#11242e 0%,#183943 100%);color:white;display:flex;flex-direction:column;justify-content:center}}
    .cover h1{{font-size:22px;line-height:1.35;color:white;border:0;margin:0 0 4px;letter-spacing:-.3px}}
    .cover h2{{font-size:15px;color:#b9daca;margin:0 0 44px}}
    .cover h3{{font-size:34px;line-height:1.16;letter-spacing:-1px;color:white;margin:0 0 9px}}
    .cover h4{{font-size:16px;font-weight:400;color:#c5d5d4;margin:0 0 30px}}
    .cover p{{margin:7px 0;color:#e3ece8;font-size:13px}}
    .cover p strong{{color:white}} .cover table{{margin:25px 0;background:#ffffff0b}} .cover th{{color:#a7d7c2!important}}
    .cover th,.cover td{{border-color:#ffffff30!important;color:#fff;padding:9px!important}}
    .cover hr{{width:100%;margin:24px 0;border:0;border-top:1px solid #ffffff36}}
    .report-body{{padding:38px 56px 55px}}
    .report-body h1{{font-size:26px}} .report-body h2{{font-size:22px;margin-top:35px}}
    .report-body h3{{font-size:17px;margin-top:24px;color:var(--teal)}}
    .report-body h4{{font-size:15px}}
    .report-body h1,.report-body h2,.report-body h3,.report-body h4{{line-height:1.35;color:var(--navy)}}
    p{{margin:9px 0 14px}} li{{margin:5px 0}} ul,ol{{padding-left:25px}}
    a{{color:var(--teal);overflow-wrap:anywhere}} code{{padding:2px 5px;border-radius:4px;background:var(--mint);font-size:.9em}}
    pre{{overflow:auto;padding:16px;border-radius:9px;background:#f1f5f4;border:1px solid var(--line);font-size:12px;line-height:1.5}}
    blockquote{{margin:18px 0;padding:13px 17px;border-left:4px solid var(--teal);background:var(--mint)}}
    hr{{margin:26px 0;border:0;border-top:1px solid var(--line)}}
    .table-wrap{{overflow-x:auto;margin:15px 0 22px}}
    table{{width:100%;border-collapse:collapse;font-size:13px;line-height:1.5}}
    th,td{{padding:10px 12px;border:1px solid var(--line);text-align:left;vertical-align:top}}
    th{{background:var(--navy);color:white;font-weight:700}} tbody tr:nth-child(even){{background:#f4f8f6}}
    @media(max-width:850px){{.layout{{display:block;padding:12px}}nav{{display:none}}.cover{{min-height:760px;padding:36px 26px}}.cover h3{{font-size:29px}}.report-body{{padding:28px 23px}}.toolbar{{padding:9px 12px}}}}
    @page{{size:A4;margin:16mm}}
    @media print{{body{{background:white;font-size:10pt}}.toolbar,nav{{display:none!important}}.layout{{display:block;padding:0}}article{{border:0;border-radius:0;box-shadow:none}}.cover{{min-height:260mm;page-break-after:always;break-after:page;padding:22mm 18mm;-webkit-print-color-adjust:exact;print-color-adjust:exact}}.report-body{{padding:0}}h2,h3{{break-after:avoid}}table,blockquote{{break-inside:avoid}}a{{color:inherit;text-decoration:none}}}}
  </style>
</head>
<body>
  <div class="toolbar"><span><strong>ETCCDA302</strong> &nbsp;|&nbsp; Mini Courier Planner capstone report</span><button type="button" onclick="window.print()">Print / Save as PDF</button></div>
  <div class="layout"><nav id="contents"><b>REPORT CONTENTS</b></nav>
    <article><section class="cover">{cover}</section><main class="report-body" id="report">{body}</main></article>
  </div>
  <script>
    const nav=document.getElementById("contents");
    document.querySelectorAll("#report h2").forEach((heading,index)=>{{
      if(!heading.id) heading.id="section-"+index;
      const link=document.createElement("a"); link.href="#"+heading.id; link.textContent=heading.textContent;
      nav.appendChild(link);
    }});
  </script>
</body>
</html>
"""


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit(f"Report source not found: {SOURCE}")
    OUTPUT.write_text(make_html(SOURCE.read_text(encoding="utf-8")), encoding="utf-8")
    print(f"Generated {OUTPUT.name} from {SOURCE.name}")


if __name__ == "__main__":
    main()
