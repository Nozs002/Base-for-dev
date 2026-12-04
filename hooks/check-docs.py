"""Validate the documentation graph and metadata in a Git commit."""

import argparse
from datetime import date
import os
from pathlib import PurePosixPath
import posixpath
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

try:
    import yaml
    from markdown_it import MarkdownIt
except ImportError:
    sys.exit("Base docs: install the checker dependencies from .agent-system/hooks/requirements-docs.txt.")


MARKDOWN = MarkdownIt("commonmark").enable("table")
SPEC_STATUSES = {"draft", "in-review", "approved", "superseded"}
SPEC_FIELDS = {"id", "revision", "status", "updated"}


def git(*args):
    return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE).stdout


def repo_path(value):
    path = posixpath.normpath(value)
    if path in {"", ".", ".."} or path.startswith(("/", "../")) or "\\" in path or ":" in path:
        raise ValueError(f"expected a relative repository path: {value}")
    return path


def read_tree(commit):
    tree = {}
    for entry in git("ls-tree", "-rz", "--full-tree", commit).split(b"\0"):
        if entry:
            description, path = entry.split(b"\t", 1)
            mode, _, blob = description.decode("ascii").split()
            tree[path.decode("utf-8")] = (mode, blob)
    return tree


def is_spec(path, docs_root):
    parts = PurePosixPath(path).relative_to(docs_root).parts
    return parts[0] in {"01-requirements", "03-architecture"} or (
        parts[0] == "02-modules" and len(parts) > 2
    )


def frontmatter(source):
    lines = source.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {}, source
    end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
    if end is None:
        raise ValueError("YAML frontmatter does not have a closing ---")
    metadata = yaml.safe_load("".join(lines[1:end]))
    if not isinstance(metadata, dict):
        raise ValueError("YAML frontmatter must be a mapping")
    # Preserve Markdown line numbers for diagnostic output.
    return metadata, "\n" * (end + 1) + "".join(lines[end + 1:])


def metadata_errors(metadata, required):
    errors = []
    missing = SPEC_FIELDS - metadata.keys() if required else set()
    if missing:
        errors.append("missing metadata: " + ", ".join(sorted(missing)))
    if "id" in metadata and not (
        isinstance(metadata["id"], str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", metadata["id"])
    ):
        errors.append("id must be a stable identifier")
    if "revision" in metadata and (type(metadata["revision"]) is not int or metadata["revision"] < 1):
        errors.append("revision must be a positive integer")
    statuses = SPEC_STATUSES if required else SPEC_STATUSES | {"current"}
    if "status" in metadata and (not isinstance(metadata["status"], str) or metadata["status"] not in statuses):
        errors.append("invalid status; expected " + ", ".join(sorted(statuses)))
    if "updated" in metadata:
        value = str(metadata["updated"])
        try:
            if date.fromisoformat(value).isoformat() != value:
                raise ValueError
        except ValueError:
            errors.append("updated must be a valid date in YYYY-MM-DD format")
    return errors


def markdown_info(body):
    anchors, links = set(), []
    tokens = MARKDOWN.parse(body)
    for i, token in enumerate(tokens):
        if token.type != "inline":
            continue
        children = token.children or []
        if i and tokens[i - 1].type == "heading_open":
            label = "".join(child.content for child in children if child.type in {"text", "code_inline"})
            slug = re.sub(r"[^\w -]", "", label.lower()).replace(" ", "-")
            key, suffix = slug, 1
            while key in anchors:
                key = f"{slug}-{suffix}"
                suffix += 1
            anchors.add(key)
        for child in children:
            href = child.attrGet("href" if child.type == "link_open" else "src") if child.type in {"link_open", "image"} else None
            if href is not None:
                line = (token.map[0] + 1) if token.map else None
                links.append((line, href, child.type == "link_open"))
    return anchors, links


def validate(commit, docs_root, index):
    tree = read_tree(commit)
    pages = {path for path in tree if path.startswith(docs_root + "/") and path.lower().endswith(".md")}
    if not pages:
        return []
    if index not in pages:
        return [f"{index}: missing documentation entry point"]

    directories = {str(parent) for path in tree for parent in PurePosixPath(path).parents}
    errors, ids, info = [], {}, {}
    for path in sorted(pages):
        mode, blob = tree[path]
        if mode not in {"100644", "100755"}:
            errors.append(f"{path}: Markdown page must be a regular file")
            continue
        try:
            metadata, body = frontmatter(git("cat-file", "blob", blob).decode("utf-8-sig"))
        except (ValueError, yaml.YAMLError) as error:
            errors.append(f"{path}: {error}")
            continue
        errors.extend(f"{path}: {error}" for error in metadata_errors(metadata, is_spec(path, docs_root)))
        doc_id = metadata.get("id")
        if isinstance(doc_id, str) and doc_id:
            previous = ids.setdefault(doc_id, path)
            if previous != path:
                errors.append(f"{path}: duplicate id {doc_id} (also in {previous})")
        info[path] = markdown_info(body)

    graph = {path: set() for path in pages}
    for path, (_, links) in info.items():
        for line, href, navigable in links:
            location = f"{path}:{line}" if line else path
            try:
                url = urlsplit(href)
                if url.scheme == "file":
                    raise ValueError("use a relative link instead of file://")
                if url.scheme or url.netloc:
                    continue
                raw = unquote(url.path)
                if raw.startswith("/") or "\\" in raw:
                    raise ValueError("use a relative link inside the repository")
                target = posixpath.normpath(posixpath.join(posixpath.dirname(path), raw)) if raw else path
                if target != ".":
                    target = repo_path(target)
                if target not in tree and target not in directories:
                    raise ValueError("link target does not exist in the commit")
                if url.fragment and target in info and unquote(url.fragment) not in info[target][0]:
                    raise ValueError("Markdown heading does not exist")
                if navigable and target in pages:
                    graph[path].add(target)
            except ValueError as error:
                errors.append(f"{location}: {error}: {href}")

    reached, pending = {index}, [index]
    while pending:
        for target in graph[pending.pop()] - reached:
            reached.add(target)
            pending.append(target)
    errors.extend(f"{path}: orphan page (add a link from a page reachable from {index})" for path in sorted(pages - reached))
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ref", default="HEAD")
    parser.add_argument("--docs-root", default=os.environ.get("BASE_DOCS_ROOT") or "docs")
    parser.add_argument("--index", default=os.environ.get("BASE_DOCS_INDEX") or "00-INDEX.md",
                        help="entry page relative to the docs root")
    args = parser.parse_args()
    try:
        root = repo_path(args.docs_root)
        index = posixpath.join(root, repo_path(args.index))
        commit = git("rev-parse", "--verify", "--end-of-options", f"{args.ref}^{{commit}}").decode().strip()
        errors = validate(commit, root, index)
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        print(f"Base docs: {error}", file=sys.stderr)
        return 2
    for error in errors:
        print(f"Base docs: {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(errors="backslashreplace")
    sys.exit(main())
