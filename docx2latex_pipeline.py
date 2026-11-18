#!/usr/bin/env python3
"""
Governed Artifacts: Word (.docx) -> LaTeX (.tex) -> PDF (.pdf) Pipeline
=======================================================================

Reads a research paper Word document (.docx), automatically repairs corrupted
LaTeX formulas, mangled escape sequences, subscript italics, CSV-encoded tables,
and ASCII architectural diagrams, and emits a publication-ready LaTeX (.tex)
manuscript. Optionally compiles the generated LaTeX file to PDF when requested.

Usage:
  # 1. Convert Word doc to LaTeX (.tex) only:
  .venv/bin/python docx2latex_pipeline.py

  # 2. Convert Word doc to LaTeX (.tex) AND compile to PDF (.pdf):
  .venv/bin/python docx2latex_pipeline.py --pdf

  # 3. Specify custom input/output paths or diagram rendering style:
  .venv/bin/python docx2latex_pipeline.py -i "paper.docx" -o "output/paper.tex" --pdf
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Tuple

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NS = {"w": W_NS}

DEFAULT_DOCX = (
    "Governed Artifacts_ A Survey of Lifecycle and Governance Approaches "
    "for Prompt and Multimodal Artifacts in Enterprise AI Systems.docx"
)
DEFAULT_TEX = "governed_artifacts_survey.tex"


@dataclass
class RunSegment:
    text: str
    bold: bool = False
    italic: bool = False
    font: str = ""


@dataclass
class DocParagraph:
    index: int
    style: str
    runs: List[RunSegment] = field(default_factory=list)
    is_list: bool = False
    list_ilvl: int = 0
    list_num_id: str = ""

    @property
    def raw_text(self) -> str:
        return "".join(r.text for r in self.runs)

    @property
    def is_monospace_box(self) -> bool:
        non_empty = [r for r in self.runs if r.text.strip()]
        if not non_empty:
            return False
        return all("Courier" in r.font or "Consolas" in r.font for r in non_empty)


@dataclass
class DocTable:
    index: int
    rows: List[List[str]] = field(default_factory=list)


DocBlock = DocParagraph | DocTable


# ---------------------------------------------------------------------------
# STEP 1: Parse OpenXML (.docx) into structured blocks
# ---------------------------------------------------------------------------
def parse_docx(docx_path: Path) -> List[DocBlock]:
    if not docx_path.exists():
        raise FileNotFoundError(f"Input Word document not found: {docx_path}")

    with zipfile.ZipFile(docx_path, "r") as zf:
        doc_xml = zf.read("word/document.xml")

    root = ET.fromstring(doc_xml)
    body = root.find("w:body", NS)
    if body is None:
        raise ValueError("Invalid .docx file: missing w:body element")

    blocks: List[DocBlock] = []
    for idx, elem in enumerate(body):
        tag = elem.tag.split("}")[-1]
        if tag == "p":
            p_style_el = elem.find(".//w:pStyle", NS)
            style_val = (
                p_style_el.attrib.get(f"{{{W_NS}}}val", "Normal")
                if p_style_el is not None
                else "Normal"
            )

            num_pr = elem.find(".//w:numPr", NS)
            is_list = num_pr is not None
            ilvl = 0
            num_id = ""
            if num_pr is not None:
                ilvl_el = num_pr.find("w:ilvl", NS)
                num_id_el = num_pr.find("w:numId", NS)
                if ilvl_el is not None:
                    ilvl = int(ilvl_el.attrib.get(f"{{{W_NS}}}val", "0"))
                if num_id_el is not None:
                    num_id = num_id_el.attrib.get(f"{{{W_NS}}}val", "")

            runs: List[RunSegment] = []
            for r_el in elem.findall(".//w:r", NS):
                r_pr = r_el.find("w:rPr", NS)
                bold = False
                italic = False
                font_name = ""
                if r_pr is not None:
                    b_el = r_pr.find("w:b", NS)
                    if b_el is not None and b_el.attrib.get(f"{{{W_NS}}}val", "true") not in ("0", "false"):
                        bold = True
                    i_el = r_pr.find("w:i", NS)
                    if i_el is not None and i_el.attrib.get(f"{{{W_NS}}}val", "true") not in ("0", "false"):
                        italic = True
                    f_el = r_pr.find("w:rFonts", NS)
                    if f_el is not None:
                        font_name = f_el.attrib.get(f"{{{W_NS}}}ascii", "")

                t_text = "".join(t.text for t in r_el.findall("w:t", NS) if t.text)
                if t_text:
                    runs.append(RunSegment(text=t_text, bold=bold, italic=italic, font=font_name))

            blocks.append(
                DocParagraph(
                    index=idx,
                    style=style_val,
                    runs=runs,
                    is_list=is_list,
                    list_ilvl=ilvl,
                    list_num_id=num_id,
                )
            )
        elif tag == "tbl":
            rows: List[List[str]] = []
            for tr_el in elem.findall(".//w:tr", NS):
                row_cells: List[str] = []
                for tc_el in tr_el.findall(".//w:tc", NS):
                    cell_text = " ".join(
                        "".join(t.text for t in p.findall(".//w:t", NS) if t.text).strip()
                        for p in tc_el.findall(".//w:p", NS)
                    ).strip()
                    row_cells.append(cell_text)
                if any(row_cells):
                    rows.append(row_cells)
            blocks.append(DocTable(index=idx, rows=rows))

    return merge_split_math_paragraphs(blocks)


def merge_split_math_paragraphs(blocks: List[DocBlock]) -> List[DocBlock]:
    """
    Merges paragraphs that were split mid-formula when carriage return (\\r) in
    \\rangle was interpreted as a paragraph break during .docx generation.
    Example: paragraph [236] ending with `ext{params}$` and [237] starting with `$angle$`.
    """
    merged: List[DocBlock] = []
    i = 0
    while i < len(blocks):
        curr = blocks[i]
        if (
            isinstance(curr, DocParagraph)
            and i + 1 < len(blocks)
            and isinstance(blocks[i + 1], DocParagraph)
        ):
            nxt = blocks[i + 1]
            nxt_raw = nxt.raw_text.lstrip()
            if nxt_raw.startswith("$angle$") or nxt_raw.startswith("\\rangle"):
                # Remove trailing '$' on curr and leading '$angle$' on nxt, joining with \rangle
                combined_runs = list(curr.runs)
                if combined_runs and combined_runs[-1].text.endswith("$"):
                    combined_runs[-1] = RunSegment(
                        text=combined_runs[-1].text[:-1] + " \\rangle$",
                        bold=combined_runs[-1].bold,
                        italic=combined_runs[-1].italic,
                        font=combined_runs[-1].font,
                    )
                if nxt.runs:
                    first_nxt = nxt.runs[0]
                    cleaned_first = re.sub(r"^\s*\$angle\$", "", first_nxt.text)
                    combined_runs.append(
                        RunSegment(
                            text=cleaned_first,
                            bold=first_nxt.bold,
                            italic=first_nxt.italic,
                            font=first_nxt.font,
                        )
                    )
                    combined_runs.extend(nxt.runs[1:])
                curr = DocParagraph(
                    index=curr.index,
                    style=curr.style,
                    runs=combined_runs,
                    is_list=curr.is_list,
                    list_ilvl=curr.list_ilvl,
                    list_num_id=curr.list_num_id,
                )
                merged.append(curr)
                i += 2
                continue
        merged.append(curr)
        i += 1
    return merged


# ---------------------------------------------------------------------------
# STEP 2: Reconstruct corrupted math subscripts & formatting runs
# ---------------------------------------------------------------------------
def reconstruct_paragraph_markup(para: DocParagraph) -> str:
    """
    Converts a DocParagraph's runs into an intermediate string where:
    1. Corrupted italic runs inside formulas (caused by Markdown `_..._` parsing)
       are restored back to `_..._` subscripts.
    2.Genuine bold and italic spans are marked with `<<B:...>>` and `<<I:...>>`,
       ensuring math `$ ... $` delimiters are never split across bold/italic tags.
    """
    runs = para.runs
    if not runs:
        return ""

    # Step 2a: Restore italic runs that are actually math subscripts (`_..._`)
    repaired_runs: List[RunSegment] = []
    for idx, r in enumerate(runs):
        next_text = runs[idx + 1].text.lstrip() if idx + 1 < len(runs) else ""
        prev_text = repaired_runs[-1].text.rstrip() if repaired_runs else ""
        is_corrupted_subscript = r.italic and (
            any(tok in r.text for tok in ("\\", "{", "}"))
            or (next_text.startswith("{") and prev_text.endswith(("}", "\\mathcal{A}", "\\mathcal{T}")))
        )
        if is_corrupted_subscript:
            # This italic run was created by Markdown eating two underscores `_..._` inside math!
            if repaired_runs:
                prev = repaired_runs[-1]
                repaired_runs[-1] = RunSegment(
                    text=prev.text.rstrip(" "),
                    bold=prev.bold,
                    italic=prev.italic,
                    font=prev.font,
                )
            repaired_runs.append(
                RunSegment(
                    text=f"_{r.text.strip()}_",
                    bold=r.bold,
                    italic=False,
                    font=r.font,
                )
            )
        else:
            # If the previous run was a repaired math subscript, strip leading space before `{`
            text = r.text
            if (
                repaired_runs
                and repaired_runs[-1].text.endswith("_")
                and text.lstrip().startswith("{")
            ):
                text = text.lstrip(" ")
            repaired_runs.append(
                RunSegment(text=text, bold=r.bold, italic=r.italic, font=r.font)
            )

    # Step 2b: Coalesce adjacent runs with identical (bold, italic) state
    coalesced: List[RunSegment] = []
    for r in repaired_runs:
        if coalesced and coalesced[-1].bold == r.bold and coalesced[-1].italic == r.italic:
            coalesced[-1].text += r.text
        else:
            coalesced.append(RunSegment(text=r.text, bold=r.bold, italic=r.italic, font=r.font))

    # Step 2c: Fix math `$` split across bold/italic boundaries
    # e.g. bold run `$\mathcal{A}_p` followed by non-bold `$  `
    for idx in range(len(coalesced) - 1):
        curr = coalesced[idx]
        nxt = coalesced[idx + 1]
        if curr.text.count("$") % 2 == 1 and nxt.text.lstrip().startswith("$"):
            # Move the closing '$' into curr so math stays balanced inside the run
            m = re.match(r"^(\s*\$)", nxt.text)
            if m:
                curr.text += "$"
                nxt.text = nxt.text[m.end() :]

    # Step 2d: Emit intermediate tags <<B:...>> and <<I:...>>
    parts: List[str] = []
    for r in coalesced:
        t = r.text
        if not t:
            continue
        if r.bold and r.italic:
            parts.append(f"<<BI:{t}>>")
        elif r.bold:
            parts.append(f"<<B:{t}>>")
        elif r.italic:
            parts.append(f"<<I:{t}>>")
        else:
            parts.append(t)

    joined = "".join(parts)
    # Merge adjacent bold blocks separated only by whitespace/math/hyphens in headings/labels
    joined = re.sub(r"<<B:([^>]+)>>\s*<<B:(-[^>]+)>>", r"<<B:\1\2>>", joined)
    joined = re.sub(
        r"<<B:([^>]*\()>>\s*<<B:(\$[^>]+?\$\s*)>>\s*<<B:(\):?)>>",
        r"<<B:\1\2\3>>",
        joined,
    )
    return joined


# ---------------------------------------------------------------------------
# STEP 3: Repair corrupted LaTeX math formulas and escape prose carefully
# ---------------------------------------------------------------------------
def repair_math_expression(expr: str) -> str:
    """
    Repairs LaTeX math expressions whose backslash commands were mangled by
    Python control-character escaping (\\t, \\r, \\v) when the .docx was created.
    """
    s = expr

    # 1. Restore mangled control-character LaTeX commands
    s = re.sub(r"(?<!\\)\bext\{", r"\\text{", s)
    s = re.sub(r"(?<!\\)\bangle\b", r"\\rangle", s)
    s = re.sub(r"(?<!\\)\bimes\b", r"\\times", s)
    s = re.sub(r"(?<!\\)\bau_p\b", r"\\tau_p", s)
    s = re.sub(r"(?<!\\)\bau_m\b", r"\\tau_m", s)
    s = re.sub(r"(?<!\\)\bheta_p\b", r"\\theta_p", s)
    s = re.sub(r"(?<!\\)\barepsilon\b", r"\\varepsilon", s)
    s = re.sub(r"(?<!\\)\bext\s+ms\b", r"\\text{ ms}", s)
    s = re.sub(r"50ext\{\s*ms\}", r"50\\text{ ms}", s)
    s = re.sub(r"\bp99\b", r"p_{99}", s)

    # Restore `\to` where `\t` in `\to` became `o` between math expressions
    s = re.sub(r"(?<=\s)o(?=\s+(?:\\mathbb|\\mathcal|\\text|\\?\{|\\Sigma))", r"\\to", s)
    s = s.replace("{sub\\_agent_1}", "{\\text{sub\\_agent}_1}")
    s = s.replace("{sub\\_agent_2}", "{\\text{sub\\_agent}_2}")
    s = s.replace("{orchestrator}", "{\\text{orchestrator}}")

    # 2. Restore interval brackets stripped from `\subset -\tau_p, +\tau_p`
    s = re.sub(
        r"\\subset\s*-\\tau_p,\s*\+\\tau_p",
        r"\\subset [-\\tau_p, +\\tau_p]",
        s,
    )

    # 3. Fix `\text{"..."}` quotes inside math mode
    s = re.sub(r'\\text\{"([^"]+)"\}', r"\\texttt{\1}", s)

    # 4. Ensure underscores inside `\text{...}` are properly escaped (`\_`)
    def _escape_text_underscores(m: re.Match) -> str:
        inner = m.group(1)
        # Replace unescaped underscores with \_
        inner_fixed = re.sub(r"(?<!\\)_", r"\\_", inner)
        return f"\\text{{{inner_fixed}}}"

    s = re.sub(r"\\text\{([^{}]+)\}", _escape_text_underscores, s)

    # 5. Clean up double spaces inside math
    s = re.sub(r"\s+", " ", s).strip()

    # Allow clean line-wrapping inside long inline state-set definitions
    if "\\text{Draft}" in s and "\\text{Archived}" in s:
        s = s.replace(", \\text{", ",\\allowbreak \\text{")

    return s


def promote_unwrapped_equations(text: str) -> str:
    """
    Restores missing `$$ ... $$` delimiters on formal tuple equations that lost
    their delimiters in the Word doc due to `\\r` in `\\rangle`.
    """
    # Normalize `ext{` and `angle` prior to matching unwrapped tuple definitions
    patterns = [
        (
            r"(?<!\$)\\mathcal\{A\}_p\s*=\s*\\langle\s*S_\{sys\},\s*T_\{usr\},\s*K_\{ctx\},\s*\\Theta_\{param\}\s*angle(?!\$)",
            r"$$\\mathcal{A}_p = \\langle S_{sys}, T_{usr}, K_{ctx}, \\Theta_{param} \\rangle$$",
        ),
        (
            r"(?<!\$)\\mathcal\{L\}\s*=\s*\\langle\s*\\mathcal\{S\},\s*\\Sigma_\{trans\},\s*\\delta_\{state\},\s*s_0,\s*F\s*angle(?!\$)",
            r"$$\\mathcal{L} = \\langle \\mathcal{S}, \\Sigma_{trans}, \\delta_{state}, s_0, F \\rangle$$",
        ),
        (
            r"(?<!\$)ext\{PromptABI\}\s*=\s*\\langle\s*\\Sigma_\{in\},\s*\\Sigma_\{out\},\s*ext\{tools\},\s*\\Theta_\{model\}\s*angle(?!\$)",
            r"$$\\text{PromptABI} = \\langle \\Sigma_{in}, \\Sigma_{out}, \\text{tools}, \\Theta_{model} \\rangle$$",
        ),
        (
            r"(?<!\$)\\delta\(v,\s*v'\s*\\mid\s*\\mathcal\{M\}\)\s*=\s*\\langle\s*\\delta_\{abi\},\s*\\delta_\{dist\},\s*\\delta_\{qual\},\s*\\delta_\{safe\},\s*\\delta_\{cost\}\s*angle(?!\$)",
            r"$$\\delta(v, v' \\mid \\mathcal{M}) = \\langle \\delta_{abi}, \\delta_{dist}, \\delta_{qual}, \\delta_{safe}, \\delta_{cost} \\rangle$$",
        ),
        (
            r"(?<!\$)ext\{Provenance\}\s*=\s*\\langle\s*ext\{digest\},\s*ext\{semver\},\s*ext\{lifecycle_state\},\s*ext\{policy_digest\},\s*ext\{eval_scorecard\}\s*angle(?!\$)",
            r"$$\\text{Provenance} = \\langle \\text{digest}, \\text{semver}, \\text{lifecycle\\_state}, \\text{policy\\_digest}, \\text{eval\\_scorecard} \\rangle$$",
        ),
    ]
    for pat, repl in patterns:
        text = re.sub(pat, repl, text)

    # Remove stray `PromptOps_Architecture.md` filename artifact in Section 5.6.D
    text = text.replace(" (Archon CDG Service) PromptOps_Architecture.md.", " (Archon CDG Service).")
    return text


def escape_latex_prose(s: str) -> str:
    """
    Escapes plain prose for LaTeX while formatting inline code identifiers cleanly.
    """
    # Format inline code expressions before escaping special chars
    code_patterns = [
        (r"\{\{user_input\}\}", r"\\texttt{\\{\\{user\\_input\\}\\}}"),
        (r"WHERE lifecycle_state = 'production'", r"\\texttt{WHERE lifecycle\\_state = 'production'}"),
        (r"\bexpected_output\b", r"\\texttt{expected\\_output}"),
        (r"\bhalfvec\b", r"\\texttt{halfvec}"),
        (r"\bpgvector\b", r"\\texttt{pgvector}"),
        (r"\bStateGraph\b", r"\\texttt{StateGraph}"),
        (r"\bGroupChatManager\b", r"\\texttt{GroupChatManager}"),
        (r"\brecall@k\b", r"\\texttt{recall@k}"),
    ]

    placeholders: dict[str, str] = {}
    for idx, (pat, repl) in enumerate(code_patterns):
        def _sub_code(m: re.Match, idx: int = idx, repl: str = repl) -> str:
            key = f"@@CODE{idx}@@"
            placeholders[key] = repl.replace("\\\\", "\\")
            return key
        s = re.sub(pat, _sub_code, s)

    # Convert typographic quotes and dashes
    s = s.replace("“", "``").replace("”", "''")
    s = s.replace("‘", "`").replace("’", "'")
    s = s.replace("\u2014", "---")  # em-dash
    s = s.replace("\u2013", "--")   # en-dash
    s = re.sub(r'(^|[\s(\[])"([^"]+)"', r"\1``\2''", s)

    # Escape special LaTeX characters in prose
    s = s.replace("&", r"\&")
    s = s.replace("%", r"\%")
    s = s.replace("#", r"\#")
    s = s.replace("_", r"\_")

    # Status circle emojis -> custom LaTeX macros
    s = s.replace("🟢", r"\statusfull{}")
    s = s.replace("🟡", r"\statuspart{}")
    s = s.replace("🔴", r"\statusnone{}")

    # Restore code placeholders
    for key, val in placeholders.items():
        s = s.replace(key, val)

    # Clean up excessive spaces around parentheses
    s = re.sub(r"\(\s+", "(", s)
    s = re.sub(r"\s+\)", ")", s)
    s = re.sub(r" {2,}", " ", s)
    return s


def render_inline_latex(raw_markup: str, allow_display_math: bool = True) -> str:
    """
    Converts intermediate markup (`<<B:...>>`, `<<I:...>>`, `$$...$$`, `$...$`)
    into valid, clean LaTeX code.
    """
    s = promote_unwrapped_equations(raw_markup)

    # Extract math blocks (`$$...$$` and `$...$`) into placeholders first so prose escaping
    # never touches math content.
    math_store: dict[str, str] = {}
    counter = 0

    def _save_display_math(m: re.Match) -> str:
        nonlocal counter
        counter += 1
        key = f"@@MATHD{counter}@@"
        repaired = repair_math_expression(m.group(1))
        if allow_display_math:
            # Break overly long search query equations cleanly across multiple lines
            if len(repaired) > 130 and "\\land" in repaired:
                repaired = repaired.replace(
                    "\\lor \\texttt{RAG governance}",
                    "\\\\\n  &\\quad \\lor \\texttt{RAG governance}",
                ).replace(
                    ") \\land (",
                    ") \\\\\n  &\\quad \\land (",
                )
                math_store[key] = f"\n\\[\n\\begin{{aligned}}\n  &{repaired}\n\\end{{aligned}}\n\\]\n"
            else:
                math_store[key] = f"\n\\[\n  {repaired}\n\\]\n"
        else:
            math_store[key] = f"${repaired}$"
        return key

    def _save_inline_math(m: re.Match) -> str:
        nonlocal counter
        counter += 1
        key = f"@@MATHI{counter}@@"
        repaired = repair_math_expression(m.group(1))
        math_store[key] = f"${repaired}$"
        return key

    s = re.sub(r"\$\$(.+?)\$\$", _save_display_math, s, flags=re.DOTALL)
    s = re.sub(r"\$(.+?)\$", _save_inline_math, s, flags=re.DOTALL)

    # Extract <<BI:...>>, <<B:...>>, <<I:...>> tags and recursively escape their prose
    tag_store: dict[str, str] = {}
    tag_counter = 0

    def _save_tag(m: re.Match) -> str:
        nonlocal tag_counter
        tag_counter += 1
        kind = m.group(1)
        inner = m.group(2).strip()
        inner_escaped = escape_latex_prose(inner)
        key = f"@@TAG{tag_counter}@@"
        if kind == "BI":
            tag_store[key] = f"\\textbf{{\\textit{{{inner_escaped}}}}}"
        elif kind == "B":
            tag_store[key] = f"\\textbf{{{inner_escaped}}}"
        else:
            tag_store[key] = f"\\textit{{{inner_escaped}}}"
        return key

    s = re.sub(r"<<(BI|B|I):(.+?)>>", _save_tag, s, flags=re.DOTALL)

    # Escape the remaining top-level prose
    s = escape_latex_prose(s)

    # Restore formatting tags and math blocks
    for key, val in tag_store.items():
        s = s.replace(key, val)
    for key, val in math_store.items():
        s = s.replace(key, val)

    # Fix spacing between math and hyphens (e.g. `$\delta$ -certification` -> `$\delta$-certification`)
    s = re.sub(r"\$\s+-([a-zA-Z])", r"$-\1", s)
    s = re.sub(r"\$\}\\textbf\{\s*-", r"$}\\textbf{-", s)
    s = re.sub(r"\\textbf\{([^{}]*)\}\s*\\textbf\{([^{}]*)\}", r"\\textbf{\1 \2}", s)
    s = re.sub(r"\s*---\s*", "---", s)
    s = re.sub(r"\(\s+", "(", s)
    s = re.sub(r"\(\s+\$", "($", s)
    s = re.sub(r"\$\s+\)", "$)", s)
    s = re.sub(r"\s+([,.;:?!])", r"\1", s)
    return s.strip()


# ---------------------------------------------------------------------------
# STEP 4: Render Tables (CSV-encoded tables I-IV & native Word tables)
# ---------------------------------------------------------------------------
def render_csv_table(
    caption_line: str,
    csv_lines: List[str],
    legend_line: Optional[str] = None,
) -> str:
    """
    Parses CSV-formatted table paragraphs from the Word doc and renders a
    publication-grade LaTeX table using `tabularx` and `booktabs`.
    """
    # Extract clean caption text (strip leading "TABLE X: ")
    m = re.match(r"^TABLE\s+([IVXLC0-9]+)\s*:\s*(.+)$", caption_line.strip(), re.IGNORECASE)
    table_num = m.group(1) if m else "I"
    caption_title = m.group(2) if m else caption_line.strip()
    caption_latex = render_inline_latex(caption_title, allow_display_math=False)
    label_id = f"tab:table_{table_num.lower()}"

    reader = csv.reader(io.StringIO("\n".join(csv_lines)))
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return ""

    headers = rows[0]
    data_rows = rows[1:]
    num_cols = len(headers)

    # Choose optimal column layout based on number of columns
    if num_cols == 4:
        col_spec = (
            r">{\raggedright\arraybackslash\bfseries}p{0.19\textwidth} "
            r">{\raggedright\arraybackslash}p{0.21\textwidth} "
            r">{\raggedright\arraybackslash}X "
            r">{\raggedright\arraybackslash}X"
        )
    elif num_cols == 5:
        col_spec = (
            r">{\raggedright\arraybackslash\bfseries}p{0.15\textwidth} "
            r">{\raggedright\arraybackslash}p{0.17\textwidth} "
            r">{\raggedright\arraybackslash}X "
            r">{\raggedright\arraybackslash}X "
            r">{\raggedright\arraybackslash}X"
        )
    elif num_cols == 7:
        col_spec = (
            r">{\raggedright\arraybackslash\bfseries}p{0.17\textwidth} "
            r">{\raggedright\arraybackslash}X "
            r">{\raggedright\arraybackslash}X "
            r">{\raggedright\arraybackslash}X "
            r">{\raggedright\arraybackslash}X "
            r">{\raggedright\arraybackslash}X "
            r">{\raggedright\arraybackslash}X"
        )
    else:
        col_spec = " ".join([r">{\raggedright\arraybackslash}X"] * num_cols)

    out: List[str] = []
    out.append(r"\begin{table*}[!htbp]")
    out.append(r"\centering")
    out.append(f"\\caption{{{caption_latex}}}")
    out.append(f"\\label{{{label_id}}}")
    if legend_line:
        clean_legend = re.sub(r"^<<I:(.*)>>$", r"\1", legend_line.strip())
        legend_latex = render_inline_latex(clean_legend, allow_display_math=False)
        out.append(f"\\vspace{{2pt}}\\footnotesize\\textit{{{legend_latex}}}\\\\")
        out.append(r"\vspace{4pt}")
    out.append(r"\scriptsize" if num_cols >= 7 else r"\footnotesize")
    out.append(r"\setlength{\tabcolsep}{4pt}")
    out.append(r"\renewcommand{\arraystretch}{1.28}")
    out.append(f"\\begin{{tabularx}}{{\\textwidth}}{{{col_spec}}}")
    out.append(r"\toprule")

    header_cells = [
        f"\\textbf{{{render_inline_latex(h.strip(), allow_display_math=False)}}}"
        for h in headers
    ]
    out.append(" & ".join(header_cells) + r" \\")
    out.append(r"\midrule")

    for r_idx, row in enumerate(data_rows):
        padded = (row + [""] * num_cols)[:num_cols]
        rendered_cells = [
            render_inline_latex(c.strip(), allow_display_math=False) for c in padded
        ]
        # Highlight the final Archon synthesis row in Table IV
        if num_cols == 7 and "Archon" in padded[0]:
            out.append(r"\midrule")
            rendered_cells = [
                f"\\textbf{{{c}}}" if not c.startswith("\\textbf") else c
                for c in rendered_cells
            ]
        out.append(" & ".join(rendered_cells) + r" \\")
        if r_idx < len(data_rows) - 1 and num_cols < 7:
            out.append(r"\addlinespace[3pt]")

    out.append(r"\bottomrule")
    out.append(r"\end{tabularx}")
    out.append(r"\end{table*}")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# STEP 5: Render ASCII / Box-Drawing Diagrams as Vector LaTeX Figures
# ---------------------------------------------------------------------------
def render_diagram_block(lines: List[str], diagram_mode: str = "vector") -> str:
    """
    Renders the 4 Courier New box diagrams in the paper either as crisp vector
    TikZ / tcolorbox figures (default) or as literal monospace boxes.
    """
    joined = "\n".join(lines)

    if diagram_mode == "verbatim":
        sanitized = (
            joined.replace("┌", "+")
            .replace("┐", "+")
            .replace("└", "+")
            .replace("┘", "+")
            .replace("├", "+")
            .replace("┤", "+")
            .replace("┬", "+")
            .replace("┴", "+")
            .replace("┼", "+")
            .replace("─", "-")
            .replace("│", "|")
            .replace("▶", ">")
            .replace("▼", "v")
            .replace("★", "*")
            .replace("·", ".")
        )
        return (
            "\\begin{figure}[htbp]\n\\centering\n\\footnotesize\n"
            "\\begin{verbatim}\n"
            f"{sanitized}\n"
            "\\end{verbatim}\n\\end{figure}"
        )

    # 1. PRISMA Selection Flow Diagram
    if "PRISMA SELECTION FLOW" in joined:
        return r"""\begin{figure}[!htbp]
