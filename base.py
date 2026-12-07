"""Base CLI prototype for initializing a new target repository."""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import difflib
from hashlib import sha256
import html
import json
import os
from pathlib import Path, PureWindowsPath
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote, unquote

if __package__:
    from . import github_init
else:
    import github_init


SOURCE = Path(__file__).resolve().parent
VERSION = "1.1.1"
PROJECT = Path(".agent-system/project.json")
MANIFEST = Path(".agent-system/install.json")
TRANSACTION = Path(".agent-system/local/init-transaction")
SKILL = "nozs002-requirements-interview"
SKILLS = ("requirements-interview", "design-module", "write-docs", "adapt-skill")
DOC_GROUPS = (
    ("04-decisions", "Quyết định", "Quyết định thiết kế và lý do."),
    ("05-process", "Quy trình", "Kế hoạch, thay đổi và kiểm chứng."),
    ("06-operations", "Vận hành", "Triển khai, giám sát và xử lý sự cố."),
    ("07-meetings", "Biên bản", "Kết luận trao đổi và việc cần theo dõi."),
)
HOOK_ROOT = Path(".agent-system/hooks")
CODEX_HOOK = Path(".codex/hooks.json")
PR_WORKFLOW = Path(".github/workflows/base-pr-check.yml")
GIT_HOOK_FILES = (*("git/" + name for name in github_init.HOOKS), "check-docs.py", "requirements-docs.txt")
BEGIN, END = "<!-- nozs002-base:begin -->", "<!-- nozs002-base:end -->"
DEFAULTS = {"DOCS_VAULT": "docs", "LANG_PRIMARY": "VI", "LANG_SECONDARY": "EN"}
UNKNOWN = "Chưa xác định"
UNVERIFIED = {"SETUP_COMMAND", "RUN_COMMAND", "TEST_COMMAND"}
BASE_TEMPLATE = SOURCE / "docs/00-getting-started/01-project-info.md"
TOKEN = re.compile(r"(`?)\{\{([A-Z][A-Z0-9_]*)\}\}\1")
LINK = re.compile(r"\]\(([^)#]+\.md)(?:#[^)]*)?\)")


class BaseError(Exception):
    pass


@dataclass(frozen=True)
class Entry:
    path: Path
    content: bytes | None
    before: bytes | None
    action: str


def sha(content):
    return sha256(content).hexdigest()


