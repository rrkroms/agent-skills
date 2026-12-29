#!/usr/bin/env python3
"""check_docs.py - consistency scan for a generated docs set.

Part of the project-docs-manager skill. Python 3.8+, standard library only.

Usage:
    python check_docs.py --docs docs [--root .] [--plan docs/_PLAN.md]
                         [--catalog PATH/TO/references/catalog.md]
                         [--expect FILE.md ...] [--strict] [--json]

What it checks (the eleven checks of references/verification.md):
    1 completeness   every file in the plan (or --expect) exists and has content
    2 terminology    words in the GLOSSARY "Avoid" column are not used
    3 xrefs          every doc file that a doc mentions exists
    4 copies         every copy block matches its owner block
    5 header, sections, purity   Diátaxis type, skeleton headings, mixed-type hints
    6 duplicates     no block id is owned by two files
    7 naming, placeholders, fences, index   hygiene
    8 secrets        no real credential, token, key, or password anywhere in the file
    9 citations      every cited project path actually exists, unless tagged
    10 plan, approval  the plan records the approval, the docs folder, and the root exceptions
    11 layout        no managed doc is written at the repository root

Exit code: 0 = PASS (no errors), 1 = FAIL (at least one error), 2 = bad usage.
Structural errors (header, skeleton, placeholder, fence) in files the plan did not
approve are grouped under "Outside approved scope"; they still fail the run.
Secrets and missing plan metadata are errors. Unverified citations and a missing
approval record are warnings and never fail the run on their own, unless --strict is given.
"""

import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath

TYPE_NAMES = {"tutorial": "Tutorial", "how-to": "How-to",
              "reference": "Reference", "explanation": "Explanation"}
STATUS_NAMES = {"implemented", "partial", "planned"}
SKIP_DIRS = {".git", "node_modules", "dist", "build", "tmp", "vendor",
             "__pycache__", ".pytest_cache", ".venv", "venv"}

# Heading text (lower case, without numbering) that must appear in a file of each type.
# Keep in sync with the skeletons in references/diataxis.md.
REQUIRED_SECTIONS = {
    "Reference": ["purpose and scope", "definitions used in this file", "specification",
                  "algorithms", "examples", "forbidden", "extension points", "open items"],
    "Explanation": ["purpose and scope", "definitions used in this file", "the explanation",
                    "open items"],
    "How-to": ["goal and when to use this", "prerequisites", "steps",
               "verify it worked", "troubleshooting"],
    "Tutorial": ["what you will see", "before you start", "steps", "what you achieved"],
}

# Some files use a variant of their type's default skeleton instead of the plain one above.
# Keyed by catalog name (the alias target, if any). Keep in sync with references/diataxis.md
# section 4: README has its own skeleton; PROJECT_SPEC/ARCHITECTURE/DECISIONS add two sections
# (ARCHITECTURE adds two more on top of that); ROADMAP and CONTEXT use the plain skeleton above,
# same as any other Explanation file, so they need no entry here.
VARIANT_SECTIONS = {
    "README.md": ["overview", "features", "quick start", "documentation", "open items"],
    "PROJECT_SPEC.md": ["purpose and scope", "definitions used in this file", "the explanation",
                        "alternatives considered", "worked example", "open items"],
    "DECISIONS.md": ["purpose and scope", "definitions used in this file", "the explanation",
                      "alternatives considered", "worked example", "open items"],
    "ARCHITECTURE.md": ["purpose and scope", "definitions used in this file", "the explanation",
                        "alternatives considered", "worked example", "extension points",
                        "suggested stack", "open items"],
}