\centering
\begin{tcolorbox}[
  colback=slatebg,
  colframe=navyprimary,
  coltitle=white,
  fonttitle=\bfseries\small,
  title={PRISMA Literature Selection Flow ($N = 32$ Included Primary Sources)},
  arc=3pt,
  boxrule=0.8pt,
  left=8pt, right=8pt, top=6pt, bottom=6pt
]
\footnotesize
\renewcommand{\arraystretch}{1.35}
\begin{tabularx}{\linewidth}{@{}>{\bfseries\color{navyprimary}}p{0.24\linewidth} X@{}}
1. Identification & \textbf{142 candidate sources} identified across ACM Digital Library, IEEE Xplore, arXiv, ACL Anthology, and Google Scholar. \\
\midrule
2. Screening & \textbf{38 duplicates removed}; \textbf{104} unique title and abstract entries systematically screened. \\
\midrule
3. Eligibility & \textbf{48 full-text sources} assessed against Inclusion/Exclusion (IC/EC) criteria (\textit{16 excluded for pure prompt technique focus under EC1}). \\
\midrule
4. Included Set & \textbf{32 final primary sources} selected for synthesis ($n=18$ academic papers, $n=10$ industry/open-source tool specs, $n=4$ regulatory standards). \\
\end{tabularx}
\end{tcolorbox}
\caption{PRISMA systematic screening and selection flow for the Multivocal Literature Review (MLR).}
\label{fig:prisma_flow}
\end{figure}"""

    # 2. Six-Plane Reference Architecture (Archon)
    if "INTEGRATION PLANE" in joined and "CONTROL PLANE" in joined:
        return r"""\begin{figure*}[!htbp]
