"""GitHub bootstrap for base init. Git transports commits and gh manages pull requests."""

import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

WORK = "task/init-base"
HOOKS = ("pre-commit", "commit-msg", "pre-push")


class BootstrapError(Exception):
    pass


def run(root, *args, optional=False, payload=None):
    result = subprocess.run(
        args, cwd=root, input=payload, capture_output=True, encoding="utf-8", errors="replace"
    )
    if result.returncode and not optional:
        raise BootstrapError(result.stderr.strip() or f"{args[0]} {args[1]} failed")
    return result.stdout.strip() if not result.returncode else None


def repository(url):
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:)([\w.-]+/[\w.-]+?)(?:\.git)?/?", url, re.ASCII
    )
    if not match or any(part in (".", "..") or part.startswith("-") for part in match[1].split("/")):
        raise BootstrapError("URL cần có dạng https://github.com/OWNER/REPO.")
    return match[1]


def state(root, url):
    refs = run(root, "git", "ls-remote", "--symref", url)
    if not refs:
        return "main", None, None
    default = re.search(r"^ref: refs/heads/(.+)\tHEAD$", refs, re.M)
    if not default:
        raise BootstrapError("Remote có lịch sử nhưng chưa xác định được nhánh mặc định.")
    heads = dict(
        (ref, oid)
        for oid, ref in (line.split("\t") for line in refs.splitlines() if not line.startswith("ref:"))
    )
    return default[1], heads["HEAD"], heads.get("refs/heads/" + WORK)


