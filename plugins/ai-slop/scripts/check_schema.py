"""check_schema.py: the schema of the files of ai-slop, for lint_markdown.py.

The kinds of rows for `ai-slop-report.md` and `WRITING.md`:

  issue-block-without-label     `ai-slop-report.md`: a `#### Issue N`
                                block is missing one of the four labels
                                (`**Rule:**`, `**Location:**`, `**Quote:**`,
                                `**Suggested change:**`).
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
ISSUE_LABELS = ("**Rule:**", "**Location:**", "**Quote:**", "**Suggested change:**")

ISSUE_HEADER_RE = re.compile(r'^####\s+Issue\s+\d+')
HEADING_RE = re.compile(r'^(#{1,6})\s+(.*)$')
FENCE_OPENER_RE = re.compile(r'^(`{3,})')
FENCE_CLOSER_RE = re.compile(r'^(`{3,})\s*$')


def check_schema(text, path):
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
                elif body == WRITING_H1_BODY:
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
            for label in ISSUE_LABELS:
                if label not in joined:
                    issues.append((
                        header_line, 'issue-block-without-label',
                        f'Issue block is missing {label}',
                    ))

    if is_writing:
        for ln, _, _ in [h for h in headings if h[1] == 1][1:]:
            issues.append((
                ln, 'top-level-heading-after-title',
                'a level-1 heading after the title of WRITING.md',
            ))

    return issues