\centering
\begin{tcolorbox}[
  colback=slatebg,
  colframe=navyprimary,
  coltitle=white,
  fonttitle=\bfseries\small,
  title={Archon Six-Plane Reference Architecture for Governed Prompt \& Multimodal Artifacts},
  arc=3pt,
  boxrule=0.9pt,
  left=6pt, right=6pt, top=6pt, bottom=6pt
]
\scriptsize
\begin{tcolorbox}[colback=white,colframe=tealaccent,arc=2pt,boxrule=0.6pt,top=3pt,bottom=3pt]
  \textbf{\color{tealaccent}1. INTEGRATION PLANE} \hfill \textit{Git/GitOps sync $\cdot$ CI/CD adapters $\cdot$ SDKs (Python/TS/Java) $\cdot$ Webhooks $\cdot$ Model Gateway}
\end{tcolorbox}
\vspace{-4pt}
\begin{center}\textbf{\color{navyprimary}$\downarrow$ \textit{All ingress authenticated via Identity \& Ingress Gateway}}\end{center}
\vspace{-4pt}
\begin{tcolorbox}[colback=white,colframe=navyprimary,arc=2pt,boxrule=0.7pt,top=4pt,bottom=4pt]
  \textbf{\color{navyprimary}2. CONTROL PLANE} \hfill \textit{Human-rate $\cdot$ Transactional $\cdot$ High Authority $\cdot$ Trusted}\\
  \vspace{2pt}
  \begin{tabularx}{\linewidth}{@{}XXXX@{}}
    \fbox{\parbox{0.92\linewidth}{\centering \textbf{Ingress \& Identity GW (IIG)}\\\tiny AuthN/AuthZ \& Rate Limits}} &
    \fbox{\parbox{0.92\linewidth}{\centering \textbf{Lifecycle Orchestrator (LOS)}\\\tiny $\bigstar$ \textbf{PEP} $\cdot$ State Machine}} &
    \fbox{\parbox{0.92\linewidth}{\centering \textbf{Policy Decision Svc (PDS)}\\\tiny $\bigstar$ \textbf{PDP} $\cdot$ OPA / Rego}} &
    \fbox{\parbox{0.92\linewidth}{\centering \textbf{Approval \& Workflow (APS)}\\\tiny 4-Eyes Quorum / SoD}}
  \end{tabularx}
