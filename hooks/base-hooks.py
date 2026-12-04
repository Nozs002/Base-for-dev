"""Read-only Codex hook handlers for a Base installation."""

import json
from pathlib import Path
import re
import subprocess
import sys


SCOPE_FILE = ".agent-system/local/hook-scope.json"
PATCH_PATH = re.compile(r"^\*\*\* (?:Add File|Update File|Delete File|Move to): (.+)$")
PATCH_MARKERS = {"*** Begin Patch", "*** End Patch", "*** End of File"}


def local_path(root, cwd, value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Thiếu đường dẫn.")
    path = (cwd / value).resolve()
    if path == root or not path.is_relative_to(root):
        raise ValueError("Đường dẫn nằm ngoài vùng tệp của repo đích.")
    return path


def load_scope(root):
    path = root / SCOPE_FILE
    if not path.exists():
        return None
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or not isinstance(data.get("write_paths"), list):
        raise ValueError("Phạm vi hook cần danh sách write_paths.")
    allowed = []
    for value in data["write_paths"]:
        allowed.append((local_path(root, root, value), value.endswith(("/", "\\"))))
    evidence = data.get("verification_file")
    return allowed, local_path(root, root, evidence) if evidence is not None else None


def deny(reason):
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse",
        "permissionDecision": "deny",
        "permissionDecisionReason": reason,
    }}


def check_main_branch(root):
    if not (root / ".git").exists():
        return {}
    try:
        current = subprocess.run(
            ["git", "symbolic-ref", "--quiet", "HEAD"], cwd=root,
            capture_output=True, timeout=2, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return deny("Base chưa xác định được nhánh Git. Kiểm tra Git trước khi sửa tệp.")
    if current.returncode not in (0, 1):
        return deny("Base chưa xác định được nhánh Git. Kiểm tra repo trước khi sửa tệp.")
    if current.returncode == 0 and current.stdout.strip() == b"refs/heads/main":
        return deny("Base chặn sửa tệp trực tiếp trên main. Chuyển sang nhánh làm việc trước khi sửa.")
    return {}


def check_patch(payload, root, cwd, allowed):
    tool_input = payload.get("tool_input")
    patch = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not isinstance(patch, str):
        return deny("Base chưa đọc được danh sách tệp trong bản vá có phạm vi kiểm soát.")
    lines = patch.splitlines()
    if not lines or lines[0] != "*** Begin Patch" or lines[-1] != "*** End Patch":
        return deny("Base chưa nhận diện được cấu trúc bản vá.")
    paths = []
    for line in lines:
        match = PATCH_PATH.fullmatch(line)
        if match:
            paths.append(local_path(root, cwd, match[1]))
        elif line.startswith("*** ") and line not in PATCH_MARKERS:
            return deny("Base gặp chỉ thị tệp chưa hỗ trợ trong bản vá.")
    if not paths:
        return deny("Base chưa xác định được tệp cần sửa trong bản vá.")
    scope_file = (root / SCOPE_FILE).resolve()
    for path in paths:
        if path == scope_file or not any(path == entry or (tree and path.is_relative_to(entry))
                                         for entry, tree in allowed):
            return deny(f"Tệp ngoài phạm vi Base đang kiểm soát: {path.relative_to(root)}")
    return {}


def response(payload, root):
    event = payload.get("hook_event_name")
    cwd = Path(payload["cwd"]).resolve()
    if not cwd.is_relative_to(root) or not (root / ".agent-system/project.json").is_file():
        return {}
    is_patch = event == "PreToolUse" and payload.get("tool_name") == "apply_patch"
    if is_patch and (decision := check_main_branch(root)):
        return decision
    try:
        scope = load_scope(root)
        if event == "SessionStart":
            message = "Base: đọc AGENTS.md và mở workflow phù hợp trước khi làm việc."
            if scope is not None:
                message += " Phạm vi sửa bằng apply_patch đang được kiểm tra."
            return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": message}}
        if scope is None:
            return {}
        allowed, evidence = scope
        if is_patch:
            return check_patch(payload, root, cwd, allowed)
        if event == "Stop" and evidence is not None and not evidence.is_file():
            return {"systemMessage": "Base: chưa thấy tệp bằng chứng đã khai báo. Ghi rõ phần kiểm chứng còn thiếu khi bàn giao."}
    except (OSError, ValueError, RuntimeError):
        message = "Base không đọc được phạm vi hook hoặc đường dẫn tệp. Kiểm tra cấu hình nhiệm vụ trước khi sửa."
        if is_patch:
            return deny(message)
        return {"systemMessage": message}
    return {}


def main():
    # Installed location: <repo>/.agent-system/hooks/base-hooks.py.
    root = Path(__file__).resolve().parents[2]
    try:
        payload = json.load(sys.stdin)
        output = response(payload, root) if isinstance(payload, dict) else {}
    except (KeyError, TypeError, ValueError, OSError, RuntimeError):
        output = {"systemMessage": "Base không đọc được dữ liệu sự kiện hook."}
    print(json.dumps(output, ensure_ascii=True))


if __name__ == "__main__":
    main()
