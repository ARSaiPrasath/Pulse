"""Review changed Python lines as data. Never import or execute PR files."""

import argparse
import ast
import base64
import json
import os
import re
import subprocess
from pathlib import Path

LIMIT = 10
MAX_BYTES = 512 * 1024
# Fixed messages keep source strings and possible secrets out of public comments.
RULES = {
    "F821": "This name is undefined. Check the spelling or missing import.",
    "F823": "This local variable is read before assignment. Check each branch.",
    "B006": "A mutable default can leak state between calls. Create it inside the function.",
    "B012": "Control flow in finally can swallow a failure. Move it outside the cleanup block.",
    "B023": "This closure captures a loop variable. Bind its current value before deferring work.",
    "DTZ003": "Use an aware UTC timestamp to keep scheduling comparisons consistent.",
    "DTZ005": "Pass a timezone or use Django timezone.now() for an aware timestamp.",
}
SECURITY_RULES = {
    "DJ006": "Use a ModelForm field allowlist to avoid exposing new model fields.",
    "DJ007": "List editable form fields explicitly to protect internal fields from modification.",
    "S102": "Avoid executing dynamically constructed Python. Parse the expected data format.",
    "S105": "Possible hardcoded credential. Use environment configuration or a synthetic test value.",
    "S106": "Possible credential passed as a literal. Read real credentials from configuration.",
    "S107": "Avoid a credential as a default argument. Require explicit configuration.",
    "S113": "Set a request timeout so a provider cannot tie up a worker indefinitely.",
    "S301": "Pickle can execute code during loading. Use a validated data format for messages.",
    "S307": "Avoid evaluating expressions from data. Parse and validate the expected values.",
    "S308": "Review the trust boundary before marking HTML safe. Keep template escaping enabled.",
    "S323": "Use a verified TLS context for provider connections.",
    "S501": "Enable TLS certificate verification before transmitting notification data.",
    "S506": "Use a safe YAML loader when reading external data.",
    "S602": "Avoid shell interpretation of dynamic arguments. Pass an argument list instead.",
    "S608": "Review constructed SQL. Bind values through query parameters or the ORM.",
    "S610": "Review Django extra() for dynamic SQL. Prefer ORM expressions with bound values.",
    "S611": "Keep RawSQL text constant and supply data as separate query parameters.",
}
PULSE = {
    "PULSE001": "A globally unique idempotency key blocks legitimate reuse across projects. "
    "Use a database constraint on (project, idempotency_key).",
    "PULSE002": "A UUID default evaluated at import time gets reused. Pass the generator callable.",
    "PULSE003": "A notification lookup by public ID alone can cross projects. Include the "
    "authenticated project in the lookup and test another project's key.",
    "PULSE004": "This log argument can expose private notification data. Log a correlation "
    "ID and sanitized error category instead.",
    "PULSE005": "Listing every model field in a serializer can expose internal IDs or key "
    "verifiers. Specify the public fields individually.",
}
SECURITY_CODES = set(SECURITY_RULES) | {"PULSE003", "PULSE004", "PULSE005"}
HIGH_SECURITY_CODES = {"S102", "S301", "S307", "S323", "S501", "S602"}


def added_lines(patch):
    line = None
    for item in patch.splitlines():
        header = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", item)
        if header:
            line = int(header[1])
        elif line is not None and item.startswith(("+", " ")):
            if item.startswith("+"):
                yield line
            line += 1


