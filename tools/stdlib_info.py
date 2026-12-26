#!/usr/bin/env python3
"""Queryable stdlib index for agents, environment, and Doctor.

Pure stdlib, no toolchain: reads stdlib-manifest.json (+ module headers
on demand) and answers with bounded JSON or human-readable text.

    list                          compact module index (name, profile, digest)
    show <module>                 header contract + source path + imports
    lookup <term>                 case-insensitive substring search over
                                  module names and header summaries
    symbols <term> [term ...]     search pinned declarations in one pass
    compatible --max-profile X    composition verdict against a toolchain
    manifest                      print the manifest path + bundle identity

All output is bounded (lookup caps at 25 hits) so this stays cheap in
projections and prompts. Nothing here prints the library into stdout.
"""

import argparse
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.dirname(HERE)

LOOKUP_CAP = 25


def load_manifest(root):
    path = os.path.join(root, "stdlib-manifest.json")
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError) as error:
        raise SystemExit(f"error: cannot read stdlib manifest {path}: {error}")


def profile_key(profile):
    return tuple(int(part) for part in str(profile).split("."))


def header_summary(root, module):
    path = os.path.join(root, "library", module["path"])
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except OSError:
        return ""
    parts = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("//") and not stripped.startswith("///"):
            text = stripped[2:].strip()
            if not text:
                if parts:
                    break
                continue
            parts.append(text)
            joined = " ".join(parts)
            if len(joined) > 200 or text.endswith("."):
                break
        elif parts:
            break
    return " ".join(parts)


def cmd_list(manifest, args):
    rows = [
        {
            "name": m["name"],
            "profile": m["profile"],
            "sha256": m["content_sha256"][:12],
        }
        for m in manifest["modules"]
    ]
    if args.json:
        print(json.dumps(rows))
    else:
        for row in rows:
            print(f"{row['name']}  profile={row['profile']}  sha={row['sha256']}")


def cmd_show(root, manifest, args):
    wanted = args.module
    matches = [m for m in manifest["modules"] if m["name"] == wanted]
    if not matches:
        # Unversioned fallback: unique prefix match on the name stem.
        stems = [m for m in manifest["modules"]
                 if m["name"] == wanted or m["name"].startswith(wanted + ".")]
        if len(stems) == 1:
            matches = stems
    if len(matches) != 1:
        raise SystemExit(f"error: no unique module {wanted!r}")
    module = matches[0]
    record = {
        "name": module["name"],
        "path": os.path.join("library", module["path"]),
        "profile": module["profile"],
        "sha256": module["content_sha256"],
        "imports": module.get("imports", []),
        "summary": header_summary(root, module),
    }
    if args.json:
        print(json.dumps(record))
    else:
        print(f"module:  {record['name']}")
        print(f"path:    {record['path']}")
        print(f"profile: {record['profile']}")
        print(f"sha256:  {record['sha256']}")
        print(f"imports: {', '.join(record['imports']) or '(none)'}")
        print(f"summary: {record['summary']}")


def cmd_lookup(root, manifest, args):
    term = args.term.lower()
    hits = []
    for module in manifest["modules"]:
        summary = header_summary(root, module)
        if term in module["name"].lower() or term in summary.lower():
            hits.append({"name": module["name"], "summary": summary})
            if len(hits) >= LOOKUP_CAP:
                break
    if args.json:
        print(json.dumps(hits))
    else:
        for hit in hits:
            print(f"{hit['name']}\n    {hit['summary']}")
        if not hits:
            print("(no matches)")


# Use a literal newline prefix to let the regex engine skip non-declaration
# bytes. Every MNCS module starts with a profile header. Keep match offsets
# into verified sources and format signatures only for displayed rows or filters.
DECLARATION = re.compile(r"\n[ \t]*(fn|record|enum)\s+(\w+)")
HEADER = re.compile(r"(?://[^\n]*|[^/{]|/(?!/))*\{")