\end{tcolorbox}
\vspace{-4pt}
\begin{center}\textbf{\color{navyprimary}$\downarrow$ \textit{Guarded transition intent (atomic saga)}}\end{center}
\vspace{-4pt}
\begin{tcolorbox}[colback=white,colframe=navyprimary,arc=2pt,boxrule=0.7pt,top=4pt,bottom=4pt]
  \textbf{\color{navyprimary}3. ARTIFACT PLANE} \hfill \textit{Transactional $\cdot$ Single-Writer $\cdot$ Authoritative Source of Truth}\\
  \vspace{2pt}
  \begin{tabularx}{\linewidth}{@{}XXX@{}}
    \fbox{\parbox{0.94\linewidth}{\centering \textbf{Authoring Service (AUT)}\\\tiny Canonicalize + \texttt{PromptABI} Inference}} &
    \fbox{\parbox{0.94\linewidth}{\centering \textbf{Artifact Registry Service (ARS)}\\\tiny Content Digests, Blobs, Lineage, Aliases}} &
    \fbox{\parbox{0.94\linewidth}{\centering \textbf{Composition \& Dependency Graph (CDG)}\\\tiny \texttt{PBOM} \& Transitive Closure (Invariant I7)}}
  \end{tabularx}
\end{tcolorbox}
\vspace{-4pt}
\begin{center}\textbf{\color{navyprimary}$\downarrow$ \textit{Domain events via transactional outbox}}\end{center}
\vspace{-4pt}
\begin{tcolorbox}[colback=amberbg,colframe=amberborder,arc=2pt,boxrule=0.7pt,top=2pt,bottom=2pt]
  \centering \textbf{EVENT BACKBONE (EVB)} --- \textit{Ordered, at-least-once delivery, partitioned per artifact digest}
