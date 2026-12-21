#!/usr/bin/env python3
"""track_fenced_code_blocks.py: the fenced code blocks of a Markdown text.

The detectors that skip code feed each line to a `FencedCodeBlockTracker`.
It honors nesting the way extract_repo_text.py does. A code fence closes a
block only when it is a bare marker of the same character that is at least as
long as the opening one, so a ``` block quoted inside a ```` block does not end
the outer block.
"""
import re


class FencedCodeBlockTracker:
    """Track the open fenced code blocks. Call `feed(line)` for every line in
    order. It returns True when the line is a code fence or is inside a fenced
    code block, that is, when the line is not prose."""

    FENCE_RE = re.compile(r'^\s*(?P<fence>`{3,}|~{3,})\s*(?P<info>[^`]*)$')

    def __init__(self):
        self.stack = []

    def feed(self, line):
        m = self.FENCE_RE.match(line)
        if m:
            fence, info = m.group('fence'), m.group('info').strip()
            if (self.stack and not info and fence[0] == self.stack[-1][0]
                    and len(fence) >= len(self.stack[-1])):
                self.stack.pop()
            else:
                self.stack.append(fence)
            return True
        return bool(self.stack)