def selected_modules(manifest, args):
    modules = {m["name"]: m for m in manifest["modules"]}
    if args.module and args.module not in modules:
        raise SystemExit(f"error: unknown module {args.module!r}")
    maximum = profile_key(args.max_profile) if args.max_profile else None
    floors = {}

    def floor(name, visiting):
        if name in floors:
            return floors[name]
        if name in visiting or name not in modules:
            raise SystemExit(f"error: cyclic or missing import {name!r}")
        module = modules[name]
        required = profile_key(module["profile"])
        for dep in module.get("imports", []):
            required = max(required, floor(dep, visiting | {name}))
        floors[name] = required
        return required

    for name, module in modules.items():
        if args.module and name != args.module:
            continue
        if args.namespace and not name.startswith(f"mncs.{args.namespace}."):
            continue
        if maximum and floor(name, set()) > maximum:
            continue
        yield module


def signature(match):
    header = HEADER.match(match.string, match.start(1))
    if not header:
        raise SystemExit(f"error: incomplete declaration {match[2]!r}")
    text = re.sub(r"//[^\n]*", "", header[0][:-1])
    return " ".join(text.split())


def symbol_index(root, manifest, args):
    """Read each selected module once. No persistent cache can go stale."""
    kind = args.kind
    terms = {term.casefold() for term in args.terms}
    single = next(iter(terms)) if len(terms) == 1 else None
    fragment = " ".join(args.signature.casefold().split())
    rows = []
    for module in selected_modules(manifest, args):
        path = os.path.join("library", module["path"])
        try:
            with open(os.path.join(root, path), "rb") as handle:
                raw = handle.read()
        except OSError as error:
            raise SystemExit(f"error: cannot read {path}: {error}")
        if hashlib.sha256(raw).hexdigest() != module["content_sha256"]:
            raise SystemExit(f"error: {path} differs from the manifest")
        # Only materialize potential hits on the common single-name path.
        # Always verify the selected sources first, including misses.
        for match in DECLARATION.finditer(raw.decode("utf-8")):
            if kind != "all" and match[1] != kind:
                continue
            name = match[2]
            folded = name.casefold()
            if args.match == "exact" and folded not in terms:
                continue
            if single and args.match in ("contains", "prefix") and single not in folded:
                continue
            if fragment and fragment not in signature(match).casefold():
                continue
            rows.append((folded, name, module, match))
    return rows


def symbol_hit(row, show_kind):
    _, name, module, match = row
    hit = {
        "module": module["name"],
        "profile": module["profile"],
        "path": os.path.join("library", module["path"]),
        "line": match.string.count("\n", 0, match.start(1)) + 1,
        "name": name,
        "signature": signature(match),
    }
    if show_kind:
        hit["kind"] = match[1]
    return hit


def within_one_edit(left, right):
    """One insertion, deletion, substitution or adjacent swap. Linear time."""
    if abs(len(left) - len(right)) > 1:
        return False
    if len(left) > len(right):
        left, right = right, left
    for i, char in enumerate(left):
        if char == right[i]:
            continue
        if len(left) != len(right):
            return left[i:] == right[i + 1:]
        if left[i + 1:] == right[i + 1:]:
            return True
        return (left[i:i + 2] == right[i:i + 2][::-1]
                and left[i + 2:] == right[i + 2:])
    return True


def symbol_page(rows, query, args):
    term = query.casefold()
    mode = args.match
    if mode == "words":
        words = [w for w in re.split(r"[\s._-]+", term) if w]
        joined = "_".join(words)
        # Prefer names that cover more query words over module-only matches.
        hits = [row for row in rows if all(
            w in row[0] or w in row[2]["name"] for w in words
        )]
        hits.sort(key=lambda r: (
            r[0] != joined, -sum(w in r[0] for w in words),
            len(r[0]), r[1], r[2]["name"],
        ))
    else:
        if mode == "exact":
            hits = [r for r in rows if r[0] == term]
        elif mode == "fuzzy":
            hits = [r for r in rows if within_one_edit(term, r[0])]
        elif mode == "prefix":
            hits = [r for r in rows if r[0].startswith(term)]
        else:
            hits = [r for r in rows if term in r[0]]
        # Keep the original substring ordering and JSON shape.
        hits.sort(key=lambda r: (r[0] != term, r[1], r[2]["name"]))
    page = hits[args.offset:args.offset + args.limit]
    return {"total": len(hits), "offset": args.offset,
            "hits": [symbol_hit(row, args.kind != "fn") for row in page]}