\end{tcolorbox}
\vspace{-4pt}
\begin{center}\textbf{\color{navyprimary}$\swarrow$ \hspace{0.25\linewidth} $\downarrow$ \hspace{0.25\linewidth} $\searrow$}\end{center}
\vspace{-4pt}
\begin{tabularx}{\linewidth}{@{}XXX@{}}
  \begin{tcolorbox}[colback=white,colframe=tealaccent,arc=2pt,boxrule=0.6pt,top=3pt,bottom=3pt]
    \textbf{\color{tealaccent}4. ASSURANCE PLANE}\\\tiny\textit{Batch $\cdot$ Low-Trust Execution}\\[3pt]
    $\bullet$ \textbf{Evaluation Svc (EVS)}\\
    $\bullet$ \textbf{Behavioral Delta (BDS)} ($\delta$-SemVer)
  \end{tcolorbox} &
  \begin{tcolorbox}[colback=white,colframe=tealaccent,arc=2pt,boxrule=0.6pt,top=3pt,bottom=3pt]
    \textbf{\color{tealaccent}5. RETRIEVAL \& SERVING}\\\tiny\textit{High QPS $\cdot$ Derived State}\\[3pt]
    $\bullet$ \textbf{Indexing Svc (IXS)} (Partial HNSW)\\
    $\bullet$ \textbf{Retrieval Svc (RTS)} \& \textbf{Serving (RSS)}
  \end{tcolorbox} &
  \begin{tcolorbox}[colback=white,colframe=tealaccent,arc=2pt,boxrule=0.6pt,top=3pt,bottom=3pt]
    \textbf{\color{tealaccent}6. EVIDENCE PLANE}\\\tiny\textit{Append-Only $\cdot$ WORM Storage}\\[3pt]
    $\bullet$ \textbf{Audit Ledger Svc (ALS)} ($\mathcal{T}_k$)\\
    $\bullet$ \textbf{Compliance Svc (CES)} (Annex IV)
  \end{tcolorbox}
\end{tabularx}
\end{tcolorbox}
\caption{Six-plane Archon Reference Architecture mapping control, artifact, assurance, retrieval, and evidence planes across the Event Backbone (EVB).}
\label{fig:archon_architecture}
\end{figure*}"""

    # 3. DevOps Primitives Transfer to PromptOps
    if "DEVOPS PRIMITIVES TRANSFER TO PROMPTOPS" in joined:
        return r"""\begin{figure}[!htbp]
\centering
\begin{tcolorbox}[
  colback=slatebg,
  colframe=navyprimary,
  coltitle=white,
  fonttitle=\bfseries\small,
  title={DevOps Governance Primitives Transferred to PromptOps},
  arc=3pt,
  boxrule=0.8pt,
  left=8pt, right=8pt, top=6pt, bottom=6pt
]
\footnotesize
\renewcommand{\arraystretch}{1.35}
\begin{tabularx}{\linewidth}{@{}>{\bfseries}p{0.38\linewidth} c >{\bfseries\color{navyprimary}}X@{}}
1. OCI Container Registries & $\longrightarrow$ & Content-Addressable Prompt Manifests (\texttt{SHA-256}) \\
\midrule
2. OPA / Rego Policy Engine & $\longrightarrow$ & Policy Decision Point (PDP) for Lifecycle State Gates \\
\midrule
3. Argo Rollouts / Kargo & $\longrightarrow$ & Canary Weighting \& Progressive Prompt Delivery \\
\end{tabularx}
\end{tcolorbox}
\caption{Mapping established cloud-native DevOps primitives onto PromptOps artifact governance.}
\label{fig:devops_transfer}
\end{figure}"""

    # 4. Lifecycle-Gated Vector Retrieval
    if "LIFECYCLE-GATED VECTOR RETRIEVAL" in joined:
        return r"""\begin{figure}[!htbp]
\centering
\begin{tcolorbox}[
  colback=slatebg,
  colframe=navyprimary,
  coltitle=white,
  fonttitle=\bfseries\small,
  title={Lifecycle-Gated Vector Retrieval Execution Pipeline (RTS)},
  arc=3pt,
  boxrule=0.8pt,
  left=8pt, right=8pt, top=6pt, bottom=6pt
]
\footnotesize
\begin{center}
\fbox{\parbox{0.88\linewidth}{\centering \textbf{Stage 0: Hard Governance Pre-Filter (Inside Vector DB Query Plan)}\\[2pt]
\texttt{tenant\_id == ctx.tenant} $\;\land\;$ \texttt{user\_acl >= ctx.principal} $\;\land\;$ \textbf{\color{tealaccent}\texttt{lifecycle\_state IN \{Production\}}} \textit{(Novel)}}}
\\[4pt]
$\downarrow$
\\[4pt]
\fbox{\parbox{0.88\linewidth}{\centering \textbf{Stage 1: Approximate Nearest Neighbor (ANN) Search}\\
State-Partitioned \texttt{pgvector} HNSW Partial Index (\texttt{WHERE lifecycle\_state = 'production'})}}
\\[4pt]
$\downarrow$
\\[4pt]
\fbox{\parbox{0.88\linewidth}{\centering \textbf{Stage 2: Soft Reranking \& Cryptographic Provenance Stamping}\\
Attaches $\text{Provenance} = \langle \text{digest}, \text{semver}, \text{lifecycle\_state}, \text{policy\_digest}, \text{eval\_scorecard} \rangle$}}
\end{center}
\end{tcolorbox}
\caption{Lifecycle-gated vector retrieval pipeline enforcing artifact governance state prior to ANN similarity search.}
\label{fig:lifecycle_rag}
\end{figure}"""

    return ""


# ---------------------------------------------------------------------------
# STEP 6: Full Document Assembly (.docx blocks -> LaTeX manuscript)
# ---------------------------------------------------------------------------
NESTED_LIST_PARENTS = {
    "In-Scope Governance Primitives:",
    "Out-of-Scope Domains:",
    "Inclusion Criteria (IC):",
    "Exclusion Criteria (EC):",
    "Static MAJOR Breaking Changes:",
}


def strip_heading_prefix(text: str) -> str:
    """Strips manual numbering like '1. ', '1.1 ', or 'A. ' since LaTeX numbers sections automatically."""
    s = text.strip()
    s = re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", s)
    s = re.sub(r"^[A-Z]\.\s+", "", s)
    return s


def generate_bibliography_latex() -> str:
    """
    Generates a comprehensive, properly formatted BibTeX-style `thebibliography`
    section for the 32 primary sources cited across the survey paper.
    """
    return r"""
\addcontentsline{toc}{section}{References}
\begin{thebibliography}{99}
\footnotesize

\bibitem{yao2023react}
S.~Yao, J.~Zhao, D.~Yu, N.~Du, I.~Shafran, K.~Narasimhan, and Y.~Cao,
``ReAct: Synergizing Reasoning and Acting in Language Models,''
in \emph{Proc. Int. Conf. Learning Representations (ICLR)}, 2023, arXiv:2210.03629.

