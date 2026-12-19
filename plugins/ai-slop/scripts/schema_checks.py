"""schema_checks.py: ai-slop schema rules consumed by lint_markdown.py.

The checks against `ai-slop-report.md` and `WRITING.md`:

  issue-block-missing-label     `ai-slop-report.md`: a `#### Issue N`
                                block, or a `#### Finding N` block of an
                                older report, is missing one of the four labels
                                (`**Rule:**`, `**Location:**`, `**Quote:**`,
                                `**Suggested change:**`). A report from a
                                release before 2026-12_rev13 has
                                `**Suggested revision:**` in place of the last.
  writing-md-structure          `WRITING.md`: an H1 after the title. A
                                WRITING.md is recognized by its H1, which
                                `/ai-slop:writing` writes as "Writing rules for
                                this project" (older files have "paper").
                                Older files also have a section with the AI
                                trope catalog, which the check accepts.

The linter (`lint_markdown.py`, synced from pymarkdown-skill) loads this
file via importlib and calls `schema_findings(text, path)` at lint time.
"""
import re

SKILL_NAME = "ai-slop"

REPORT_H1_BODY = "AI Slop Review"
WRITING_H1_BODIES = ("Writing rules for this project", "Writing rules for this paper")
# Each tuple holds the label of an issue block and its names in older reports.
ISSUE_LABELS = (
    ("**Rule:**",),
    ("**Location:**",),
    ("**Quote:**",),
    ("**Suggested change:**", "**Suggested revision:**"),
)

# A report from a release before 2026-12_rev11 has `#### Finding N` blocks.
ISSUE_HEADER_RE = re.compile(r'^####\s+(?:Issue|Finding)\s+\d+')
HEADING_RE = re.compile(r'^(#{1,6})\s+(.*)$')
FENCE_OPENER_RE = re.compile(r'^(`{3,})')
FENCE_CLOSER_RE = re.compile(r'^(`{3,})\s*$')


def schema_findings(text, path):
    issues = []
    lines = text.split('\n')
    if lines and lines[-1] == '':
        lines = lines[:-1]

    headings = []
    in_fence = None
    in_frontmatter = False
    if lines and lines[0].strip() == '---':
        in_frontmatter = True

    issue_blocks = []
    current_issue = None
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
                elif body in WRITING_H1_BODIES:
                    is_writing = True
            if ISSUE_HEADER_RE.match(line):
                if current_issue is not None:
                    issue_blocks.append(current_issue)
                current_issue = (i, [])
            else:
                if current_issue is not None:
                    issue_blocks.append(current_issue)
                    current_issue = None
            continue

        if current_issue is not None:
            current_issue[1].append(line)

    if current_issue is not None:
        issue_blocks.append(current_issue)

    if is_report:
        for header_line, content in issue_blocks:
            joined = '\n'.join(content)
            for labels in ISSUE_LABELS:
                if not any(label in joined for label in labels):
                    issues.append((
                        header_line, 'issue-block-missing-label',
                        f'Issue block is missing {labels[0]}',
                    ))

    if is_writing:
        for ln, _, _ in [h for h in headings if h[1] == 1][1:]:
            issues.append((
                ln, 'writing-md-structure',
                'an H1 after the title of WRITING.md',
            ))

    return issues