# 8 secrets: patterns that look like a real credential. Keep narrow enough that a placeholder
# such as <API_KEY> or a fake "YOUR_TOKEN_HERE" never matches.
SECRET_LABELS = [
    ("AWS access key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("Slack token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("private key block", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
]
GENERIC_SECRET_RE = re.compile(
    r"\b(api[_-]?key|secret[_-]?key|secret|access[_-]?key|token|password|passwd)\s*[=:]\s*"
    r"[\"']?([^\s\"'<>]{16,})[\"']?", re.I)
PLACEHOLDER_VALUE_RE = re.compile(
    r"^(<.*>|\.{3,}|x{3,}|your[_\-]?|my[_\-]?|example[_\-]?|fake[_\-]?|dummy[_\-]?|test[_\-]?|"
    r"sample[_\-]?|placeholder|replace[_\-]?me|changeme|\$\{.*\}|%\(.*\)s)", re.I)

# 9 citations (grounding): a backtick-quoted path with a code or config extension.
CODE_EXTS = {"py", "js", "jsx", "ts", "tsx", "mjs", "cjs", "go", "rs", "java", "kt", "kts", "rb",
             "php", "c", "h", "cpp", "hpp", "cc", "cs", "swift", "m", "mm", "scala", "clj", "ex",
             "exs", "erl", "lua", "sql", "json", "yaml", "yml", "toml", "ini", "cfg", "conf",
             "env", "sh", "bash", "ps1", "proto", "graphql", "gradle", "xml"}
CITATION_RE = re.compile(r"`([^`\n]{2,200})`")
TAG_RE = re.compile(r"\[PLANNED\]|\[PROPOSED\]|\[UNKNOWN:")

HEADER_RE = re.compile(
    r"^>\s*Type:\s*(?P<type>[A-Za-z-]+)\s*[·|•–—-]\s*"
    r"Status:\s*(?P<status>[A-Za-z]+)\s*[·|•–—-]\s*"
    r"Verified against:\s*(?P<ver>\S+)", re.I)
CATALOG_ROW_RE = re.compile(
    r"^\|\s*\d+\s*\|\s*([A-Z0-9_]+\.md)\s*\|\s*(Tutorial|How-to|Reference|Explanation)\s*\|\s*\d+\s*\|")
PLAN_ROW_RE = re.compile(
    r"^\|\s*\d+\s*\|\s*([A-Za-z0-9_.\-]+\.md)\s*\|\s*(Tutorial|How-to|Reference|Explanation)\s*\|"
    r"\s*([A-Za-z]+)\s*\|\s*(todo|done|blocked)\s*\|"
    r"(?:\s*([^|]*?)\s*\|)?", re.I)
ALIAS_RE = re.compile(r"^\s*([A-Za-z0-9_.\-]+\.md)\s*(?:->|→)\s*([A-Za-z0-9_.\-]+\.md)\s*$")
DOCS_FOLDER_RE = re.compile(r"^Docs folder:\s*(.*?)\s*$", re.I)
ROOT_EXCEPTIONS_RE = re.compile(r"^Root exceptions:\s*(.*?)\s*$", re.I)
STACK_RE = re.compile(r"^stack:\s*(.*?)\s*$", re.I)
LAYOUT_RE = re.compile(r"^layout:\s*(.*?)\s*$", re.I)
LAYOUT_VALUES = ("flat", "categorized")
EVIDENCE_SPLIT_RE = re.compile(r"\s+(?:—|–|-)\s*evidence:", re.I)
EXISTING_DOCS_RE = re.compile(r"^existing_docs:\s*(.*?)\s*$", re.I)
EXISTING_DOC_PATH_RE = re.compile(r"([A-Za-z0-9_.\-/\\]+\.md)\b")
STACK_PLACEHOLDERS = {"", "-", "none", "none found", "undecided", "unknown", "n/a", "tbd"}
SCOPE_CHECKS = {"header", "sections", "purity", "placeholders", "naming", "fences"}
TOKEN_RE = re.compile(r"\b[A-Z0-9][A-Z0-9_-]*\.md\b")
LINK_RE = re.compile(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")
DEF_OPEN = re.compile(r"<!--\s*def:(?P<id>[\w.\-]+)\s*-->")
DEF_CLOSE = re.compile(r"<!--\s*/def\s*-->")
COPY_OPEN = re.compile(r"<!--\s*copy:(?P<id>[\w.\-]+)\s+from:(?P<src>[\w.\-/]+\.md)\s*-->")
COPY_CLOSE = re.compile(r"<!--\s*/copy\s*-->")
READER_VERBS = re.compile(
    r"^\s*(?:[-*]|\d+[.)])\s+(Run|Install|Open|Click|Type|Navigate|Go to|Press|Launch|Download|Copy|Enter)\b")
YOU_MODAL = re.compile(r"\byou (should|can|need to|must|will)\b", re.I)


def in_skipped_dir(path, base):
    """True if a folder below `base` (between base and the file) is in SKIP_DIRS.

    Only folders below the base count, so a project that lives under /tmp or
    .../build/ is not skipped by accident."""
    try:
        parts = path.relative_to(base).parts[:-1]
    except ValueError:
        parts = path.parts[:-1]
    return any(part in SKIP_DIRS for part in parts)


def read_lines(path):
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def is_fence(line):
    return line.strip().startswith("```")


def outside_fences(lines):
    """Yield (line number, text) for lines that are not inside a fenced code block."""
    inside = False
    for number, line in enumerate(lines, 1):
        if is_fence(line):
            inside = not inside
            continue
        if not inside:
            yield number, line


def norm_block(text):
    return "\n".join(part.strip() for part in text.splitlines() if part.strip())


def heading_texts(lines):
    found = []
    for number, line in outside_fences(lines):
        match = re.match(r"^#{1,6}\s+(.*)$", line)
        if match:
            text = re.sub(r"^\d+[.)]\s*", "", match.group(1).strip()).lower()
            found.append((number, text))
    return found


def parse_blocks(lines):
    """Return (defs, copies, problems) for def/copy markers outside code fences."""
    defs, copies, problems = {}, [], []
    current = None
    inside = False
    for number, line in enumerate(lines, 1):
        if is_fence(line):
            inside = not inside
            if current:
                current["buf"].append(line)
            continue
        if not inside:
            m_def, m_copy = DEF_OPEN.search(line), COPY_OPEN.search(line)
            if m_def or m_copy:
                if current:
                    problems.append((number, "a marker opens inside the block that started at line %d"
                                     % current["line"]))
                m = m_def or m_copy
                current = {"kind": "def" if m_def else "copy", "id": m.group("id"),
                           "src": m_copy.group("src") if m_copy else None,
                           "line": number, "buf": []}
                continue
            closes_def, closes_copy = DEF_CLOSE.search(line), COPY_CLOSE.search(line)
            if closes_def or closes_copy:
                if not current or (current["kind"] == "def") != bool(closes_def):
                    problems.append((number, "closing marker without a matching opening marker"))
                else:
                    text = norm_block("\n".join(current["buf"]))
                    if current["kind"] == "def":
                        if current["id"] in defs:
                            problems.append((current["line"], "block id '%s' is defined twice in this file"
                                             % current["id"]))
                        defs[current["id"]] = (current["line"], text)
                    else:
                        copies.append((current["id"], current["src"], current["line"], text))
                    current = None
                continue
        if current:
            current["buf"].append(line)
    if current:
        problems.append((current["line"], "block '%s' is never closed" % current["id"]))
    return defs, copies, problems


def load_catalog(path):
    catalog = {}
    for line in read_lines(path):
        match = CATALOG_ROW_RE.match(line)
        if match:
            catalog[match.group(1)] = match.group(2)
    return catalog


CATALOG_CATEGORY_RE = re.compile(
    r"^\|\s*\d+\s*\|\s*([A-Z0-9_]+\.md)\s*\|\s*(Tutorial|How-to|Reference|Explanation)\s*\|"
    r"\s*\d+\s*\|\s*([A-Za-z]+)\s*\|")


def load_catalog_categories(path):
    """Return {catalog file: category folder} from the catalog's Category column.

    Empty when the catalog has no Category column, in which case categorized
    target paths cannot be derived and are not enforced."""
    categories = {}
    for line in read_lines(path):
        match = CATALOG_CATEGORY_RE.match(line)
        if match:
            categories[match.group(1)] = match.group(3).lower()
    return categories


def planned_target(row, aliases, categories, docs_folder, layout):
    """The Target a Create row must have, or None when it cannot be derived."""
    if not docs_folder:
        return None
    name = aliases.get(row["file"], row["file"])
    if name in ("README.md", "AGENTS.md"):
        return name
    docs_folder = docs_folder.strip().strip("`").replace("\\", "/").rstrip("/")
    if layout != "categorized":
        return "%s/%s" % (docs_folder, name)
    if not categories:
        return None
    category = categories.get(row["file"], "extras")
    if category in ("index", "root"):
        category = ""
    return "/".join(part for part in (docs_folder, category, name) if part)


def empty_plan_meta():
    return {"root_exceptions": [], "has_root_exceptions": False,
            "docs_folder": None, "has_docs_folder": False,
            "stack": None, "existing_docs": [],
            "layout": None, "has_layout": False}


def norm_target(value):
    """Normalize a plan Target cell to a repo-root-relative path, or None."""
    if value is None:
        return None
    value = value.strip().strip("`").strip().replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    return value or None


def load_plan(path):
    rows, aliases, meta = [], {}, empty_plan_meta()
    for line in read_lines(path):
        match = PLAN_ROW_RE.match(line)
        if match:
            rows.append({"file": match.group(1), "type": TYPE_NAMES.get(match.group(2).lower()),
                         "action": match.group(3), "status": match.group(4).lower(),
                         "target": norm_target(match.group(5))})
            continue
        match = ALIAS_RE.match(line)
        if match:
            aliases[match.group(1)] = match.group(2)
            continue
        match = DOCS_FOLDER_RE.match(line)
        if match:
            meta["has_docs_folder"] = True
            value = match.group(1).strip().strip("`")
            if value:
                meta["docs_folder"] = value
            continue
        match = ROOT_EXCEPTIONS_RE.match(line)
        if match:
            meta["has_root_exceptions"] = True
            value = match.group(1).strip()
            if value and value.lower() not in ("none", "-", "n/a"):
                meta["root_exceptions"] = [name.strip().strip("`")
                                           for name in value.split(",") if name.strip()]
            continue
        match = STACK_RE.match(line)
        if match:
            meta["stack"] = EVIDENCE_SPLIT_RE.split(match.group(1), 1)[0].strip()
            continue
        match = LAYOUT_RE.match(line)
        if match:
            meta["has_layout"] = True
            value = EVIDENCE_SPLIT_RE.split(match.group(1), 1)[0].strip().strip("`").lower()
            if value:
                meta["layout"] = value
            continue
        match = EXISTING_DOCS_RE.match(line)
        if match:
            docs = []
            for name in EXISTING_DOC_PATH_RE.findall(match.group(1)):
                name = name.replace("\\", "/")
                while name.startswith("./"):
                    name = name[2:]
                if (name and name != "_PLAN.md" and name not in docs
                        and not name.startswith(("/", "../"))):
                    docs.append(name)
            meta["existing_docs"] = docs
    return rows, aliases, meta


def glossary_avoid(lines):
    """Return a list of (term, [avoid words]) from the GLOSSARY table, or None if there is no Avoid column."""
    header_at, columns = None, []
    for index, line in enumerate(lines):
        if line.startswith("|") and re.search(r"\bterm\b", line, re.I) and re.search(r"\bavoid\b", line, re.I):
            columns = [c.strip().lower() for c in line.strip().strip("|").split("|")]
            header_at = index
            break
    if header_at is None:
        return None
    term_col = next(i for i, c in enumerate(columns) if c.startswith("term"))
    avoid_col = next(i for i, c in enumerate(columns) if c.startswith("avoid"))
    pairs = []
    for line in lines[header_at + 2:]:
        if not line.startswith("|"):
            if pairs:
                break
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) <= max(term_col, avoid_col):
            continue
        term = re.sub(r"[`*_]", "", cells[term_col]).strip()
        words = [re.sub(r"[`*_]", "", w).strip() for w in re.split(r"[;,]", cells[avoid_col])]
        words = [w for w in words if w and not re.fullmatch(r"[-–—\s]+", w)
                 and w.lower() not in {"none", "n/a"}]
        if term and words:
            pairs.append((term, words))
    return pairs


def find_secrets(lines):
    """Return [(line_number, message)] for text that looks like a real credential.

    Scans every line, including inside code fences, because an example is exactly
    where a copied-and-pasted real secret tends to hide."""
    hits = []
    for n, l in enumerate(lines, 1):
        for label, pattern in SECRET_LABELS:
            if pattern.search(l):
                hits.append((n, "looks like a real %s" % label))
        for m in GENERIC_SECRET_RE.finditer(l):
            value = m.group(2)
            if PLACEHOLDER_VALUE_RE.match(value):
                continue
            if len(value) < 24 and not (re.search(r"[A-Za-z]", value) and re.search(r"[0-9]", value)):
                continue  # too short and not mixed enough to call it a real secret
            hits.append((n, "looks like a real credential assigned to '%s'" % m.group(1)))
    return hits


def mentions_doc(text, name):
    """True if the text names this doc, with or without a folder prefix."""
    text = text.replace("\\", "/")
    candidates = [name.replace("\\", "/")]
    base = Path(name).name
    if base != candidates[0]:
        candidates.append(base)
    for candidate in candidates:
        if re.search(r"(?<![\w.-])" + re.escape(candidate) + r"(?![\w-])", text):
            return True
    return False


def looks_like_path(text):
    """True if a backtick-quoted span looks like a citable project path, not a stray code term."""
    if re.search(r"[\s()<>{}|*\"']", text):
        return False
    if "/" in text:
        return True
    if "." in text:
        return text.rsplit(".", 1)[-1].lower() in CODE_EXTS
    return False


def scan(args):
    issues, tags = [], {}

    def add(level, check, file, line, message):
        issues.append({"level": level, "check": check, "file": file, "line": line, "message": message})

    docs_dir, root = Path(args.docs), Path(args.root)
    default_catalog = Path(__file__).resolve().parent.parent / "references" / "catalog.md"
    catalog_path = Path(args.catalog) if args.catalog else default_catalog
    catalog = load_catalog(catalog_path) if catalog_path.is_file() else {}
    categories = load_catalog_categories(catalog_path) if catalog_path.is_file() else {}
    plan_path = Path(args.plan) if args.plan else docs_dir / "_PLAN.md"
    plan_rows, aliases, plan_meta = (load_plan(plan_path) if plan_path.is_file()
                                     else ([], {}, empty_plan_meta()))

    # 10 plan file - the approval reply stays a warning; the two resume fields are errors
    if plan_path.is_file():
        if not re.search(r"(?m)^Approved:\s*\S", "\n".join(read_lines(plan_path))):
            add("warn", "approval", plan_path.name, 0,
                "no 'Approved:' line in the plan file; the user's approval reply is not recorded")
        if not plan_meta.get("has_docs_folder"):
            add("error", "plan", plan_path.name, 0,
                "no 'Docs folder:' line in the plan file; record the folder every managed doc goes to")
        elif not plan_meta.get("docs_folder"):
            add("error", "plan", plan_path.name, 0,
                "the 'Docs folder:' line in the plan file is empty")
        else:
            recorded = plan_meta["docs_folder"]
            try:
                recorded_path = (root / recorded).resolve()
            except OSError:
                recorded_path = None
            if recorded_path != docs_dir.resolve():
                add("error", "plan", plan_path.name, 0,
                    "the plan's 'Docs folder: %s' does not match --docs %s"
                    % (recorded, args.docs))
        if not plan_meta.get("has_root_exceptions"):
            add("error", "plan", plan_path.name, 0,
                "no 'Root exceptions:' line in the plan file; use 'none' when there are none")
        stack = plan_meta.get("stack")
        if stack is not None:
            stack_key = stack.lower().rstrip(".")
            if not stack or (stack != "UNKNOWN" and stack_key in STACK_PLACEHOLDERS):
                add("error", "plan", plan_path.name, 0,
                    "the 'stack:' line says %r; when no stack evidence exists, write "
                    "'stack: UNKNOWN' and ask the stack question" % stack)
    else:
        add("warn", "approval", "_PLAN.md", 0,
            "no plan file found at %s; cannot confirm the user's approval was recorded" % plan_path)

    if not catalog:
        add("warn", "setup", "-", 0, "catalog not found at %s; document types cannot be checked against it"
            % catalog_path)
    reverse_alias = {alias: cat for cat, alias in aliases.items()}

    managed = set(catalog) | {r["file"] for r in plan_rows} | set(aliases.values())
    root_exceptions = set(plan_meta.get("root_exceptions", []))

    def is_managed(name):
        if name in managed or name == "DEPLOYMENT.md" or re.fullmatch(r"HOWTO_[A-Z0-9_]+\.md", name):
            return True
        return not catalog and not plan_rows and re.fullmatch(r"[A-Z0-9_]+\.md", name) is not None

    found = {}
    # README, AGENTS, and root exceptions resolve only from the root pass, so a
    # same-named file inside the docs folder (for example an index README.md)
    # can never shadow the root file the catalog variant is written for.
    root_only_names = {"README.md", "AGENTS.md"} | set(root_exceptions)
    for path in sorted(docs_dir.rglob("*.md")):
        if in_skipped_dir(path, docs_dir) or path.name == "_PLAN.md":
            continue
        if path.name in root_only_names:
            continue
        if is_managed(path.name) and path.name not in found:
            found[path.name] = path
    for name in sorted(root_only_names):
        path = root / name
        if path.is_file() and is_managed(name) and name not in found:
            found[name] = path

    all_md = set(found)
    for path in root.rglob("*.md"):
        if not in_skipped_dir(path, root):
            all_md.add(path.name)
    resolvable = set(all_md)
    for cat, alias in aliases.items():
        if alias in resolvable:
            resolvable.add(cat)

    def expected_type(name):
        cat = reverse_alias.get(name, name)
        if cat in catalog:
            return catalog[cat]
        for row in plan_rows:
            if row["file"] in (name, cat):
                return row["type"]
        return None

    # 11 layout - a managed doc belongs under the docs folder, never at the root
    if docs_dir.resolve() != root.resolve():
        for name in sorted(managed):
            if name in ("README.md", "AGENTS.md") or name in root_exceptions:
                continue
            if (root / name).is_file():
                add("error", "layout", name, 0,
                    "managed doc written at the repository root; expected %s"
                    % (Path(args.docs) / name))

    # 12 targets - the plan's Target column is the authoritative output path
    layout = plan_meta.get("layout") or "flat"
    layout_valid = not plan_meta.get("has_layout") or plan_meta.get("layout") in LAYOUT_VALUES
    if plan_path.is_file():
        if not layout_valid:
            add("error", "plan", plan_path.name, 0,
                "the 'layout:' line says %r; use 'flat' or 'categorized'"
                % (plan_meta.get("layout") or ""))
        if layout == "categorized":
            for row in plan_rows:
                if not row["target"]:
                    add("error", "plan", plan_path.name, 0,
                        "layout is categorized but %s has no Target; record "
                        "'<docs folder>/<category>/%s' so a resumed run cannot guess the folder"
                        % (row["file"], aliases.get(row["file"], row["file"])))
        for row in plan_rows:
            target = row["target"]
            if not target:
                continue
            if (target.startswith("/") or re.match(r"^[A-Za-z]:", target)
                    or ".." in PurePosixPath(target).parts):
                add("error", "layout", row["file"], 0,
                    "Target %r must be a path inside the repository" % target)
                continue
            if not (root / target).is_file():
                add("error", "layout", row["file"], 0,
                    "Target %s does not exist; the file must be written at the planned path" % target)
                continue
            if layout_valid and row["action"].lower() == "create":
                want = planned_target(row, aliases, categories,
                                      plan_meta.get("docs_folder"), layout)
                if want and target != want:
                    add("error", "layout", row["file"], 0,
                        "Target %s does not match the %s layout; expected %s"
                        % (target, layout, want))

    # 1 completeness
    expected = {}
    for row in plan_rows:
        expected[aliases.get(row["file"], row["file"])] = row["status"]
    for name in args.expect:
        expected.setdefault(aliases.get(name, name), "done")
    for name, status in expected.items():
        path = found.get(name)
        if status == "done":
            if path is None:
                add("error", "completeness", name, 0, "missing: the plan says done, but the file was not found")
            elif sum(1 for l in read_lines(path) if l.strip()) < 10:
                add("error", "completeness", name, 0, "the file has fewer than 10 non-empty lines")
        elif status == "blocked":
            add("warn", "completeness", name, 0, "the plan marks this file blocked")
        else:
            add("warn", "completeness", name, 0, "the plan still marks this file todo")

    defs_by_file, copies_by_file = {}, {}
    glossary_name = aliases.get("GLOSSARY.md", "GLOSSARY.md")
    avoid_pairs = None
    if glossary_name in found:
        avoid_pairs = glossary_avoid(read_lines(found[glossary_name]))
        if avoid_pairs is None:
            add("warn", "terminology", glossary_name, 0,
                "the glossary has no 'Avoid' column; the terminology check was skipped")

    for name, path in found.items():
        lines = read_lines(path)
        visible = list(outside_fences(lines))

        # 5 header
        header = next(((n, HEADER_RE.match(l.strip())) for n, l in enumerate(lines[:15], 1)
                       if HEADER_RE.match(l.strip())), None)
        exp = expected_type(name)
        doc_type = None
        if header is None:
            add("error", "header", name, 1,
                "missing header line: '> Type: <type> · Status: <status> · Verified against: <hash>'")
        else:
            number, match = header
            doc_type = TYPE_NAMES.get(match.group("type").lower())
            if doc_type is None:
                add("error", "header", name, number, "invalid Type '%s'" % match.group("type"))
            if match.group("status").lower() not in STATUS_NAMES:
                add("error", "header", name, number, "invalid Status '%s'" % match.group("status"))
            if doc_type and exp and doc_type != exp:
                add("error", "header", name, number,
                    "quadrant mismatch: the header says %s but the catalog or plan says %s" % (doc_type, exp))
            if "<" in match.group("ver"):
                add("warn", "header", name, number, "'Verified against' still holds a placeholder")
        doc_type = exp or doc_type  # the catalog or plan type wins; a wrong header is already reported
        first = next((l for l in lines if l.strip()), "")
        if not first.startswith("# "):
            add("warn", "header", name, 1, "the first line should be a '# Title' heading")

        # 5 sections
        canonical = reverse_alias.get(name, name)
        required = VARIANT_SECTIONS.get(canonical) or REQUIRED_SECTIONS.get(doc_type)
        if required:
            headings = heading_texts(lines)
            missing = [req for req in required if not any(req in text for _, text in headings)]
            if missing:
                add("error", "sections", name, 0,
                    "missing %s skeleton headings: %s" % (doc_type, ", ".join(missing)))

        # 5 purity (hints)
        numbered = [n for n, l in visible if re.match(r"^\s*\d+[.)]\s+", l)]
        if doc_type in ("Reference", "Explanation"):
            for n, l in visible:
                if re.match(r"^#{1,6}\s+(Step\s+\d+|Steps\b)", l, re.I):
                    add("warn", "purity", name, n, "a 'Step' heading in a %s file: steps for the reader "
                        "belong in a How-to or Tutorial" % doc_type)
                if doc_type == "Reference" and re.match(r"^#{1,6}\s+(Why\b|Rationale\b)", l, re.I):
                    add("warn", "purity", name, n, "rationale in a Reference file belongs in DECISIONS.md")
                if READER_VERBS.match(l) or YOU_MODAL.search(l):
                    add("warn", "purity", name, n, "instruction to the reader in a %s file" % doc_type)
        if doc_type == "Explanation" and len(numbered) >= 6:
            add("warn", "purity", name, numbered[0], "%d numbered items in an Explanation file; "
                "is it a list of steps?" % len(numbered))
        if doc_type in ("How-to", "Tutorial") and not numbered:
            add("warn", "purity", name, 0, "no numbered steps in a %s file" % doc_type)
        if doc_type == "Tutorial" and not any(re.search(r"\bexpected\b", l, re.I) for _, l in visible):
            add("warn", "purity", name, 0, "a Tutorial should show the expected output after each step")

        # 7 placeholders and tags
        for n, l in visible:
            if re.search(r"\bTBD\b|lorem ipsum", l, re.I):
                add("error", "placeholders", name, n, "placeholder text (TBD or lorem ipsum)")
            elif re.search(r"\b(TODO|FIXME)\b", l):
                add("warn", "placeholders", name, n, "TODO or FIXME in a doc")
            if re.search(r"\[UNKNOWN\]", l):
                add("warn", "placeholders", name, n, "use '[UNKNOWN: what is needed]' with a reason")
        inside = False
        for n, l in enumerate(lines, 1):
            if is_fence(l):
                inside = not inside
            elif inside and l.strip() in ("...", "…"):
                add("warn", "placeholders", name, n, "'...' inside a code block: examples must be complete")

        # 8 secrets - always an error, scans the whole file including fenced examples
        for n, message in find_secrets(lines):
            add("error", "secrets", name, n, message)

        body = "\n".join(lines)
        counts = {"UNKNOWN": len(re.findall(r"\[UNKNOWN:", body)),
                  "PLANNED": body.count("[PLANNED]"), "PROPOSED": body.count("[PROPOSED]")}
        if any(counts.values()):
            tags[name] = counts

        # 7 fences
        if sum(1 for l in lines if is_fence(l)) % 2:
            add("error", "fences", name, 0, "unbalanced code fence (odd number of ``` lines)")

        # 7 naming
        if not re.fullmatch(r"[A-Z0-9_]+\.md", name) and reverse_alias.get(name, name) not in catalog:
            add("warn", "naming", name, 0, "file names should be UPPER_SNAKE_CASE.md")

        # 3 xrefs
        seen = set()
        for n, l in visible:
            for token in TOKEN_RE.findall(l):
                if token not in resolvable and token not in seen:
                    seen.add(token)
                    add("error", "xrefs", name, n, "broken reference: %s does not exist" % token)
            for target in LINK_RE.findall(l):
                if target.startswith(("http://", "https://", "mailto:")) or target in seen:
                    continue
                if not (path.parent / target).resolve().is_file():
                    seen.add(target)
                    add("error", "xrefs", name, n,
                        "broken link: %s does not resolve from %s" % (target, path.parent))

        # 9 citations (grounding) - warning only, never fails the run on its own
        seen_cites = set()
        for n, l in visible:
            if TAG_RE.search(l):
                continue
            for cited in CITATION_RE.findall(l):
                if not looks_like_path(cited) or cited in seen_cites:
                    continue
                seen_cites.add(cited)
                if not (root / cited).exists():
                    add("warn", "citations", name, n,
                        "cited path %s was not found under the project root" % cited)

        # 2 terminology
        if avoid_pairs and name != glossary_name:
            for term, words in avoid_pairs:
                for word in words:
                    pattern = re.compile(r"(?<!\w)" + re.escape(word) + r"(?!\w)", re.I)
                    hit = next((n for n, l in visible if pattern.search(l)), None)
                    if hit:
                        add("warn", "terminology", name, hit,
                            "'%s' is on the Avoid list; the glossary term is '%s'" % (word, term))

        # 4 and 6 blocks
        defs, copies, problems = parse_blocks(lines)
        defs_by_file[name], copies_by_file[name] = defs, copies
        for n, message in problems:
            add("error", "copies", name, n, message)

    # 6 duplicates, 4 copies
    owners = {}
    for name, defs in defs_by_file.items():
        for block_id, (n, _) in defs.items():
            owners.setdefault(block_id, []).append((name, n))
    for block_id, where in owners.items():
        if len(where) > 1:
            places = ", ".join("%s (line %d)" % w for w in where)
            add("error", "duplicates", where[0][0], where[0][1],
                "block id '%s' is defined in more than one file: %s" % (block_id, places))
    for name, copies in copies_by_file.items():
        for block_id, source, n, text in copies:
            source_name = aliases.get(Path(source).name, Path(source).name)
            if source_name not in found:
                add("error", "copies", name, n, "copy source %s was not found" % source)
                continue
            owner = defs_by_file.get(source_name, {}).get(block_id)
            if owner is None:
                add("error", "copies", name, n, "block '%s' is not defined in %s" % (block_id, source_name))
            elif owner[1] != text:
                mine, theirs = text.splitlines(), owner[1].splitlines()
                diff = next((i for i, (a, b) in enumerate(zip(mine, theirs)) if a != b),
                            min(len(mine), len(theirs)))
                add("error", "copies", name, n,
                    "copy of '%s' differs from %s (first difference at block line %d)"
                    % (block_id, source_name, diff + 1))

    # 7 index - every managed file and every pre-existing doc recorded in the plan
    index_name = aliases.get("00_DOCS_INDEX.md", "00_DOCS_INDEX.md")
    if index_name in found:
        index_text = "\n".join(l for _, l in outside_fences(read_lines(found[index_name])))
        for name in found:
            if name != index_name and not mentions_doc(index_text, name):
                add("error", "index", index_name, 0, "%s is not listed in the index" % name)
        found_paths = set()
        for path in found.values():
            try:
                found_paths.add(path.resolve())
            except OSError:
                pass
        for doc in plan_meta.get("existing_docs", []):
            doc_path = root / doc
            if not doc_path.is_file():
                continue
            try:
                if doc_path.resolve() in found_paths:
                    continue
            except OSError:
                pass
            if mentions_doc(index_text, doc):
                continue
            add("error", "index", index_name, 0,
                "pre-existing doc %s is not listed in the index" % doc)

    # Structural errors in skipped pre-existing docs are still failures, but label them
    # so the report can ask for a scope decision instead of implying the run wrote bad
    # docs. Cross-file integrity (xrefs, copies, duplicates) and secrets stay ordinary
    # errors, even in a skipped file.
    if plan_path.is_file():
        approved = set()
        for row in plan_rows:
            name = row["file"]
            approved.add(name)
            approved.add(aliases.get(name, name))
            for canonical, alias in aliases.items():
                if alias == name:
                    approved.add(canonical)
        for name in args.expect:
            approved.add(name)
            approved.add(aliases.get(name, name))
        for issue in issues:
            if (issue["level"] == "error" and issue["check"] in SCOPE_CHECKS
                    and issue["file"] != plan_path.name
                    and issue["file"] not in approved):
                issue["scope"] = "outside"

    return found, issues, tags, catalog_path if catalog else None, plan_path if plan_path.is_file() else None


def summarize(found, issues):
    def count(*checks, level=None, prefix=None):
        return sum(1 for i in issues if i["check"] in checks and (level is None or i["level"] == level)
                   and (prefix is None or i["message"].startswith(prefix)))
    plan_issues = [i for i in issues if i["check"] == "plan"]
    plan_missing = any(i["message"].startswith("no ") or "is empty" in i["message"]
                       for i in plan_issues)
    return {
        "Total files checked": len(found),
        "Files missing": count("completeness", prefix="missing"),
        "Layout violations": count("layout"),
        "Terminology issues": count("terminology"),
        "Broken references": count("xrefs"),
        "Contradictions": count("copies"),
        "Quadrant violations": count("header", "sections", "purity"),
        "Duplicate definitions": count("duplicates"),
        "Hygiene issues": count("naming", "placeholders", "fences", "index"),
        "Scope conflicts": sum(1 for i in issues if i.get("scope") == "outside"),
        "Secrets found": count("secrets"),
        "Unverified citations": count("citations"),
        "Plan metadata": ("missing" if plan_missing else
                          "invalid" if plan_issues else "ok"),
        "Approval recorded": "no" if count("approval") else "yes",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Consistency scan for a generated docs set.")
    parser.add_argument("--docs", required=True, help="docs folder to scan")
    parser.add_argument("--root", default=".", help="project root (for README.md, AGENTS.md, link targets)")
    parser.add_argument("--plan", help="plan file (default: <docs>/_PLAN.md if it exists)")
    parser.add_argument("--catalog", help="catalog.md (default: ../references/catalog.md next to this script)")
    parser.add_argument("--expect", nargs="*", default=[], help="extra files that must exist")
    parser.add_argument("--strict", action="store_true", help="treat warnings as errors")
    parser.add_argument("--json", action="store_true", help="print machine-readable output")
    args = parser.parse_args(argv)
    if not Path(args.docs).is_dir():
        print("error: docs folder not found: %s" % args.docs, file=sys.stderr)
        return 2

    found, issues, tags, catalog_used, plan_used = scan(args)
    all_errors = [i for i in issues if i["level"] == "error"]
    outside = [i for i in all_errors if i.get("scope") == "outside"]
    errors = [i for i in all_errors if i.get("scope") != "outside"]
    warnings = [i for i in issues if i["level"] == "warn"]
    failed = bool(all_errors) or (args.strict and bool(warnings))
    summary = summarize(found, issues)

    if args.json:
        print(json.dumps({"status": "FAIL" if failed else "PASS", "summary": summary,
                          "issues": issues, "tags": tags}, indent=2, ensure_ascii=False))
        return 1 if failed else 0

    print("project-docs-manager: consistency scan")
    print("Docs folder: %s | catalog: %s | plan: %s" % (args.docs, catalog_used or "none", plan_used or "none"))
    print()
    for label, value in summary.items():
        print("%s: %s" % (label, value))
    print("Overall status: %s" % ("FAIL" if failed else "PASS"))

    def show(title, items):
        if not items:
            return
        print("\n%s (%d):" % (title, len(items)))
        for i in items:
            where = i["file"] + (":%d" % i["line"] if i["line"] else "")
            print("  [%s] %s - %s" % (i["check"], where, i["message"]))

    show("Errors", errors)
    show("Outside approved scope", outside)
    if outside:
        print("\nThese errors are in files the plan did not approve; approve updating them, "
              "or accept this run as FAIL.")
    show("Warnings", warnings)
    if tags:
        print("\nTag counts (files that have any):")
        for name, c in sorted(tags.items()):
            print("  %s: UNKNOWN %d, PLANNED %d, PROPOSED %d" % (name, c["UNKNOWN"], c["PLANNED"], c["PROPOSED"]))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