def json_bytes(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def git_output(folder, *args):
    try:
        result = subprocess.run(["git", "-C", str(folder), *args], check=False,
                                capture_output=True, encoding="utf-8", errors="replace", timeout=5)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def target_path(root, relative):
    windows = PureWindowsPath(relative)
    if windows.anchor or any(
        part in {"..", ".git"} or part.casefold() == ".git" or ":" in part
        or part.endswith((" ", ".")) or (
            os.path.isreserved(part) if hasattr(os.path, "isreserved") else PureWindowsPath(part).is_reserved()
        )
        for part in windows.parts
    ):
        raise BaseError(f"Đường dẫn không an toàn trong repo đích: {relative.as_posix()}")
    path = root / relative
    if path.resolve() != path or not path.is_relative_to(root) or path == root:
        raise BaseError(f"Đường dẫn không an toàn trong repo đích: {relative.as_posix()}")
    return path


def current_bytes(root, relative):
    path = target_path(root, relative)
    if not path.exists():
        return None
    if not path.is_file():
        raise BaseError(f"Vị trí đích không phải tệp: {relative.as_posix()}")
    return path.read_bytes()


def vault_path(value):
    p = PureWindowsPath(value)
    if (p.anchor or not p.parts or ".." in p.parts or
            p.parts[0].casefold() in {".git", ".agents", ".codex", ".agent-system"} or
            any(part.endswith((" ", ".")) or any(c in part for c in '<>:"|?*') for part in p.parts)):
        raise BaseError("DOCS_VAULT phải là đường dẫn thư mục tương đối hợp lệ trong repo đích.")
    return Path(*p.parts)


def read_saved(root, source):
    raw = current_bytes(root, PROJECT)
    if raw is None:
        return {}, set()
    try:
        config = json.loads(raw.decode("utf-8-sig"))
        values = config["values"]
        omitted = set(config.get("omitted", []))
    except (UnicodeError, ValueError, KeyError, TypeError) as error:
        raise BaseError(f"Không đọc được cấu hình tại {PROJECT.as_posix()}.") from error
    if not isinstance(values, dict) or any(key not in source or value is not None and not isinstance(value, str)
                                           for key, value in values.items()):
        raise BaseError(f"Cấu hình không hợp lệ tại {PROJECT.as_posix()}.")
    if not omitted <= {key for key, value in values.items() if value is None}:
        raise BaseError(f"Danh sách trường bỏ qua không hợp lệ tại {PROJECT.as_posix()}.")
    return values, omitted


def resolve_config(root, args, template, git_root, github_info=None):
    keys = {key for _, key in TOKEN.findall(template)}
    explicit = {}
    for item in args.set:
        key, sep, value = item.partition("=")
        if not sep or key not in keys:
            raise BaseError(f"Khóa cấu hình không được hỗ trợ: {key}")
        explicit[key] = value.strip() or None
    if args.project is not None:
        explicit["PROJECT"] = args.project.strip() or None
    saved, saved_omitted = read_saved(root, keys)
    inferred = {"PROJECT": root.name}
    if git_root:
        branch = git_output(root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
        if branch and branch.startswith("origin/"):
            inferred["DEFAULT_BRANCH"] = branch.removeprefix("origin/")
        remote = git_output(root, "config", "--get", "remote.origin.url")
        # Remote URLs can contain credentials; only reuse URLs without HTTP userinfo.
        if remote and not re.search(r"[?#]|^[a-z][a-z0-9+.-]*://[^/]*@", remote, flags=re.I):
            inferred["REPO_URL"] = remote
    if github_info:
        inferred["REPO_URL"], inferred["DEFAULT_BRANCH"] = github_info
    values, origins, omitted = {}, {}, set()
    for key in sorted(keys):
        if key in explicit:
            values[key], origins[key] = explicit[key], "chỉ định"
            if explicit[key] is None:
                omitted.add(key)
        elif key in saved and (saved[key] is not None or key in saved_omitted):
            values[key], origins[key] = saved[key], "đã lưu"
            if key in saved_omitted:
                omitted.add(key)
        elif key in inferred and not (args.github and key in saved):
            values[key], origins[key] = inferred[key], "repo"
        elif key in DEFAULTS:
            values[key], origins[key] = DEFAULTS[key], "mặc định"
        else:
            values[key], origins[key] = None, "chưa xác định"
    for key, value in values.items():
        if value is not None and (not value.strip() or any(ord(char) < 32 for char in value)):
            raise BaseError(f"{key}: cần một giá trị cấu hình trên một dòng.")
    for key in ("PROJECT", "DOCS_VAULT", "LANG_PRIMARY"):
        if not values[key]:
            raise BaseError(f"Thiếu giá trị bắt buộc: {key}")
    vault = vault_path(values["DOCS_VAULT"])
    values["DOCS_VAULT"] = vault.as_posix()
    return values, origins, vault, omitted


def md_text(value):
    return re.sub(r"([\\`*_[\]|])", r"\\\1", html.escape(value, quote=False))


def render_info(template, values, omitted):
    def replace(match):
        code, key = match.groups()
        value = values[key]
        if value is None:
            if key in omitted:
                value = "Không áp dụng"
            elif key in UNVERIFIED:
                value = "Chưa xác minh"
            else:
                value = UNKNOWN
        if not code:
            return md_text(value)
        ticks = "`" * (1 + max((len(run) for run in re.findall(r"`+", value)), default=0))
        padding = " " if "`" in value else ""
        return f"{ticks}{padding}{value.replace('|', '&#124;')}{padding}{ticks}"

    return TOKEN.sub(replace, template.replace("## Config (điền khi áp vào dự án)", "## Config"))


def markdown_assets(vault, values, template, omitted):
    docs_url = quote(vault.as_posix(), safe="/")
    assets = {
        Path("AGENTS.md"): f"{BEGIN}\n## Làm việc với Base\n\n"
        f"- Mở [mục lục dự án]({docs_url}/00-INDEX.md) để tìm thông tin và yêu cầu.\n"
        "- Chọn [quy trình](.agent-system/workflows/README.md) theo việc đang làm.\n"
        "- Triển khai trong phạm vi đã duyệt. Trao đổi lại khi cần đổi yêu cầu, thiết kế hoặc quyền thực hiện.\n"
        f"- Gọi `{SKILL}` khi cần làm rõ yêu cầu ban đầu.\n"
        "- Dùng `nozs002-design-module` để thiết kế, `nozs002-write-docs` để viết tài liệu và "
        f"`nozs002-adapt-skill` để điều chỉnh skill bên ngoài.\n{END}\n",
        Path(".agent-system/workflows/README.md"): "# Bắt đầu dự án mới\n\n"
        f"1. Mở [mục lục dự án](../../{docs_url}/00-INDEX.md) và xác định ý tưởng cần làm rõ.\n"
        f"2. Dùng [`{SKILL}`](../../.agents/skills/{SKILL}/SKILL.md) để phỏng vấn.\n"
        "3. Ghi yêu cầu nháp và câu hỏi mở vào nhóm yêu cầu. Đưa phạm vi cho người dùng xem trước khi thiết kế.\n"
        "4. Dùng [skill thiết kế module](../../.agents/skills/nozs002-design-module/SKILL.md) để soạn bản nháp và review.\n"
        "5. Sau khi duyệt, dùng [skill viết tài liệu](../../.agents/skills/nozs002-write-docs/SKILL.md) để ghi đặc tả.\n\n"
        "Khi cần, đọc [quy tắc Git](../rules/git-github.md) hoặc "
        "[skill điều chỉnh skill](../../.agents/skills/nozs002-adapt-skill/SKILL.md).\n",
        vault / "00-INDEX.md": f"# Tài liệu {md_text(values['PROJECT'])}\n\n"
        "| Nhóm | Nội dung |\n|---|---|\n"
        "| [Bắt đầu](00-getting-started/00-README.md) | Thông tin và cấu hình dự án. |\n"
        "| [Yêu cầu](01-requirements/00-README.md) | Mục tiêu, phạm vi và tiêu chí nghiệm thu. |\n"
        "| [Module](02-modules/00-MODULE-MAP.md) | Danh sách module khi đã phân tích. |\n"
        "| [Kiến trúc](03-architecture/00-README.md) | Bối cảnh, thành phần và hợp đồng. |\n",
        vault / "00-getting-started/00-README.md": "# Bắt đầu làm việc\n\n"
        "Mở [thông tin dự án](01-project-info.md) để tra cấu hình. Quay lại [mục lục](../00-INDEX.md).\n",
        vault / "00-getting-started/01-project-info.md": render_info(template, values, omitted),
        vault / "01-requirements/00-README.md": (SOURCE / "docs/01-requirements/00-README.md").read_text(encoding="utf-8"),
        vault / "02-modules/00-MODULE-MAP.md": (SOURCE / "docs/02-modules/00-MODULE-MAP.md").read_text(encoding="utf-8"),
        vault / "03-architecture/00-README.md": "---\nid: ARCH-SYSTEM\nrevision: 1\nstatus: draft\nupdated: '2026-12-04'\n---\n\n"
        "# Kiến trúc hệ thống\n\nMô tả thành phần và ranh giới khi có thiết kế. [Mục lục](../00-INDEX.md)\n\n"
        "## Dữ liệu và hợp đồng\n\nGhi nguồn chuẩn của các hợp đồng khi đã xác định.\n",
    }
    for folder, label, description in DOC_GROUPS:
        page = f"{folder}/00-README.md"
        assets[vault / "00-INDEX.md"] += f"| [{label}]({page}) | {description} |\n"
        assets[vault / page] = (SOURCE / "docs" / page).read_text(encoding="utf-8").replace(
            "00-README.md#hạ-tầng-và-rủi-ro", "00-README.md"
        )
    return {path: text.encode("utf-8") for path, text in assets.items()}


def skill_assets():
    files = {}
    for name in SKILLS:
        source = SOURCE / "skills" / name
        destination = Path(".agents/skills") / f"nozs002-{name}"
        if not (source / "SKILL.md").is_file():
            raise BaseError(f"Gói Base thiếu skill {name}.")
        for file in sorted(source.rglob("*.md")):
            relative = file.relative_to(source)
            data = file.read_text(encoding="utf-8")
            if relative == Path("SKILL.md"):
                data, count = re.subn(rf"(?m)^name: {re.escape(name)}$", f"name: nozs002-{name}", data, count=1)
                if count != 1:
                    raise BaseError(f"Không tìm thấy tên nguồn của skill {name}.")
                if name == "write-docs":
                    header, target = data.split("## Tài liệu dự án đích\n", 1)
                    data = header.split("## Tài liệu Base\n", 1)[0].split("Xác định phạm vi", 1)[0]
                    data += "## Tài liệu dự án đích\n" + target
            elif name == "write-docs" and relative.as_posix() == "references/document-standard.md":
                header, target = data.split("## Tài liệu dự án đích\n", 1)
                data = header.split("## Tài liệu Base\n", 1)[0] + "## Tài liệu dự án đích\n" + target
            files[destination / relative] = data.encode("utf-8")
    return files


def managed_asset(path):
    return (path in {Path("AGENTS.md"), CODEX_HOOK, PR_WORKFLOW, HOOK_ROOT / "base-hooks.py"}
            or any(path.is_relative_to(folder) for folder in (
                ".agents/skills", ".agent-system/workflows", ".agent-system/templates/defaults",
                ".agent-system/rules",
            )))


def desired_assets(vault, values, template, omitted, github=False):
    files = markdown_assets(vault, values, template, omitted)
    files.update(skill_assets())
    for source in sorted((SOURCE / "templates/du-an-dich").glob("*.md")):
        files[Path(".agent-system/templates/defaults") / source.name] = source.read_bytes()
    rules = (SOURCE / "rules/git-github.md").read_text(encoding="utf-8")
    rules = rules.replace("../docs/00-getting-started/02-cai-base-ban-thu.md", "../workflows/README.md")
    files[Path(".agent-system/rules/git-github.md")] = rules.encode("utf-8")
    for name in (*GIT_HOOK_FILES, "base-hooks.py", "hook-scope.example.json", "github/base-pr-check.yml"):
        files[HOOK_ROOT / name] = (SOURCE / "hooks" / name).read_bytes()
    # Find the installed runner from the session directory without embedding a machine-specific path.
    command = (
        "python -B -c \"from pathlib import Path; import runpy; p = Path.cwd(); "
        "runpy.run_path(str(next(d / '.agent-system/hooks/base-hooks.py' for d in (p, *p.parents) "
        "if (d / '.agent-system/hooks/base-hooks.py').is_file())), run_name='__main__')\""
    )
    hooks = json.loads((SOURCE / "hooks/hooks.json").read_bytes())
    hooks["description"] = "Base project hooks"
    for groups in hooks["hooks"].values():
        for group in groups:
            for hook in group["hooks"]:
                hook["command"] = command
    files[CODEX_HOOK] = json_bytes(hooks)
    if github:
        files[PR_WORKFLOW] = files[HOOK_ROOT / "github/base-pr-check.yml"]
    files[PROJECT] = json_bytes({"schema_version": 1, "values": values, "omitted": sorted(omitted)})
    managed = {path.as_posix(): {"sha256": sha(content), "kind": "file"}
               for path, content in files.items() if managed_asset(path)}
    agents = files[Path("AGENTS.md")]
    managed["AGENTS.md"] = {"kind": "block", "sha256": sha(agents), "created_file": True,
                            "block": agents.decode("utf-8"), "separator": ""}
    files[MANIFEST] = json_bytes({"schema_version": 1, "version": VERSION, "managed": managed})
    validate_assets(files)
    return files


def validate_assets(files):
    for relative, content in files.items():
        if any(parent in files for parent in relative.parents):
            raise BaseError(f"Đường dẫn tài nguyên trùng vị trí thư mục: {relative.as_posix()}")
        if relative.suffix.lower() != ".md":
            continue
        for href in LINK.findall(content.decode("utf-8")):
            if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I):
                continue
            target = Path(os.path.normpath(relative.parent / unquote(href)))
            if target not in files:
                raise BaseError(f"Liên kết chưa có trong gói thử: {relative.as_posix()} → {href}")


def build_plan(root, files):
    plan = []
    for relative, content in files.items():
        before = current_bytes(root, relative)
        action = "create" if before is None else "keep" if before == content else "conflict"
        plan.append(Entry(relative, content, before, action))
    return plan


def show_plan(root, plan, values, origins):
    print(f"Repo đích: {root}\n\nCấu hình:")
    for key in ("PROJECT", "DOCS_VAULT", "LANG_PRIMARY", "LANG_SECONDARY", *sorted(k for k in values
                                                                               if k not in {"PROJECT", *DEFAULTS})):
        print(f"  {key} = {values[key] or '(chưa điền)'} [{origins[key]}]")
    labels = {"create": "TẠO", "keep": "GIỮ", "conflict": "XUNG ĐỘT"}
    print("\nTệp:")
    skills = sorted(entry.path.parent.name for entry in plan
                    if entry.path.parts[:2] == (".agents", "skills") and entry.path.name == "SKILL.md")
    if skills:
        print("  Skill Base: " + ", ".join(skills))
    for entry in plan:
        print(f"  {labels[entry.action]:<9} {entry.path.as_posix()}")
        if entry.path == Path("AGENTS.md") and entry.action == "create":
            diff = difflib.unified_diff([], entry.content.decode().splitlines(), fromfile="/dev/null",
                                        tofile="AGENTS.md", lineterm="")
            for line in diff:
                print(f"           {line}")


@contextmanager
def repo_write_lock(root):
    key = sha(os.path.normcase(str(root)).encode("utf-8"))
    path = Path(tempfile.gettempdir()) / f"nozs002-base-{key}.lock"
    with path.open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt
                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise BaseError("Một lệnh Base khác đang ghi vào dự án đích.") from error
        yield


def write_entry(root, entry):
    if current_bytes(root, entry.path) != entry.before:
        raise BaseError(f"Tệp đổi sau khi xem trước: {entry.path.as_posix()}")
    path = target_path(root, entry.path)
    if entry.content is None:
        path.unlink()
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    transaction = target_path(root, TRANSACTION)
    with tempfile.NamedTemporaryFile(dir=transaction, prefix="staged-", delete=False) as stream:
        staged = Path(stream.name)
        try:
            stream.write(entry.content)
            stream.close()
            if current_bytes(root, entry.path) != entry.before:
                raise BaseError(f"Tệp đổi sau khi xem trước: {entry.path.as_posix()}")
            if entry.before is not None:
                staged.chmod(path.stat().st_mode)
                staged.replace(path)
            elif os.name == "nt":
                staged.rename(path)
            else:
                os.link(staged, path)
        finally:
            staged.unlink(missing_ok=True)


def clear_journal(transaction):
    for child in transaction.iterdir():
        if (child.name not in {"plan.json", "plan.tmp", ".gitignore"}
                and not child.name.isdecimal() and not child.name.startswith("staged-")):
            raise BaseError(f"Tệp lạ trong hồ sơ khôi phục: {child.name}")
        if child.is_symlink() or not child.is_file():
            raise BaseError(f"Tệp khôi phục không hợp lệ: {child.name}")
    for child in transaction.iterdir():
        if child.name not in {"plan.json", ".gitignore"}:
            child.unlink()
    (transaction / "plan.json").unlink(missing_ok=True)
    (transaction / ".gitignore").unlink(missing_ok=True)
    transaction.rmdir()
    try:
        transaction.parent.rmdir()
    except OSError:
        pass


def apply_plan(root, plan):
    changes = [entry for entry in plan if entry.action in {"create", "update", "remove"}]
    if not changes:
        return 0
    with repo_write_lock(root):
        transaction = target_path(root, TRANSACTION)
        if transaction.exists():
            raise BaseError("Có thao tác dang dở. Chạy base recover để kiểm tra.")
        for entry in plan:
            if current_bytes(root, entry.path) != entry.before:
                raise BaseError(f"Tệp đổi sau khi xem trước: {entry.path.as_posix()}")
        transaction.mkdir(parents=True)
        (transaction / ".gitignore").write_bytes(b"*\n")
        records = [{"path": entry.path.as_posix(),
                    "before": None if entry.before is None else entry.before.hex(),
                    "after": None if entry.content is None else entry.content.hex()}
                   for entry in changes]
        pending = transaction / "plan.tmp"
        pending.write_bytes(json_bytes({"schema_version": 2, "entries": records}))
        pending.replace(transaction / "plan.json")
        written = []
        try:
            for entry in changes:
                write_entry(root, entry)
                written.append(entry)
        except BaseException:
            for entry in reversed(written):
                write_entry(root, Entry(entry.path, entry.before, entry.content, "rollback"))
            clear_journal(transaction)
            raise
        clear_journal(transaction)
    return len(changes)


def recover_plan(root, transaction):
    config = transaction / "plan.json"
    if config.is_symlink():
        raise BaseError("Hồ sơ khôi phục không hợp lệ.")
    if not config.exists():
        if any(p.name not in {"plan.tmp", ".gitignore"} for p in transaction.iterdir()):
            raise BaseError("Thiếu plan.json. Kiểm tra hồ sơ khôi phục thủ công.")
        return [], [], False
    try:
        journal = json.loads(config.read_bytes())
        if not isinstance(journal, dict):
            raise ValueError
        if journal.get("schema_version") == 2:
            records = [(Path(item["path"]),
                        None if item["before"] is None else bytes.fromhex(item["before"]),
                        None if item["after"] is None else sha(bytes.fromhex(item["after"])))
                       for item in journal["entries"]]
        elif all(isinstance(digest, str) and re.fullmatch(r"[a-f0-9]{64}", digest)
                 for digest in journal.values()):
            # v1 init only created files. The last entry was not necessarily the manifest.
            records = [(Path(path), None, digest) for path, digest in journal.items()]
            if not any(path == MANIFEST for path, _, _ in records):
                raise ValueError
        else:
            raise ValueError
        if len({path for path, _, _ in records}) != len(records):
            raise ValueError
    except (ValueError, TypeError, KeyError) as error:
        raise BaseError("Hồ sơ khôi phục không hợp lệ.") from error

    restore, conflicts = [], []
    complete = bool(records)
    for path, before, after_digest in records:
        if TRANSACTION.parent in (path, *path.parents):
            raise BaseError("Hồ sơ khôi phục trỏ vào thư mục vận hành của Base.")
        current = current_bytes(root, path)
        matches_after = (None if current is None else sha(current)) == after_digest
        complete = complete and matches_after
        if current == before:
            continue
        if matches_after:
            restore.append(Entry(path, before, current, "remove" if before is None else "update"))
        else:
            conflicts.append(path)
    return list(reversed(restore)), conflicts, complete


def installed_manifest(root):
    raw = current_bytes(root, MANIFEST)
    if raw is None:
        return None, None
    try:
        manifest = json.loads(raw)
        if manifest["schema_version"] != 1 or not isinstance(manifest["version"], str):
            raise ValueError
        if not isinstance(manifest["managed"], dict):
            raise ValueError
        for name, record in manifest["managed"].items():
            path = Path(name)
            kind = "block" if path == Path("AGENTS.md") else "file"
            if (not managed_asset(path) or record["kind"] != kind
                    or not re.fullmatch(r"[a-f0-9]{64}", record["sha256"])):
                raise ValueError
            target_path(root, path)
            if kind == "block":
                block = record["block"].encode("utf-8")
                if (not block.startswith(BEGIN.encode()) or block.count(BEGIN.encode()) != 1
                        or block.count(END.encode()) != 1 or sha(block) != record["sha256"]
                        or not isinstance(record["created_file"], bool)
                        or not re.fullmatch(r"[\r\n]*", record["separator"])):
                    raise ValueError
    except (ValueError, TypeError, KeyError, AttributeError) as error:
        raise BaseError("Hồ sơ cài đặt install.json không hợp lệ.") from error
    return manifest, raw


def agents_change(before, record, replacement):
    block = record["block"].encode("utf-8")
    separator = record["separator"].encode("utf-8")
    if before.count(BEGIN.encode()) != 1 or before.count(END.encode()) != 1:
        return False, before
    if block not in before and b"\r\n" in before:
        block = block.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        separator = separator.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    if block not in before:
        return False, before
    prefix, suffix = before.split(block, 1)
    if replacement is not None:
        if b"\r\n" in block:
            replacement = replacement.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        return True, prefix + replacement + suffix
    if separator and prefix.endswith(separator):
        prefix = prefix[:-len(separator)]
    remaining = prefix + suffix
    return True, None if record["created_file"] and not remaining else remaining


def matches_file(path, before, record):
    if sha(before) == record["sha256"]:
        return True
    if path.suffix not in {".md", ".json", ".py", ".yml"}:
        return False
    # Git can convert line endings when checking out a managed Markdown file.
    lf = before.replace(b"\r\n", b"\n")
    return record["sha256"] in (sha(lf), sha(lf.replace(b"\n", b"\r\n")))


def management_plan(root, manifest, raw, desired, files, uninstall):
    previous = manifest["managed"]
    remaining = {}
    entries = []
    for name in sorted(previous.keys() | desired.keys()):
        path = Path(name)
        before = current_bytes(root, path)
        old = previous.get(name)
        new = desired.get(name)
        replacement = files[path] if new else None
        if old is None:
            valid = before is None
            after = replacement
        elif before is None:
            valid, after = True, replacement
        elif old["kind"] == "block":
            valid, after = agents_change(before, old, replacement)
        else:
            valid = matches_file(path, before, old)
            after = replacement
            if valid and replacement is not None and path.suffix == ".md":
                if before.replace(b"\r\n", b"\n") == replacement.replace(b"\r\n", b"\n"):
                    after = before
        if not valid:
            entries.append(Entry(path, replacement, before, "conflict"))
            if old:
                remaining[name] = old
            continue
        action = ("keep" if before == after else "remove" if after is None
                  else "create" if before is None else "update")
        entries.append(Entry(path, after, before, action))
        if new:
            if old and new["kind"] == "block":
                new = {**new, "created_file": old["created_file"], "separator": old["separator"]}
            if new["kind"] == "file":
                new = {**new, "sha256": sha(after)}
            remaining[name] = new
    if uninstall:
        metadata = json_bytes({**manifest, "managed": remaining}) if remaining else None
    else:
        metadata = json_bytes({**manifest, "version": VERSION, "managed": remaining})
    if metadata != raw:
        entries.append(Entry(MANIFEST, metadata, raw, "remove" if metadata is None else "update"))
    return entries


def supplemental_plan(root, vault, files):
    """Add starter material while leaving project-owned pages and installed Git hooks in place."""
    entries = []
    for path, content in files.items():
        if path.is_relative_to(HOOK_ROOT) and not managed_asset(path):
            if current_bytes(root, path) is None:
                entries.append(Entry(path, content, None, "create"))
    index = vault / "00-INDEX.md"
    before = current_bytes(root, index)
    links = []
    for folder, label, _ in DOC_GROUPS:
        relative = f"{folder}/00-README.md"
        path = vault / relative
        if current_bytes(root, path) is None:
            entries.append(Entry(path, files[path], None, "create"))
        if before is not None and not any(
            href.partition("#")[0].removeprefix("./") == relative
            for href in LINK.findall(before.decode("utf-8"))
        ):
            links.append(f"- [{label}]({relative})")
    if before is None:
        entries.append(Entry(index, files[index], None, "create"))
    elif links:
        newline = "\r\n" if b"\r\n" in before else "\n"
        addition = newline.join(("", "", "## Nhóm tài liệu bổ sung", "", *links, "")).encode("utf-8")
        prefix = before[:-len(newline)] if before.endswith(newline.encode()) else before
        entries.append(Entry(index, prefix + addition, before, "update"))
    return entries


def show_changes(plan):
    labels = {"create": "TẠO", "update": "SỬA", "remove": "GỠ", "keep": "GIỮ", "conflict": "XUNG ĐỘT"}
    for entry in plan:
        print(f"  {labels[entry.action]:<9} {entry.path.as_posix()}")
        if entry.action == "keep":
            continue
        before = (entry.before or b"").decode("utf-8", errors="replace").splitlines()
        after = (entry.content or b"").decode("utf-8", errors="replace").splitlines()
        for line in difflib.unified_diff(before, after, fromfile="hiện tại", tofile="dự kiến", lineterm=""):
            print(f"    {line}")


def confirm_apply(args):
    if not args.apply:
        print("Chỉ xem trước. Thêm --apply để thực hiện.")
        return False
    if sys.stdin.isatty() and input("Áp dụng phương án này? [y/N] ").strip().casefold() != "y":
        print("Đã hủy áp dụng.")
        return False
    return True


def check_write_branch(root, git_root):
    if not git_root:
        return
    branch = git_output(root, "symbolic-ref", "--quiet", "--short", "HEAD")
    protected = git_output(root, "config", "--get-all", "base.protectedBranch")
    if branch == "main" or (branch and protected and branch in protected.splitlines()):
        raise BaseError(f"Đang ở nhánh bảo vệ {branch}. Chuyển sang nhánh làm việc trước khi áp dụng.")


def manage(root, args, git_root):
    transaction = target_path(root, TRANSACTION)
    print(f"Repo đích: {root}")
    if args.command == "recover":
        if not transaction.exists():
            print("Không có thao tác dang dở.")
            return 0
        restore, conflicts, complete = recover_plan(root, transaction)
        if complete:
            print("Thao tác trước đã ghi đủ tệp. Hồ sơ có thể được dọn.")
        else:
            show_changes(restore)
        for path in conflicts:
            print(f"  XUNG ĐỘT {path.as_posix()} — cần đối chiếu thủ công")
        if not confirm_apply(args):
            return int(bool(conflicts))
        check_write_branch(root, git_root)
        with repo_write_lock(root):
            if not transaction.is_dir() or recover_plan(root, transaction) != (restore, conflicts, complete):
                raise BaseError("Hồ sơ hoặc tệp đã đổi. Chạy lại base recover.")
            if not complete:
                for entry in restore:
                    write_entry(root, entry)
            if not conflicts:
                clear_journal(transaction)
                print("Đã xử lý hồ sơ khôi phục.")
        return int(bool(conflicts))

    manifest, raw = installed_manifest(root)
    if args.command == "status":
        print(f"CLI Base: {VERSION}")
        print(f"Phiên bản tài nguyên: {manifest['version'] if manifest else 'chưa cài'}")
        if transaction.exists():
            print("Có thao tác dang dở. Chạy base recover để xem chi tiết.")
        if manifest:
            for name, record in sorted(manifest["managed"].items()):
                before = current_bytes(root, Path(name))
                if before is None:
                    label = "THIẾU"
                elif record["kind"] == "block":
                    label = "KHỚP" if agents_change(before, record, None)[0] else "ĐÃ SỬA"
                else:
                    label = "KHỚP" if matches_file(Path(name), before, record) else "ĐÃ SỬA"
                print(f"  {label:<9} {name}")
        return 0

    if transaction.exists():
        raise BaseError("Có thao tác dang dở. Chạy base recover trước.")
    if manifest is None:
        raise BaseError("Chưa có hồ sơ cài đặt Base trong dự án đích.")
    uninstall = args.command == "uninstall"
    if uninstall:
        desired, files = {}, {}
        print("Giữ cấu hình dự án đích, tài liệu đã tạo và mẫu tùy chỉnh.")
    else:
        template = BASE_TEMPLATE.read_text(encoding="utf-8")
        keys = {key for _, key in TOKEN.findall(template)}
        values, omitted = read_saved(root, keys)
        if not values.get("PROJECT") or not values.get("DOCS_VAULT"):
            raise BaseError("Thiếu cấu hình đã lưu để dựng lại tài nguyên Base.")
        vault = vault_path(values["DOCS_VAULT"])
        installed_on_github = (
            PR_WORKFLOW.as_posix() in manifest["managed"]
            or bool(git_root and git_output(root, "config", "--get", "base.initRemote"))
            or (CODEX_HOOK.as_posix() not in manifest["managed"]
                and current_bytes(root, HOOK_ROOT / "git/pre-push") is not None)
        )
        files = desired_assets(vault, dict.fromkeys(keys) | values, template, omitted, github=installed_on_github)
        desired = json.loads(files[MANIFEST])["managed"]
        print(f"Cập nhật tài nguyên Base {manifest['version']} → {VERSION}")
    plan = management_plan(root, manifest, raw, desired, files, uninstall)
    if uninstall and any(entry.path == CODEX_HOOK and entry.action == "conflict" for entry in plan):
        raise BaseError("Cấu hình hook Codex đã được sửa. Giải quyết xung đột trước khi gỡ runner.")
    if not uninstall:
        plan = supplemental_plan(root, vault, files) + plan
    show_changes(plan)
    conflicts = any(entry.action == "conflict" for entry in plan)
    if conflicts and not uninstall:
        raise BaseError("Tài nguyên có xung đột. Xử lý trước khi áp dụng cập nhật.")
    if confirm_apply(args):
        check_write_branch(root, git_root)
        print(f"Đã thay đổi {apply_plan(root, plan)} tệp.")
    return int(conflicts)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="base", description=__doc__)
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}",
                        help="hiển thị phiên bản Base")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="xem trước hoặc cài Base vào repo đích mới")
    init.add_argument("--repo", type=Path)
    init.add_argument("--project")
    init.add_argument("--github", metavar="URL", help="repo GitHub của dự án đích")
    init.add_argument("--protect-branch", action="store_true", help="bật ruleset yêu cầu PR trên GitHub")
    init.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    init.add_argument("--apply", action="store_true")
    for name, description in (
        ("status", "xem phiên bản và hiện trạng tài nguyên đã cài"),
        ("update", "xem trước hoặc cập nhật tài nguyên Base"),
        ("recover", "xem trước hoặc khôi phục thao tác dang dở"),
        ("uninstall", "xem trước hoặc gỡ tài nguyên Base"),
    ):
        command = commands.add_parser(name, help=description, description=description)
        command.add_argument("--repo", type=Path, help="thư mục dự án đích")
        if name != "status":
            command.add_argument("--apply", action="store_true", help="thực hiện kế hoạch")
    help_command = commands.add_parser("help", help="liệt kê các lệnh hoặc xem trợ giúp một lệnh")
    help_command.add_argument("topic", nargs="?", choices=tuple(commands.choices))
    args = parser.parse_args(argv)
    if args.command == "help":
        (commands.choices[args.topic] if args.topic else parser).print_help()
        return 0
    try:
        folder = (args.repo or Path.cwd()).resolve(strict=True)
        if not folder.is_dir():
            raise BaseError("--repo phải trỏ tới một thư mục tồn tại.")
        git_root = git_output(folder, "rev-parse", "--show-toplevel")
        root = Path(git_root).resolve() if git_root and args.repo is None else folder
        if git_root and root != Path(git_root).resolve():
            raise BaseError("--repo cần trỏ tới gốc repo Git, thay vì một thư mục con.")
        if root == SOURCE or (SOURCE.name == "ma-nguon" and root == SOURCE.parent):
            raise BaseError("Chọn repo đích mới để thử cài Base.")
        if args.command != "init":
            return manage(root, args, git_root)
        if target_path(root, TRANSACTION).exists():
            raise BaseError(f"Có lần cài Base đang chạy hoặc dang dở tại {TRANSACTION.as_posix()}.")
        template = BASE_TEMPLATE.read_text(encoding="utf-8")
        if args.github is None and sys.stdin.isatty():
            args.github = input("URL GitHub của dự án đích (Enter để cài cục bộ): ").strip()
        if args.protect_branch and not args.github:
            raise BaseError("--protect-branch cần URL GitHub.")
        remote_state = None
        github_info = None
        if args.github:
            slug = github_init.repository(args.github)
            remote_state = github_init.state(root, f"https://github.com/{slug}.git")
            github_info = (f"https://github.com/{slug}", remote_state[0])
        values, origins, vault, omitted = resolve_config(root, args, template, git_root, github_info)
        files = desired_assets(vault, values, template, omitted, github=bool(args.github))
        plan = build_plan(root, files)
        show_plan(root, plan, values, origins)
        if any(entry.action == "conflict" for entry in plan):
            raise BaseError("Có tệp đích khác nội dung dự kiến. Bản thử chỉ cài mới và giữ nguyên tệp có sẵn.")
        if args.github:
            def confirm():
                return not sys.stdin.isatty() or input("Áp dụng kế hoạch GitHub này? [y/N] ").strip().lower() == "y"

            def install_files():
                checked = build_plan(root, files)
                if any(entry.action == "conflict" for entry in checked):
                    raise BaseError("Tệp đích đã đổi. Kiểm tra trước khi cài.")
                apply_plan(root, checked)

            github_init.bootstrap(root, args.github, remote_state, files, vault, SOURCE, args.apply,
                                  confirm, install_files, args.protect_branch)
            return 0
        if not args.apply:
            print("\nChỉ xem trước. Thêm --apply để cài.")
            return 0
        needs_write = any(entry.action == "create" for entry in plan)
        if needs_write and git_root and git_output(root, "symbolic-ref", "--quiet", "HEAD") == "refs/heads/main":
            raise BaseError(
                "Đang ở main. Với GitHub, chuẩn bị main có commit đầu tiên trên remote, "
                "rồi tạo nhánh task/init-base từ main đó trước khi chạy lại --apply."
            )
        if needs_write and sys.stdin.isatty():
            if input("\nÁp dụng phương án này? [y/N] ").strip().casefold() != "y":
                print("Đã hủy áp dụng.")
                return 0
        count = apply_plan(root, plan)
        print(f"\nĐã tạo {count} tệp." if count else "\nCấu hình đã được cài. Không có thay đổi.")
        return 0
    except (BaseError, github_init.BootstrapError, OSError, UnicodeError) as error:
        print(f"Base: {error}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("Base: thao tác đã dừng.", file=sys.stderr)
        return 130


def cli():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    return main()


if __name__ == "__main__":
    sys.exit(cli())