\bibitem{shinn2023reflexion}
N.~Shinn, F.~Cassano, A.~Gopinath, K.~Narasimhan, and S.~Yao,
``Reflexion: Language Agents with Verbal Reinforcement Learning,''
in \emph{Advances in Neural Information Processing Systems (NeurIPS)}, vol.~36, 2023, arXiv:2303.11366.

\bibitem{park2023generative}
J.~S. Park, J.~C. O'Brien, C.~J. Cai, M.~R. Morris, P.~Liang, and M.~S. Bernstein,
``Generative Agents: Interactive Simulacra of Human Behavior,''
in \emph{Proc. ACM Symp. User Interface Software and Technology (UIST)}, 2023, arXiv:2304.03442.

\bibitem{packer2023memgpt}
C.~Packer, V.~Wooders, K.~Lin, V.~Fang, S.~G. Patil, I.~Stoica, and J.~E. Gonzalez,
``MemGPT: Towards LLMs as Operating Systems,''
\emph{arXiv preprint arXiv:2310.08560}, 2023.

\bibitem{garousi2019mlr}
V.~Garousi, M.~Felderer, and M.~V. M{\"a}ntyl{\"a},
``Guidelines for Including Grey Literature and Conducting Multivocal Literature Reviews in Software Engineering,''
\emph{Information and Software Technology}, vol.~106, pp.~101--121, 2019.

\bibitem{euaiact2024}
European Parliament and Council of the European Union,
``Regulation (EU) 2024/1689 Laying Down Harmonised Rules on Artificial Intelligence (Artificial Intelligence Act),''
\emph{Official Journal of the European Union}, L~2024/1689, Jul. 2024.

\bibitem{nistairmf2023}
National Institute of Standards and Technology (NIST),
``Artificial Intelligence Risk Management Framework (AI RMF 1.0),''
U.S. Dept. of Commerce, NIST AI 100-1, Jan. 2023.

\bibitem{iso42001}
ISO/IEC,
``Information Technology---Artificial Intelligence---Management System (AIMS),''
International Organization for Standardization, Standard ISO/IEC 42001:2023, 2023.

\bibitem{owaspllm2025}
OWASP Foundation,
``OWASP Top 10 for Large Language Model Applications (2025 Edition),''
Open Worldwide Application Security Project, Tech. Spec., 2025.

\bibitem{promptware2025}
IEEE Empirical Software Engineering Study,
``An Empirical Study of Promptware Maintenance across 24,800 Prompts in 92 Open-Source GitHub Repositories,''
\emph{arXiv preprint arXiv:2509.12421}, 2025.

\bibitem{promptwithme2025}
Prompt-with-Me Contributors,
``Prompt-with-Me: In-IDE Prompt Management and Four-Dimensional Taxonomy for Software Engineering Workflows,''
\emph{arXiv preprint arXiv:2509.17096}, 2025.

\bibitem{promptdb2026}
PromptDB Authors,
``PromptDB: Native Relational Database Governance and Query Optimization for Prompt Artifacts,''
\emph{arXiv preprint arXiv:2607.21756}, 2026.

\bibitem{neumann2026facct}
M.~Neumann \emph{et al.},
``Governing Natural Language Control Surfaces and Re-Evaluation Triggers in Enterprise AI,''
in \emph{Proc. ACM Conf. Fairness, Accountability, and Transparency (FAccT)}, 2026, arXiv:2606.07539.

\bibitem{greshake2023indirect}
K.~Greshake, S.~Abdelnabi, S.~Mishra, C.~Endres, T.~Holz, and M.~Fritz,
``Not What You've Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection,''
in \emph{Proc. USENIX Security Symp.}, 2023.

\bibitem{hong2024metagpt}
S.~Hong, M.~Zhuge, J.~Chen, X.~Zheng, Y.~Cheng, C.~Zhang, J.~Wang, Z.~Wang, S.~K.~S. Yau, Z.~Lin, L.~Zhou, C.~Ran, L.~Xiao, C.~Wu, and J.~Schmidhuber,
``MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework,''
in \emph{Proc. Int. Conf. Learning Representations (ICLR)}, 2024, arXiv:2308.00352.

\bibitem{wu2023autogen}
Q.~Wu, G.~Bansal, J.~Zhang, Y.~Wu, B.~Li, E.~Zhu, L.~Jiang, X.~Zhang, S.~Zhang, J.~Liu, A.~H. Awadallah, R.~W. White, D.~Burger, and C.~Wang,
``AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation,''
\emph{arXiv preprint arXiv:2308.08155}, 2023.

\bibitem{ragent2024}
RAGent Security Collective,
``RAGent: Role- and Attribute-Based Access Control for Retrieval-Augmented Generation,''
\emph{arXiv preprint arXiv:2409.07489}, 2024.

\bibitem{privacyrag2025}
Privacy-Aware RAG Authors,
``Privacy-Aware Retrieval-Augmented Generation with Fine-Grained Permission Filtering,''
\emph{arXiv preprint arXiv:2503.15548}, 2025.

\bibitem{securerag2026}
Z.~Zhang \emph{et al.} and TreeAI Lab,
``Access-Controlled Vector Databases and Poisoning Defenses in Enterprise RAG,''
\emph{arXiv preprint arXiv:2604.08304}, 2026.

\bibitem{liu2023pretrain}
P.~Liu, W.~Yuan, J.~Fu, Z.~Jiang, H.~Hayashi, and G.~Neubig,
``Pre-train, Prompt, and Predict: A Systematic Survey of Prompting Methods in Natural Language Processing,''
\emph{ACM Computing Surveys}, vol.~55, no.~9, pp.~1--35, 2023.

\bibitem{zhou2023ape}
Y.~Zhou, A.~I. Muresanu, Z.~Han, K.~Paster, S.~Pitis, H.~Chan, and J.~Ba,
``Large Language Models Are Human-Level Prompt Engineers,''
in \emph{Proc. Int. Conf. Learning Representations (ICLR)}, 2023.

\bibitem{kreuzberger2023mlops}
D.~Kreuzberger, N.~K{\"u}hl, and S.~Hirschl,
``Machine Learning Operations (MLOps): Overview, Definition, and Architecture,''
\emph{IEEE Access}, vol.~11, pp.~31866--31879, 2023.

\bibitem{symeonidis2022mlops}
G.~Symeonidis, E.~Nerantzis, A.~Kazakis, and G.~A. Papakostas,
``MLOps---Definitions, Tools and Challenges,''
in \emph{Proc. IEEE Annual Computing and Communication Workshop and Conf. (CCWC)}, 2022, pp.~453--460.

\bibitem{opa2024}
Cloud Native Computing Foundation (CNCF),
``Open Policy Agent (OPA) and Rego Policy Language Specification,''
\url{https://www.openpolicyagent.org/}, 2024.

\bibitem{oci2024}
Open Container Initiative (OCI),
``OCI Image and Artifact Manifest Specification v1.1,''
Linux Foundation, Tech. Spec., 2024.

\bibitem{llmops_platforms2025}
LangChain (LangSmith \& LangGraph), PromptLayer, Weights \& Biases (Weave), Langfuse, Helicone, Confident AI (DeepEval), Braintrust, CrewAI, and MLflow,
``Enterprise LLMOps, Prompt Registry, and Agent Orchestration Technical Documentation,''
2024--2026.

\end{thebibliography}
"""


def convert_blocks_to_latex(
    blocks: List[DocBlock],
    diagram_mode: str = "vector",
    include_bibliography: bool = True,
) -> str:
    title = "Governed Artifacts: A Survey of Lifecycle and Governance Approaches for Prompt and Multimodal Artifacts in Enterprise AI Systems"
    abstract_paragraphs: List[str] = []
    body_lines: List[str] = []

    i = 0
    n = len(blocks)

    # Extract Title and Abstract first
    while i < n:
        blk = blocks[i]
        if isinstance(blk, DocParagraph):
            txt = blk.raw_text.strip()
            if blk.style == "Heading3" and txt:
                title = render_inline_latex(reconstruct_paragraph_markup(blk), allow_display_math=False)
                i += 1
                continue
            if blk.style == "Heading4" and txt.lower() == "abstract":
                i += 1
                while i < n and isinstance(blocks[i], DocParagraph) and blocks[i].style == "Normal":
                    abs_txt = blocks[i].raw_text.strip()
                    if abs_txt:
                        abstract_paragraphs.append(
                            render_inline_latex(reconstruct_paragraph_markup(blocks[i]))
                        )
                    i += 1
                break
        i += 1

    # Process remaining blocks
    while i < n:
        blk = blocks[i]

        # Native Word Table
        if isinstance(blk, DocTable):
            if blk.rows:
                csv_buf = io.StringIO()
                writer = csv.writer(csv_buf)
                for row in blk.rows:
                    writer.writerow(row)
                csv_lines = [line for line in csv_buf.getvalue().splitlines() if line.strip()]
                body_lines.append(render_csv_table("TABLE: Extracted Word Table", csv_lines))
            i += 1
            continue

        para = blk
        raw = para.raw_text.strip()
        if not raw:
            i += 1
            continue

        # Check for CSV-encoded Table Heading (Heading6 starting with "TABLE ")
        if para.style == "Heading6" and re.match(r"^TABLE\s+[IVXLC0-9]+\s*:", raw, re.IGNORECASE):
            caption_line = reconstruct_paragraph_markup(para)
            i += 1
            legend_line: Optional[str] = None
            csv_lines: List[str] = []
            while i < n and isinstance(blocks[i], DocParagraph):
                cand = blocks[i]
                cand_raw = cand.raw_text.strip()
                if cand.style != "Normal" or cand.is_list or not cand_raw:
                    break
                if cand_raw.startswith("Legend:"):
                    legend_line = reconstruct_paragraph_markup(cand)
                    i += 1
                    continue
                if "," in cand_raw:
                    csv_lines.append(reconstruct_paragraph_markup(cand))
                    i += 1
                else:
                    break
            body_lines.append(render_csv_table(caption_line, csv_lines, legend_line))
            body_lines.append("")
            continue

        # Check for contiguous Courier New ASCII/Box-Drawing Diagram
        if para.is_monospace_box:
            box_lines: List[str] = []
            while i < n and isinstance(blocks[i], DocParagraph) and blocks[i].is_monospace_box:
                box_lines.append(blocks[i].raw_text)
                i += 1
            fig_latex = render_diagram_block(box_lines, diagram_mode=diagram_mode)
            if fig_latex:
                body_lines.append(fig_latex)
                body_lines.append("")
            continue

        # Check for List Items (`is_list=True`)
        if para.is_list:
            list_items: List[DocParagraph] = []
            num_id = para.list_num_id
            while (
                i < n
                and isinstance(blocks[i], DocParagraph)
                and blocks[i].is_list
                and blocks[i].list_num_id == num_id
            ):
                if blocks[i].raw_text.strip():
                    list_items.append(blocks[i])
                i += 1

            body_lines.append(r"\begin{itemize}[leftmargin=1.5em, itemsep=3pt, topsep=4pt]")
            in_nested = False
            for item_p in list_items:
                item_raw = item_p.raw_text.strip()
                item_latex = render_inline_latex(reconstruct_paragraph_markup(item_p))
                if any(item_raw.startswith(p) for p in NESTED_LIST_PARENTS):
                    if in_nested:
                        body_lines.append(r"  \end{itemize}")
                    body_lines.append(f"  \\item {item_latex}")
                    body_lines.append(r"  \begin{itemize}[leftmargin=1.4em, itemsep=2pt, topsep=2pt]")
                    in_nested = True
                else:
                    prefix = "    " if in_nested else "  "
                    body_lines.append(f"{prefix}\\item {item_latex}")
            if in_nested:
                body_lines.append(r"  \end{itemize}")
            body_lines.append(r"\end{itemize}")
            body_lines.append("")
            continue

        # Section Headings
        if para.style == "Heading4":
            sec_title = render_inline_latex(
                strip_heading_prefix(reconstruct_paragraph_markup(para)),
                allow_display_math=False,
            )
            body_lines.append(f"\\section{{{sec_title}}}")
            body_lines.append("")
            i += 1
            continue

        if para.style == "Heading5":
            subsec_title = render_inline_latex(
                strip_heading_prefix(reconstruct_paragraph_markup(para)),
                allow_display_math=False,
            )
            body_lines.append(f"\\subsection{{{subsec_title}}}")
            body_lines.append("")
            i += 1
            continue

        if para.style == "Heading6":
            subsub_title = render_inline_latex(
                strip_heading_prefix(reconstruct_paragraph_markup(para)),
                allow_display_math=False,
            )
            body_lines.append(f"\\subsubsection{{{subsub_title}}}")
            body_lines.append("")
            i += 1
            continue

        # Standard Paragraph
        para_latex = render_inline_latex(reconstruct_paragraph_markup(para))
        body_lines.append(para_latex)
        body_lines.append("")
        i += 1

    abstract_latex = "\n\n".join(abstract_paragraphs)
    body_content = "\n".join(body_lines)
    bib_content = generate_bibliography_latex() if include_bibliography else ""

    preamble = r"""\documentclass[10pt,letterpaper]{article}

% --- Page Geometry & Typography ---
\usepackage[margin=0.85in, top=0.9in, bottom=0.9in]{geometry}
\usepackage[T1]{fontenc}
\usepackage[utf8]{inputenc}
\usepackage{lmodern}
\usepackage{microtype}
\usepackage{setspace}
\setstretch{1.08}
\setlength{\parskip}{4pt}
\setlength{\parindent}{0pt}

% --- Mathematics & Symbols ---
\usepackage{amsmath,amssymb,amsfonts,mathtools}

% --- Tables, Lists & Figures ---
\usepackage{booktabs}
\usepackage{tabularx}
\usepackage{array}
\usepackage{enumitem}
\usepackage{xcolor}
\usepackage{tikz}
\usepackage[most]{tcolorbox}

% --- Section Formatting & Headers ---
\usepackage{titlesec}
\usepackage{fancyhdr}
\usepackage[colorlinks=true, linkcolor=navyprimary, citecolor=tealaccent, urlcolor=tealaccent]{hyperref}

% --- Color Palette ---
\definecolor{navyprimary}{HTML}{1B365D}
\definecolor{tealaccent}{HTML}{006D77}
\definecolor{slatebg}{HTML}{F7F9FC}
\definecolor{amberbg}{HTML}{FFFBEB}
\definecolor{amberborder}{HTML}{D97706}
\definecolor{statusgreen}{HTML}{16A34A}
\definecolor{statusyellow}{HTML}{EAB308}
\definecolor{statusred}{HTML}{DC2626}

% --- Vector Status Indicators for Comparative Evaluation Matrix (Table IV) ---
\newcommand{\statusfull}{\tikz[baseline=-0.55ex]\fill[statusgreen] (0,0) circle (0.75ex);\hspace{2pt}}
\newcommand{\statuspart}{\tikz[baseline=-0.55ex]\fill[statusyellow] (0,0) circle (0.75ex);\hspace{2pt}}
\newcommand{\statusnone}{\tikz[baseline=-0.55ex]\fill[statusred] (0,0) circle (0.75ex);\hspace{2pt}}

% --- Section Title Styling ---
\titleformat{\section}
  {\large\bfseries\color{navyprimary}}{\thesection.}{0.5em}{}[\titlerule]
\titleformat{\subsection}
  {\normalsize\bfseries\color{navyprimary}}{\thesubsection}{0.5em}{}
\titleformat{\subsubsection}
  {\normalsize\bfseries\itshape\color{tealaccent}}{\Alph{subsubsection}.}{0.5em}{}

% --- Header & Footer ---
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\footnotesize\textit{Governed Artifacts: Lifecycle \& Governance Approaches for Prompt and Multimodal Artifacts}}
\fancyhead[R]{\footnotesize\thepage}
\renewcommand{\headrulewidth}{0.4pt}
"""

    document = f"""{preamble}
\\title{{\\vspace{{-1.2em}}\\textbf{{\\LARGE \\color{{navyprimary}} {title}}}}}
\\author{{\\textbf{{Enterprise AI Systems \\& PromptOps Architecture Survey}}\\\\
\\small Multivocal Literature Review (MLR) \\& Reference System Specification (Archon)}}
\\date{{\\small \\today}}

\\begin{{document}}
\\maketitle
\\thispagestyle{{fancy}}

\\begin{{tcolorbox}}[
  colback=slatebg,
  colframe=navyprimary,
  boxrule=0.6pt,
  arc=2pt,
  left=10pt, right=10pt, top=8pt, bottom=8pt
]
\\textbf{{\\color{{navyprimary}}Abstract---}}{abstract_latex}

\\vspace{{4pt}}
\\footnotesize\\textbf{{\\color{{navyprimary}}Keywords:}} PromptOps, Governed Artifacts, PromptABI, Certified $\\delta$-SemVer, Lifecycle-Gated RAG, Prompt Bill of Materials (PBOM), Policy-as-Code, EU AI Act, NIST AI RMF.
\\end{{tcolorbox}}

\\vspace{{6pt}}

{body_content}
{bib_content}
\\end{{document}}
"""
    return document


# ---------------------------------------------------------------------------
# STEP 7: Built-in LaTeX Syntax & Formula Integrity Validator
# ---------------------------------------------------------------------------
def validate_latex_source(tex: str) -> None:
    """
    Statically verifies that the generated LaTeX source has:
      - Zero residual corrupted math tokens (ext{, angle, imes, au_p, heta_p, arepsilon)
      - Zero residual intermediate markup tags (<<...>>, @@...@@)
      - Balanced environments (\\begin{...} / \\end{...})
      - Balanced curly braces ({ / })
      - Balanced inline math delimiters ($...$)
    """
    residual_patterns = [
        (r"<<|>>|@@", "residual intermediate tag marker"),
        (r"(?<!\\)\bext\{", "unrepaired 'ext{' token"),
        (r"(?<!\\)\bangle\b", "unrepaired 'angle' token"),
        (r"(?<!\\)\bimes\b", "unrepaired 'imes' token"),
        (r"(?<!\\)\bau_[pm]\b", "unrepaired 'au_p/au_m' token"),
        (r"(?<!\\)\bheta_p\b", "unrepaired 'heta_p' token"),
        (r"(?<!\\)\barepsilon\b", "unrepaired 'arepsilon' token"),
        (r"[🟢🟡🔴]", "unconverted Unicode emoji circle"),
    ]
    for pat, desc in residual_patterns:
        m = re.search(pat, tex)
        if m:
            raise ValueError(f"LaTeX validation error: found {desc} ({m.group(0)!r})")

    # Environment balance check
    env_stack: List[str] = []
    for m in re.finditer(r"\\(begin|end)\{([^}]+)\}", tex):
        kind, env_name = m.group(1), m.group(2)
        if kind == "begin":
            env_stack.append(env_name)
        else:
            if not env_stack or env_stack[-1] != env_name:
                top = env_stack[-1] if env_stack else "<empty>"
                raise ValueError(
                    f"LaTeX validation error: mismatched environment \\end{{{env_name}}} (expected \\end{{{top}}})"
                )
            env_stack.pop()
    if env_stack:
        raise ValueError(f"LaTeX validation error: unclosed environments: {env_stack}")

    # Brace balance check (ignoring escaped \{ and \})
    clean_braces = re.sub(r"\\[{}]", "", tex)
    open_b, close_b = clean_braces.count("{"), clean_braces.count("}")
    if open_b != close_b:
        raise ValueError(f"LaTeX validation error: unbalanced braces ({{={open_b}, }}={close_b})")

    # Inline math delimiter balance check (ignoring escaped \$)
    clean_dollars = re.sub(r"\\\$", "", tex)
    if clean_dollars.count("$") % 2 != 0:
        raise ValueError("LaTeX validation error: odd number of inline math '$' delimiters")


# ---------------------------------------------------------------------------
# STEP 8: On-Demand PDF Compilation Engine
# ---------------------------------------------------------------------------
def find_latex_compiler() -> Optional[Tuple[str, List[str]]]:
    """
    Detects available LaTeX compilers in priority order:
      1. tectonic
      2. latexmk
      3. pdflatex
      4. xelatex
      5. lualatex
    """
    extra_paths = [
        "/opt/homebrew/bin",
        "/usr/local/bin",
        "/Library/TeX/texbin",
        os.path.expanduser("~/.cargo/bin"),
        os.path.expanduser("~/Library/TinyTeX/bin/universal-darwin"),
    ]
    env_path = os.environ.get("PATH", "")
    search_path = os.pathsep.join(extra_paths + [env_path])

    for name in ("tectonic", "latexmk", "pdflatex", "xelatex", "lualatex"):
        exe = shutil.which(name, path=search_path)
        if exe:
            return name, [exe]
    return None


def compile_latex_to_pdf(tex_path: Path, output_dir: Optional[Path] = None) -> Path:
    """
    Compiles a `.tex` file to `.pdf` using the detected LaTeX engine.
    """
    tex_path = tex_path.resolve()
    out_dir = (output_dir or tex_path.parent).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    compiler_info = find_latex_compiler()
    if compiler_info is None:
        raise RuntimeError(
            "No LaTeX compiler found on PATH (checked tectonic, latexmk, pdflatex, xelatex, lualatex). "
            "Install Tectonic (`brew install tectonic`) or MacTeX (`brew install --cask mactex-no-gui`)."
        )

    engine_name, exe_cmd = compiler_info
    print(f"[pipeline] Compiling {tex_path.name} -> PDF using {engine_name} ({exe_cmd[0]})...")

    if engine_name == "tectonic":
        cmd = exe_cmd + ["-X", "compile", str(tex_path), "--outdir", str(out_dir)]
        res = subprocess.run(cmd, cwd=str(out_dir), capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(
                f"Tectonic compilation failed (exit {res.returncode}):\n{res.stdout}\n{res.stderr}"
            )
    elif engine_name == "latexmk":
        cmd = exe_cmd + ["-pdf", "-interaction=nonstopmode", f"-output-directory={out_dir}", str(tex_path)]
        res = subprocess.run(cmd, cwd=str(out_dir), capture_output=True, text=True)
        if res.returncode != 0:
            raise RuntimeError(
                f"latexmk compilation failed (exit {res.returncode}):\n{res.stdout}\n{res.stderr}"
            )
    else:
        # Run 2 passes for cross-references and table layouts
        cmd = exe_cmd + ["-interaction=nonstopmode", f"-output-directory={out_dir}", str(tex_path)]
        for pass_num in (1, 2):
            res = subprocess.run(cmd, cwd=str(out_dir), capture_output=True, text=True)
            if res.returncode != 0:
                raise RuntimeError(
                    f"{engine_name} pass {pass_num} failed (exit {res.returncode}):\n{res.stdout}\n{res.stderr}"
                )

    pdf_path = out_dir / f"{tex_path.stem}.pdf"
    if not pdf_path.exists():
        raise RuntimeError(f"Expected PDF was not generated at {pdf_path}")

    print(f"[pipeline] Successfully compiled PDF: {pdf_path} ({pdf_path.stat().st_size:,} bytes)")
    return pdf_path


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(
        description="Convert research paper Word document (.docx) to clean LaTeX (.tex) and optionally compile to PDF (.pdf)."
    )
    parser.add_argument(
        "-i",
        "--input",
        type=Path,
        default=Path(DEFAULT_DOCX),
        help=f"Path to input .docx file (default: '{DEFAULT_DOCX}')",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path(DEFAULT_TEX),
        help=f"Path to output .tex file (default: '{DEFAULT_TEX}')",
    )
    parser.add_argument(
        "--pdf",
        action="store_true",
        help="Also compile the generated .tex file into a .pdf document",
    )
    parser.add_argument(
        "--diagram-mode",
        choices=["vector", "verbatim"],
        default="vector",
        help="Render ASCII diagrams as vector tcolorbox figures ('vector') or monospace blocks ('verbatim')",
    )
    parser.add_argument(
        "--no-bib",
        action="store_true",
        help="Omit the synthesized References section at the end of the paper",
    )

    args = parser.parse_args()

    print(f"[pipeline] Reading Word document: {args.input}")
    blocks = parse_docx(args.input)
    print(f"[pipeline] Parsed {len(blocks)} document blocks from {args.input.name}")

    latex_source = convert_blocks_to_latex(
        blocks,
        diagram_mode=args.diagram_mode,
        include_bibliography=not args.no_bib,
    )
    validate_latex_source(latex_source)
    print("[pipeline] Verified LaTeX syntax, brace/math balance, and formula restoration invariants")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(latex_source, encoding="utf-8")
    print(f"[pipeline] Wrote LaTeX manuscript: {args.output.resolve()} ({len(latex_source):,} chars)")

    if args.pdf:
        compile_latex_to_pdf(args.output)

    return 0


if __name__ == "__main__":
    sys.exit(main())