def dotted_name(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        return ".".join([node.id, *reversed(parts)])
    return ""


def pulse_checks(source):
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return  # The syntax check below reports parse errors.
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and any(
            dotted_name(base).split(".")[-1] == "ModelSerializer" for base in node.bases
        ):
            for meta in node.body:
                if isinstance(meta, ast.ClassDef) and meta.name == "Meta":
                    for attr in meta.body:
                        if (
                            isinstance(attr, ast.Assign)
                            and dotted_name(attr.targets[0]) == "fields"
                            and isinstance(attr.value, ast.Constant)
                            and attr.value.value == "__all__"
                        ):
                            yield attr.lineno, "PULSE005"
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(node.value, ast.Call):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            call = node.value
            if any(isinstance(t, ast.Name) and t.id == "idempotency_key" for t in targets):
                for kw in call.keywords:
                    if (
                        kw.arg == "unique"
                        and isinstance(kw.value, ast.Constant)
                        and kw.value.value is True
                    ):
                        yield kw.lineno, "PULSE001"
        if not isinstance(node, ast.Call):
            continue
        name = dotted_name(node.func)
        if not name:
            continue
        if name in ("UUIDField", "models.UUIDField"):
            for kw in node.keywords:
                if (
                    kw.arg == "default"
                    and isinstance(kw.value, ast.Call)
                    and dotted_name(kw.value.func) in ("uuid4", "uuid.uuid4")
                ):
                    yield kw.lineno, "PULSE002"
        if (
            name == "Notification.objects.get"
            and not node.args
            and {kw.arg for kw in node.keywords} == {"public_id"}
        ):
            yield node.lineno, "PULSE003"
        if re.fullmatch(
            r"(?:logger|logging|log)\.(?:debug|info|warning|error|exception|critical)", name
        ):
            for arg in [*node.args, *(kw.value for kw in node.keywords)]:
                if any(
                    isinstance(n, (ast.Name, ast.Attribute))
                    and (n.id if isinstance(n, ast.Name) else n.attr)
                    in {"recipient_email", "secret_hash", "raw_api_key", "raw_provider_response"}
                    for n in ast.walk(arg)
                ):
                    yield arg.lineno, "PULSE004"


def lint(source):
    result = subprocess.run(
        [
            "ruff",
            "check",
            "--isolated",
            "--no-cache",
            "--target-version",
            "py312",
            "--select",
            ",".join([*RULES, *SECURITY_RULES]),
            "--output-format",
            "json",
            "-",
        ],
        input=source.encode(),
        check=False,
        capture_output=True,
        timeout=20,
        env={k: v for k, v in os.environ.items() if k != "GH_TOKEN"},
    )
    if result.returncode not in (0, 1):
        raise RuntimeError("Ruff could not complete the review")
    for diagnostic in json.loads(result.stdout):
        yield diagnostic["location"]["row"], diagnostic["code"] or "invalid-syntax"
    yield from pulse_checks(source)


def api(path, body=None, paginate=False):
    cmd = ["gh", "api", f"repos/{os.environ['GITHUB_REPOSITORY']}/{path}"]
    if paginate:
        cmd += ["--paginate", "--slurp"]
    if body is not None:
        cmd += ["--method", "POST", "--input", "-"]
    raw = subprocess.check_output(cmd, input=json.dumps(body).encode() if body else None)
    data = json.loads(raw)
    return [item for page in data for item in page] if paginate else data


def review(pr, post=False):
    path = f"pulls/{int(pr['number'])}"
    sha = pr["head"]["sha"]
    files = api(f"{path}/files?per_page=100", paginate=True)
    if len(files) != pr["changed_files"]:
        raise RuntimeError("PR file list is incomplete or the revision changed")
    security, general = [], []
    skipped = scanned = 0
    messages = {
        **RULES,
        **SECURITY_RULES,
        **PULSE,
        "invalid-syntax": "Invalid Python syntax. Check this statement.",
    }
    for file in files:
        name = file["filename"]
        if not name.endswith(".py") or file["status"] == "removed":
            continue
        if not file.get("patch"):
            skipped += 1
            continue
        if not file["additions"]:
            continue
        added = set(added_lines(file.get("patch") or ""))
        if len(added) != file["additions"]:
            skipped += 1
            continue
        blob = api(f"git/blobs/{file['sha']}")
        if blob["size"] > MAX_BYTES or blob["encoding"] != "base64":
            skipped += 1
            continue
        try:
            source = base64.b64decode(blob["content"]).decode("utf-8-sig")
        except UnicodeDecodeError:
            skipped += 1
            continue
        scanned += 1
        for line, code in sorted(set(lint(source))):
            if line in added and code in messages:
                is_security = code in SECURITY_CODES
                group = security if is_security else general
                level = "HIGH" if code in HIGH_SECURITY_CODES else "MEDIUM"
                label = f"Security · {level} · " if is_security else ""
                group.append(
                    {
                        "path": name,
                        "line": line,
                        "side": "RIGHT",
                        "body": f"**{label}{code}** · {messages[code]}",
                    }
                )

    high = [item for item in security if item["body"].startswith("**Security · HIGH ·")]
    findings = high + [item for item in security if item not in high] + general
    print(
        f"Scanned {scanned} Python files. Skipped {skipped}. Findings: {len(findings)}. Security: {len(security)}."
    )
    if skipped:
        print("::warning::Some Python files exceeded review limits or lacked a complete text diff.")
    if not post:
        for item in findings[:LIMIT]:
            print(f"Preview, line {item['line']} · {item['body']}")
        return bool(high)
    if not findings:
        return
    existing = api(f"{path}/comments?per_page=100", paginate=True)
    seen = {
        (c["path"], c.get("line"), c["body"])
        for c in existing
        if (c.get("user") or {}).get("login") == "github-actions[bot]" and c.get("side") == "RIGHT"
    }
    fresh = [c for c in findings if (c["path"], c["line"], c["body"]) not in seen]
    if not fresh:
        return
    current = api(path)
    if current["head"]["sha"] != sha or current["state"] != "open":
        print("Skipping an outdated or closed pull request.")
        return
    api(
        f"{path}/reviews",
        {
            "commit_id": sha,
            "event": "COMMENT",
            "comments": fresh[:LIMIT],
            "body": f"Pulse static review · {min(len(fresh), LIMIT)} of {len(fresh)} new findings. "
            "Advisory only. Please verify each finding against the intended behavior.",
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--post", action="store_true")
    args = parser.parse_args()
    if args.post and os.environ["GITHUB_EVENT_NAME"] != "pull_request_target":
        parser.error("Publishing requires the trusted base workflow")
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_bytes())
    blocked = review(event["pull_request"], args.post)
    if blocked:
        print("::error::High security findings require remediation.")
        raise SystemExit(1)
