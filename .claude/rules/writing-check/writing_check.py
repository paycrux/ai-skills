#!/usr/bin/env python3
"""Flag the parts of ~/.claude/rules/writing.md that a pattern can see.

Usage: writing_check.py [--slack] FILE...   (.md, .html; anything else is read as markdown)
Output: one line per violation, `path:line  rule  content`. Exit 0 clean, 1 violations, 2 usage error.
--slack adds the "Drafts to paste into Slack" rules (no code blocks, no lists).
Sentence length is counted per source line, so a sentence hard-wrapped over lines is not seen whole.
"""

import argparse
import html
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

FILLER = ["전반적으로", "등을 개선", "안정성 향상", "가독성 향상", "코드 정리", "리팩터링 진행", "로직 수정", "기능 보완"]
CATCH_ALL_HEADINGS = {"기타", "새로 드러난 것", "남은 것", "표 보충"}
MAX_SENTENCE_WORDS = 25

RANGE_TILDE = re.compile(r"\d\s*~\s*\d")
NUMBER_WITH_UNIT = re.compile(r"\d+(?:[.,]\d+)?\s*(?:%|만\s*명|명|회|번|초|ms|개|건|일|px|pt)")
SLASH_JOINED = re.compile(r"\d+(?:[.,]\d+)?\s*(?:%|만\s*명|명|회|번|초)\s*/\s*[^\s/\d]{0,8}\s*\d")
ROT_LABEL = re.compile(
    r"\((?:문제|목표|항목|단계)\s*\d+\)"
    r"|\(\d{1,2}[-/.]\d{1,2}\s*(?:발견|기준|확인|추가)\)"
    r"|(?:상태|수치|값)는\s.*기준\.?\s*$"
)
HEAVY_WORD = re.compile(
    r"에\s?있어서|되어[지진질집졌져]|하는\s?것이\s?가능|[을를]\s?(?:진행|수행)(?:하|했|한|합|해|중)|에\s?의(?:해|하여|한)"
)
CODE_MARK = "\x00"
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+|<br\s*/?>|\x00")
CELL_CHAIN = re.compile(r"\d[^|<→]{0,15}→[^|<→]{0,10}\d")
INLINE_CODE = re.compile(r"`[^`]*`")
LIST_ITEM = re.compile(r"^\s*(?:[-*•·]|\d+[.)])\s+")
BLOCKQUOTE = re.compile(r"^\s{0,3}(?:>\s?)+")
MD_HEADING = re.compile(r"^\s{0,3}#{1,6}\s+(.*?)\s*#*\s*$")


class Report:
    def __init__(self, path):
        self.path = path
        self.items = []

    def add(self, line, rule, content):
        content = " ".join(content.replace(CODE_MARK, " ").split()) or "(empty)"
        self.items.append((line, rule, content[:120]))


def check_prose(report, line_no, text):
    if RANGE_TILDE.search(text):
        report.add(line_no, "range-tilde", text)
    if any(word in text for word in FILLER):
        report.add(line_no, "filler", text)
    if "·" in text and sum(1 for part in text.split("·") if NUMBER_WITH_UNIT.search(part)) >= 2:
        report.add(line_no, "dot-joined", text)
    if SLASH_JOINED.search(text):
        report.add(line_no, "slash-joined", text)
    if ROT_LABEL.search(text):
        report.add(line_no, "rot-label", text)
    if HEAVY_WORD.search(text):
        report.add(line_no, "heavy-word", text)


def check_sentences(report, line_no, text):
    body = LIST_ITEM.sub("", text)
    for sentence in SENTENCE_BREAK.split(body):
        if len(sentence.split()) > MAX_SENTENCE_WORDS:
            report.add(line_no, "long-sentence", sentence)


def check_heading(report, line_no, text):
    text = text.strip()
    if text in CATCH_ALL_HEADINGS:
        report.add(line_no, "catch-all-heading", text)
    if text.endswith("?"):
        report.add(line_no, "question-heading", text)


def check_cells(report, line_no, cells):
    for index, cell in enumerate(cells):
        if index > 0 and not cell.strip():
            report.add(line_no, "empty-cell", "")
        if CELL_CHAIN.search(cell):
            report.add(line_no, "cell-chain", cell)


def split_row(line):
    body = line.strip()
    body = body[1:] if body.startswith("|") else body
    body = body[:-1] if body.endswith("|") else body
    return [cell.strip() for cell in re.split(r"(?<!\\)\|", body)]


