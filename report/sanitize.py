"""Remove references to the authors' private notebook folders from Markdown text.

A sentence that points into the private lab notebook (paths such as lab/..., the old evidence register, "the
workspace") is dropped; tables keep their row but lose the path. Code blocks are left alone.

    python3 report/sanitize.py FILE.md [...]       # rewrite in place
    python3 report/sanitize.py --check FILE.md     # exit 1 if anything would change
"""

import re
import sys

PRIVATE = re.compile(
    r"`?(?<![\w-])lab/[\w./\-{},*]+`?|evidence/|idea atlas|idea-atlas|original workspace|workspace-relative|"
    r"the workspace|local discussion|local program|local conversation|dossier|statico/src/[\w.]+ in the workspace",
    re.I)
SENTENCE = re.compile(r"[^.!?]*(?:[.!?](?=\s|$)|$)")


def clean_line(line):
    if not PRIVATE.search(line):
        return line
    if line.lstrip().startswith("|"):
        return PRIVATE.sub("", line)
    parts = [m.group(0) for m in SENTENCE.finditer(line) if m.group(0)]
    kept = [p for p in parts if not PRIVATE.search(p)]
    out = "".join(kept).strip()
    if line.startswith(("- ", "* ")) and not out.startswith(("- ", "* ")):
        return ""
    return out


def clean(text):
    out, code = [], False
    for line in text.split("\n"):
        if line.startswith("```"):
            code = not code
            out.append(line)
            continue
        out.append(line if code else clean_line(line))
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text)


if __name__ == "__main__":
    check = "--check" in sys.argv
    bad = 0
    for path in [a for a in sys.argv[1:] if a != "--check"]:
        s = open(path).read()
        t = clean(s)
        if t != s:
            bad += 1
            if not check:
                open(path, "w").write(t)
    print(f"{bad} files {'need cleaning' if check else 'cleaned'}")
    sys.exit(1 if check and bad else 0)
