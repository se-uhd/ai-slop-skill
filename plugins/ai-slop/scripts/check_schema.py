"""check_schema.py: the schema of the files of ai-slop, for lint_markdown.py.

The kinds of findings for `ai-slop-report.md` and `WRITING.md`:

  violation-block-without-label `ai-slop-report.md`: a `#### Violation N`
                                block lacks one of the four labels
                                (`**Rule:**`, `**Location:**`, `**Quote:**`,
                                `**Suggested change:**`). The heading
                                `#### Issue N` of the review reports of
                                releases up to 2026-12_rev16 counts as well.
  top-level-heading-after-title `WRITING.md`: a level-1 heading after the
                                title. A WRITING.md is recognized by its
                                title, which `/ai-slop:install-project-writing-rules`
                                writes as "Writing rules for this project".

The linter (`lint_markdown.py`, synced from pymarkdown-skill) loads this
file via importlib and calls `check_schema(text, path)` at lint time.
"""
import re

SKILL_NAME = "ai-slop"

REPORT_H1_BODY = "AI Slop Review"
WRITING_H1_BODY = "Writing rules for this project"
VIOLATION_LABELS = ("**Rule:**", "**Location:**", "**Quote:**", "**Suggested change:**")

# `Issue` is the heading of the review reports up to 2026-12_rev16.
VIOLATION_HEADER_RE = re.compile(r'^####\s+(?:Violation|Issue)\s+\d+')
HEADING_RE = re.compile(r'^(#{1,6})\s+(.*)$')
FENCE_OPENER_RE = re.compile(r'^(`{3,})')
FENCE_CLOSER_RE = re.compile(r'^(`{3,})\s*$')


def check_schema(text, path):
    findings = []
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines = lines[:-1]

    headings = []
    in_fence = None
    in_frontmatter = False
    if lines and lines[0].strip() == '---':
        in_frontmatter = True

    violation_blocks = []
    current_violation = None
    is_report = False
    is_writing = False

    for i, line in enumerate(lines, 1):
        if in_frontmatter:
            if i > 1 and line.strip() == '---':
                in_frontmatter = False
            continue
        if in_fence is not None:
            m = FENCE_CLOSER_RE.match(line)
            if m and len(m.group(1)) >= in_fence:
                in_fence = None
            continue
        m = FENCE_OPENER_RE.match(line)
        if m:
            in_fence = len(m.group(1))
            continue

        hm = HEADING_RE.match(line)
        if hm:
            level = len(hm.group(1))
            body = hm.group(2).rstrip().rstrip('#').rstrip()
            headings.append((i, level, body))
            if level == 1 and not (is_report or is_writing):
                if body == REPORT_H1_BODY:
                    is_report = True
                elif body == WRITING_H1_BODY:
                    is_writing = True
            if VIOLATION_HEADER_RE.match(line):
                if current_violation is not None:
                    violation_blocks.append(current_violation)
                current_violation = (i, [])
            else:
                if current_violation is not None:
                    violation_blocks.append(current_violation)
                    current_violation = None
            continue

        if current_violation is not None:
            current_violation[1].append(line)

    if current_violation is not None:
        violation_blocks.append(current_violation)

    if is_report:
        for header_line, content in violation_blocks:
            joined = '\n'.join(content)
            for label in VIOLATION_LABELS:
                if label not in joined:
                    findings.append((
                        header_line, 'violation-block-without-label',
                        f'Violation block is missing {label}',
                    ))

    if is_writing:
        for ln, _, _ in [h for h in headings if h[1] == 1][1:]:
            findings.append((
                ln, 'top-level-heading-after-title',
                'a level-1 heading after the title of WRITING.md',
            ))

    return findings