def check_markdown(report, text, slack):
    in_fence = False
    in_frontmatter = text.startswith("---\n")
    for line_no, raw in enumerate(text.splitlines(), 1):
        if in_frontmatter:
            if line_no > 1 and raw.strip() == "---":
                in_frontmatter = False
            continue
        if raw.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            if slack:
                report.add(line_no, "slack-code-block", raw)
            continue
        if in_fence:
            continue
        masked = BLOCKQUOTE.sub("", INLINE_CODE.sub(CODE_MARK, raw))
        line = INLINE_CODE.sub("", raw)
        heading = MD_HEADING.match(line)
        if heading:
            check_heading(report, line_no, heading.group(1))
            check_prose(report, line_no, heading.group(1))
            continue
        line = BLOCKQUOTE.sub("", line)
        if masked.lstrip().startswith("|"):
            if re.match(r"^\s+\|", masked):
                report.add(line_no, "indented-table", raw)
            cells = split_row(masked)
            if all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells if cell):
                continue
            check_cells(report, line_no, cells)
            for cell in cells:
                check_prose(report, line_no, cell.replace(CODE_MARK, ""))
            continue
        if slack and LIST_ITEM.match(line):
            report.add(line_no, "slack-list", raw)
        check_prose(report, line_no, line)
        check_sentences(report, line_no, line)


class PageParser(HTMLParser):
    SKIP = {"style", "script", "svg", "code", "pre", "template"}
    BREAK = {"br", "p", "div", "li", "tr", "section", "header", "footer", "small"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.lines = {}
        self.headings = []
        self.rows = []
        self.row = None
        self.cell = None
        self.heading = None

    def mark_break(self, tag):
        line = self.getpos()[0]
        if tag in self.BREAK and not self.skip_depth and line in self.lines:
            self.lines[line] += CODE_MARK

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip_depth += 1
        self.mark_break(tag)
        line = self.getpos()[0]
        if tag == "tr":
            self.row = (line, [])
        elif tag in ("td", "th") and self.row is not None:
            self.cell = [line, ""]
        elif re.fullmatch(r"h[1-6]", tag):
            self.heading = [line, ""]
        elif tag == "br" and self.cell is not None:
            self.cell[1] += " "

    def handle_startendtag(self, tag, attrs):
        if tag not in self.SKIP:
            self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip_depth:
            self.skip_depth -= 1
            return
        self.mark_break(tag)
        if tag in ("td", "th") and self.cell is not None and self.row is not None:
            self.row[1].append(self.cell[1])
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        elif re.fullmatch(r"h[1-6]", tag) and self.heading is not None:
            self.headings.append(tuple(self.heading))
            self.heading = None

    def handle_data(self, data):
        if self.skip_depth:
            return
        line = self.getpos()[0]
        for offset, part in enumerate(data.split("\n")):
            if part.strip():
                self.lines[line + offset] = self.lines.get(line + offset, "") + part
        if self.cell is not None:
            self.cell[1] += data
        if self.heading is not None:
            self.heading[1] += data


def check_html(report, text):
    parser = PageParser()
    parser.feed(text)
    parser.close()
    for line, heading in parser.headings:
        check_heading(report, line, html.unescape(heading))
    rows = {}
    for line, cells in parser.rows:
        rows.setdefault(line, []).append(cells)
    for line_no in sorted(set(parser.lines) | set(rows)):
        if line_no in rows:
            for cells in rows[line_no]:
                for cell in cells:
                    check_prose(report, line_no, cell)
                check_cells(report, line_no, cells)
        else:
            check_prose(report, line_no, parser.lines[line_no])
            check_sentences(report, line_no, parser.lines[line_no])


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--slack", action="store_true", help="apply the Slack draft rules")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args(argv)

    found = False
    for name in args.files:
        path = Path(name)
        if not path.is_file():
            print(f"writing_check: no such file: {name}", file=sys.stderr)
            return 2
        text = path.read_text(encoding="utf-8", errors="replace")
        report = Report(name)
        if path.suffix.lower() in (".html", ".htm"):
            check_html(report, text)
        else:
            check_markdown(report, text, args.slack)
        for line, rule, content in sorted(report.items, key=lambda item: item[0]):
            print(f"{name}:{line}  {rule}  {content}")
            found = True
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