def bootstrap(root, url, remote_state, files, vault, source, apply, confirm, install_files, protect=False):
    slug = repository(url)
    url = "https://github.com/" + slug + ".git"

    def git(*args, optional=False):
        return run(root, "git", *args, optional=optional)

    branch, start, remote_work = remote_state
    if not start and (root / "README.md").exists():
        raise BootstrapError(
            "README.md cục bộ trùng tệp khởi tạo. Dùng thư mục sạch hoặc tạo commit đầu tiên trên remote."
        )
    if branch == WORK:
        raise BootstrapError("Nhánh mặc định trùng tên nhánh khởi tạo.")
    origin = git("config", "--get", "remote.origin.url", optional=True)
    if origin and repository(origin).lower() != slug.lower():
        raise BootstrapError("origin hiện tại trỏ tới repo khác.")
    head = git("rev-parse", "--verify", "HEAD", optional=True)
    marker = git("config", "--local", "--get", "base.initRemote", optional=True)
    tip = git("config", "--local", "--get", "base.initCommit", optional=True)
    parent = git("config", "--local", "--get", "base.initParent", optional=True)
    work = git("rev-parse", "--verify", "refs/heads/" + WORK, optional=True)
    resume = marker == url and git("symbolic-ref", "--short", "HEAD", optional=True) == WORK
    if resume and not tip and parent and head != parent:
        changed = git("diff-tree", "-r", "--no-commit-id", "--name-only", "-z", "HEAD")
        if (
            git("rev-list", "--parents", "-n", "1", "HEAD") == f"{head} {parent}"
            and git("log", "-1", "--format=%s") == "add: initialize Base"
            and (set(changed.split("\0")) - {""}).issubset(p.as_posix() for p in files)
        ):
            tip = head
    if (work or remote_work) and not (
        resume and work == head and (not remote_work or remote_work == tip == head)
    ):
        raise BootstrapError("Nhánh task/init-base đã tồn tại. Kiểm tra nguồn gốc trước khi tiếp tục.")
    if tip and tip != head:
        raise BootstrapError("Nhánh làm việc đã đổi sau commit Base.")
    if head and not resume and head != start:
        raise BootstrapError("Lịch sử cục bộ khác đầu nhánh mặc định. Chọn bản clone sạch của dự án đích.")
    if git("diff", "--cached", "--name-only", optional=True) and not resume:
        raise BootstrapError("Index đang có thay đổi đã stage.")
    if head and git("diff", "--name-only"):
        raise BootstrapError("Thư mục có chỉnh sửa trên tệp được Git theo dõi.")
    if git("config", "--get", "core.hooksPath", optional=True):
        raise BootstrapError(
            "Repo có core.hooksPath riêng. Giữ cấu hình hiện tại và xử lý tích hợp hook trước."
        )

    def hook_directory():
        return Path(git("rev-parse", "--path-format=absolute", "--git-path", "hooks"))

    def hooks_ready(directory):
        for name in HOOKS:
            path = directory / name
            if path.is_symlink() or (
                path.exists() and path.read_bytes() != (source / "hooks/git" / name).read_bytes()
            ):
                raise BootstrapError(f"Hook hiện có cần hợp nhất: {path}")

    if git("rev-parse", "--git-dir", optional=True):
        hooks_ready(hook_directory())
    print(f"GitHub: {slug} | {branch} @ {start or 'repo trống: tạo commit README trên main'}")
    print(f"Cài Git hook, commit, push {WORK} và mở PR vào {branch}.")
    if protect:
        print(f"Tạo ruleset yêu cầu PR vào {branch} trên GitHub.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        probe = Path(tmp)
        run(probe, "git", "init", "-q", "-b", "main")
        if start:
            run(probe, "git", "fetch", "-q", "--depth=1", url, "refs/heads/" + branch)
            if run(probe, "git", "rev-parse", "FETCH_HEAD") != start:
                raise BootstrapError("Nhánh mặc định đã đổi. Xem lại kế hoạch.")
            paths = set(run(probe, "git", "ls-tree", "-rz", "--name-only", "FETCH_HEAD").split("\0"))
            for path, data in files.items():
                spec = "FETCH_HEAD:" + path.as_posix()
                if any(p.as_posix() in paths for p in path.parents) or any(
                    other.startswith(path.as_posix() + "/") for other in paths
                ):
                    raise BootstrapError(f"Đường dẫn xung đột với cây thư mục trên remote: {path}")
                if path.as_posix() in paths:
                    blob = subprocess.run(
                        ["git", "cat-file", "blob", spec], cwd=probe, capture_output=True, check=True
                    ).stdout
                    if blob.replace(b"\r\n", b"\n") != data.replace(b"\r\n", b"\n"):
                        raise BootstrapError(f"Xung đột với tệp trên remote: {path}")
        if not apply:
            print("Chỉ xem trước. Thêm --apply để thực hiện kế hoạch GitHub.")
            return
        if not confirm():
            return
        if not shutil.which("gh"):
            raise BootstrapError("Cài GitHub CLI (gh) và chạy gh auth login để mở PR.")
        run(root, "gh", "auth", "status", "--hostname", "github.com")
        if run(root, "python", "-c", "import markdown_it, yaml", optional=True) is None:
            raise BootstrapError(
                "Hook cần thư viện Python. Chạy python -m pip install -r "
                f'"{source / "hooks/requirements-docs.txt"}".'
            )
        if state(root, url) != (branch, start, remote_work):
            raise BootstrapError("Remote đã đổi. Chạy lại để xem kế hoạch mới.")
        if not start:
            (probe / "README.md").write_text("# " + slug.split("/")[1] + "\n", encoding="utf-8")
            run(probe, "git", "add", "README.md")
            run(probe, "git", "commit", "-qm", "add: initialize repository")
            run(probe, "git", "push", "--force-with-lease=refs/heads/main:", url, "HEAD:refs/heads/main")
            start = run(probe, "git", "rev-parse", "HEAD")
            print(f"Đã tạo main: {start}")
            if state(root, url)[:2] != ("main", start):
                raise BootstrapError(
                    "GitHub chưa xác nhận main là nhánh mặc định. Kiểm tra repo rồi chạy lại."
                )
    if not git("rev-parse", "--git-dir", optional=True):
        git("init", "-q")
    if not origin:
        git("remote", "add", "origin", url)
    git("fetch", url, "refs/heads/" + branch)
    if git("rev-parse", "FETCH_HEAD") != start:
        raise BootstrapError("Nhánh đích đã đổi trong khi chuẩn bị. Chạy lại init.")
    if not resume:
        git("config", "--local", "base.initRemote", url)
        git("config", "--local", "base.initParent", start)
        git("switch", "-c", WORK, "FETCH_HEAD")
    elif not tip and head != start:
        raise BootstrapError("Kiểm tra commit cục bộ trước khi tiếp tục.")
    # Never stage files from an unrelated operation on retry.
    staged = git("diff", "--cached", "--name-only", "-z")
    staged_paths = set(staged.split("\0")) - {""}
    if staged_paths.difference(p.as_posix() for p in files):
        raise BootstrapError("Có tệp đã stage ngoài kế hoạch.")
    install_files()
    return finish(
        root, git, files, source, vault, slug, branch, url, tip, hook_directory(), hooks_ready, protect
    )


def finish(root, git, files, source, vault, slug, branch, url, tip, hooks, hooks_ready, protect):
    hooks_ready(hooks)
    hooks.mkdir(exist_ok=True)
    for name in HOOKS:
        path = hooks / name
        if not path.exists():
            with path.open("xb") as dst:
                dst.write((source / "hooks/git" / name).read_bytes())
        path.chmod(0o755)
    protected = (git("config", "--get-all", "base.protectedBranch", optional=True) or "").splitlines()
    for extra in ({"master", branch} if not protected else {branch}) - set(protected):
        git("config", "--add", "base.protectedBranch", extra)
    git("config", "base.docsRoot", vault.as_posix())
    if not tip:
        git("--literal-pathspecs", "add", "--", *(path.as_posix() for path in files))
        if not git("diff", "--cached", "--name-only"):
            print("Nhánh đích đã có các tài nguyên Base. Đã cài hook cục bộ.")
            return
        git("commit", "-m", "add: initialize Base")
        tip = git("rev-parse", "HEAD")
    git("config", "--local", "base.initCommit", tip)
    remote_ref = "refs/heads/" + WORK
    published = git("ls-remote", url, remote_ref)
    if published and published.split()[0] != tip:
        raise BootstrapError("Nhánh khởi tạo trên remote đã thay đổi. Kiểm tra trước khi tiếp tục.")
    if not published:
        git("push", "--force-with-lease=" + remote_ref + ":", url, tip + ":" + remote_ref)
    print(f"Đã push {WORK} @ {tip}")
    gh = [
        "gh",
        "pr",
        "list",
        "--repo",
        "github.com/" + slug,
        "--head",
        WORK,
        "--base",
        branch,
        "--json",
        "url,headRefOid",
    ]
    prs = json.loads(run(root, *gh, "--state", "all"))
    pr = next((item["url"] for item in prs if item["headRefOid"] == tip), None)
    if not pr:
        pr = run(
            root,
            "gh",
            "pr",
            "create",
            "--repo",
            "github.com/" + slug,
            "--head",
            WORK,
            "--base",
            branch,
            "--title",
            "add: initialize Base",
            "--body",
            "Cài tài nguyên Base và Git hook cho dự án đích.",
        )
    print(pr)
    if protect:
        endpoint = "repos/" + slug + "/rulesets"
        rules = json.loads(run(root, "gh", "api", "--hostname", "github.com", endpoint + "?per_page=100"))
        name = "Base PR: " + branch
        if any(rule["name"] == name for rule in rules):
            print("Ruleset cùng tên đã tồn tại; kiểm tra cấu hình trên GitHub.")
            return
        policy = {
            "name": name,
            "target": "branch",
            "enforcement": "active",
            "conditions": {"ref_name": {"include": ["refs/heads/" + branch], "exclude": []}},
            "rules": [
                {
                    "type": "pull_request",
                    "parameters": {
                        "required_approving_review_count": 1,
                        "dismiss_stale_reviews_on_push": False,
                        "require_code_owner_review": False,
                        "require_last_push_approval": False,
                        "required_review_thread_resolution": True,
                    },
                }
            ],
        }
        run(
            root,
            "gh",
            "api",
            "--hostname",
            "github.com",
            "-X",
            "POST",
            endpoint,
            "--input",
            "-",
            payload=json.dumps(policy),
        )
        print(f"Đã bật ruleset cho {branch}.")