def cmd_symbols(root, manifest, args):
    rows = symbol_index(root, manifest, args)
    pages = [symbol_page(rows, term, args) for term in args.terms]
    if args.json:
        if len(pages) == 1:
            print(json.dumps(pages[0]))
        else:
            print(json.dumps([{"term": term, **page} for term, page in zip(args.terms, pages)]))
        return
    for term, page in zip(args.terms, pages):
        if len(pages) > 1:
            print(f"Query {term!r}")
        for row in page["hits"]:
            print(f"{row['module']}  {row['path']}:{row['line']}  {row['signature']}")
        print(f"{len(page['hits'])} shown of {page['total']} matches")


def profile_argument(value):
    if not re.fullmatch(r"[0-9]+\.[0-9]+", value):
        raise argparse.ArgumentTypeError("expected a numeric major.minor profile")
    return value


def cmd_compatible(manifest, args):
    required = manifest["requires_profile"]["max"]
    maximum = args.max_profile
    ok = profile_key(required) <= profile_key(maximum)
    record = {
        "compatible": ok,
        "requires_profile": manifest["requires_profile"],
        "toolchain_max_profile": maximum,
        "bundle_identity": manifest["bundle_identity"],
        "reason": (
            f"stdlib requires profiles ≤ {required}; "
            f"toolchain supports ≤ {maximum}"
        ),
    }
    if args.json:
        print(json.dumps(record))
    else:
        print(("compatible: yes" if ok else "compatible: NO")
              + f" ({record['reason']})")
    return 0 if ok else 3


def cmd_manifest(root, manifest, args):
    record = {
        "manifest": os.path.join(root, "stdlib-manifest.json"),
        "bundle": os.path.join(root, manifest["bundle_path"]),
        "library": os.path.join(root, manifest["library_path"]),
        "bundle_identity": manifest["bundle_identity"],
        "module_count": manifest["module_count"],
        "requires_profile": manifest["requires_profile"],
    }
    if args.json:
        print(json.dumps(record))
    else:
        for key, value in record.items():
            print(f"{key}: {value}")


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=DEFAULT_ROOT)
    parser.add_argument("--json", action="store_true")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    show = sub.add_parser("show")
    show.add_argument("module")
    lookup = sub.add_parser("lookup")
    lookup.add_argument("term")
    symbols = sub.add_parser("symbols", help="search pinned declarations in one pass")
    symbols.add_argument("terms", nargs="+", metavar="TERM", help="one to 32 independent searches")
    symbols.add_argument("--module", help="exact versioned module")
    symbols.add_argument("--namespace", help="module namespace such as core or std")
    symbols.add_argument("--kind", choices=("fn", "record", "enum", "all"), default="fn")
    symbols.add_argument("--match", choices=("contains", "prefix", "exact", "words", "fuzzy"),
                         default="contains", help="words combines module and symbol, fuzzy allows one typo")
    symbols.add_argument("--signature", default="", help="literal fragment of the declaration header")
    symbols.add_argument("--max-profile", type=profile_argument, help="also checks all imports")
    symbols.add_argument("--offset", type=int, default=0)
    symbols.add_argument("--limit", type=int, default=LOOKUP_CAP, help="page size from 1 to 25")
    compat = sub.add_parser("compatible")
    compat.add_argument("--max-profile", required=True, type=profile_argument)
    sub.add_parser("manifest")
    args = parser.parse_args(argv)
    root = os.path.abspath(args.root)
    manifest = load_manifest(root)
    if args.command == "list":
        cmd_list(manifest, args)
    elif args.command == "show":
        cmd_show(root, manifest, args)
    elif args.command == "lookup":
        cmd_lookup(root, manifest, args)
    elif args.command == "symbols":
        if args.offset < 0:
            parser.error("--offset must be nonnegative")
        if not 1 <= args.limit <= LOOKUP_CAP:
            parser.error(f"--limit must be between 1 and {LOOKUP_CAP}")
        if len(args.terms) > 32:
            parser.error("at most 32 queries per invocation")
        cmd_symbols(root, manifest, args)
    elif args.command == "compatible":
        return cmd_compatible(manifest, args)
    elif args.command == "manifest":
        cmd_manifest(root, manifest, args)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
