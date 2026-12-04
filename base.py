"""Base CLI prototype for initializing a new target repository."""

import argparse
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
from urllib.parse import quote, unquote

if __package__:
    from . import github_init
else:
    import github_init


SOURCE = Path(__file__).resolve().parent
VERSION = "0.1.0-prototype"
PROJECT = Path(".agent-system/project.json")
MANIFEST = Path(".agent-system/install.json")
TRANSACTION = Path(".agent-system/local/init-transaction")
SKILL = "nozs002-requirements-interview"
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
    content: bytes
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
        f"- Gọi `{SKILL}` khi cần làm rõ yêu cầu ban đầu.\n{END}\n",
        Path(".agent-system/workflows/README.md"): "# Bắt đầu dự án mới\n\n"
        f"1. Mở [mục lục dự án](../../{docs_url}/00-INDEX.md) và xác định ý tưởng cần làm rõ.\n"
        f"2. Dùng [`{SKILL}`](../../.agents/skills/{SKILL}/SKILL.md) để phỏng vấn.\n"
        "3. Ghi yêu cầu nháp và câu hỏi mở vào nhóm yêu cầu. Đưa phạm vi cho người dùng xem trước khi thiết kế.\n",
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
    return {path: text.encode("utf-8") for path, text in assets.items()}


def desired_assets(vault, values, template, omitted):
    files = markdown_assets(vault, values, template, omitted)
    source = SOURCE / "skills/requirements-interview"
    destination = Path(".agents/skills") / SKILL
    for file in sorted(source.rglob("*")):
        if file.is_file():
            relative = file.relative_to(source)
            data = file.read_bytes()
            if relative == Path("SKILL.md"):
                data, count = re.subn(rb"(?m)^name: requirements-interview\r?$", f"name: {SKILL}".encode(), data, count=1)
                if count != 1:
                    raise BaseError("Không tìm thấy tên nguồn của skill phỏng vấn yêu cầu.")
            files[destination / relative] = data
    files[PROJECT] = json_bytes({"schema_version": 1, "values": values, "omitted": sorted(omitted)})
    managed = {path.as_posix(): {"sha256": sha(content), "kind": "file"}
               for path, content in files.items() if path.parts[0] in {".agents", ".agent-system"} and path != PROJECT}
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
    for entry in plan:
        print(f"  {labels[entry.action]:<9} {entry.path.as_posix()}")
        if entry.path == Path("AGENTS.md") and entry.action == "create":
            diff = difflib.unified_diff([], entry.content.decode().splitlines(), fromfile="/dev/null",
                                        tofile="AGENTS.md", lineterm="")
            for line in diff:
                print(f"           {line}")


def ensure_directory(root, relative, created):
    path = root
    for part in relative.parts:
        path = target_path(root, path.relative_to(root) / part)
        if not path.exists():
            try:
                path.mkdir()
                created.append(path)
            except FileExistsError:
                pass
        if not path.is_dir():
            raise BaseError(f"Vị trí cha không phải thư mục: {path.relative_to(root).as_posix()}")


def apply_plan(root, plan):
    changes = [entry for entry in plan if entry.action == "create"]
    if not changes:
        return 0
    created_dirs, written = [], []
    transaction = target_path(root, TRANSACTION)
    ensure_directory(root, TRANSACTION.parent, created_dirs)
    try:
        transaction.mkdir()
    except FileExistsError as error:
        raise BaseError(f"Có lần cài Base đang chạy hoặc dang dở tại {TRANSACTION.as_posix()}.") from error
    try:
        for entry in plan:
            if current_bytes(root, entry.path) != entry.before:
                raise BaseError(f"Tệp đổi sau khi xem trước: {entry.path.as_posix()}")
        journal = {entry.path.as_posix(): sha(entry.content) for entry in changes}
        (transaction / "plan.json").write_bytes(json_bytes(journal))
        for number, entry in enumerate(changes):
            staged = transaction / str(number)
            staged.write_bytes(entry.content)
            ensure_directory(root, entry.path.parent, created_dirs)
            path = target_path(root, entry.path)
            # Windows rename fails if the destination appeared meanwhile. On POSIX use a hard link
            # for the same no-replace guarantee.
            if os.name == "nt":
                staged.rename(path)
            else:
                os.link(staged, path)
            written.append((entry, path))
    except BaseException:
        # Keep the journal if an intervening edit prevents a complete rollback.
        blocked = []
        for entry, path in reversed(written):
            try:
                if path.is_file() and path.read_bytes() == entry.content:
                    path.unlink()
                elif path.exists():
                    blocked.append(path)
            except OSError:
                blocked.append(path)
        if blocked:
            raise BaseError(f"Có tệp đã đổi trong lúc cài. Xem hồ sơ tại {TRANSACTION.as_posix()}.") from None
        clean_transaction(transaction, created_dirs)
        raise
    clean_transaction(transaction, created_dirs)
    return len(written)


def clean_transaction(transaction, created_dirs):
    for path in transaction.iterdir():
        path.unlink()
    transaction.rmdir()
    for path in reversed(created_dirs):
        try:
            path.rmdir()
        except OSError:
            pass  # A retained output file or a concurrent change still uses the directory.


def main(argv=None):
    parser = argparse.ArgumentParser(prog="base", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="xem trước hoặc cài Base vào repo đích mới")
    init.add_argument("--repo", type=Path)
    init.add_argument("--project")
    init.add_argument("--github", metavar="URL", help="repo GitHub của dự án đích")
    init.add_argument("--protect-branch", action="store_true", help="bật ruleset yêu cầu PR trên GitHub")
    init.add_argument("--set", action="append", default=[], metavar="KEY=VALUE")
    init.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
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
        files = desired_assets(vault, values, template, omitted)
        if args.github:
            for name in (*("git/" + hook for hook in github_init.HOOKS), "check-docs.py", "requirements-docs.txt"):
                files[Path(".agent-system/hooks") / name] = (SOURCE / "hooks" / name).read_bytes()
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
