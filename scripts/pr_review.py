import os
import re
import sys
from pathlib import Path

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.reviewer import review_diff  # noqa: E402

MARKER = "<!-- ai-code-review -->"
MAX_DIFF_CHARS = 60000
IGNORED_FILENAMES = {"package-lock.json", "yarn.lock", "poetry.lock", "pnpm-lock.yaml"}
BINARY_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg",
    ".pdf", ".zip", ".gz", ".tar", ".exe", ".dll", ".so", ".bin", ".woff", ".woff2"
}
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}
GITHUB_API = "https://api." + "github.com"

def filter_diff(raw_diff: str) -> tuple[str, bool]:
    sections = re.split(r"(?=^diff --git )", raw_diff, flags=re.MULTILINE)
    kept = []

    for section in sections:
        if not section.strip():
            continue
        match = re.match(r"^diff --git a/(.+?) b/(.+)", section)
        if match:
            file_path = match.group(2).strip()
            name = Path(file_path).name.lower()
            ext = Path(file_path).suffix.lower()
            if name in IGNORED_FILENAMES or ext in BINARY_EXTENSIONS:
                continue
        if "Binary files " in section and " differ" in section:
            continue
        kept.append(section)

    filtered = "".join(kept).strip()
    truncated = False
    if len(filtered) > MAX_DIFF_CHARS:
        filtered = filtered[:MAX_DIFF_CHARS]
        truncated = True
    return filtered, truncated

def format_comment(review: dict, truncated: bool) -> str:
    summary = review.get("summary", "Automated code review complete.")
    issues = review.get("issues", [])

    counts = {"high": 0, "medium": 0, "low": 0}
    for issue in issues:
        sev = str(issue.get("severity", "low")).lower()
        if sev in counts:
            counts[sev] += 1

    sorted_issues = sorted(
        issues,
        key=lambda item: SEVERITY_ORDER.get(str(item.get("severity", "low")).lower(), 3)
    )

    lines = [
        MARKER,
        "## AI Code Review",
        "",
        summary,
        "",
        f"**Severity breakdown:** High: {counts['high']} | Medium: {counts['medium']} | Low: {counts['low']}",
    ]

    if truncated:
        lines.append("\n> *Note: Diff exceeded 60,000 characters and was truncated before review.*")

    lines.append("")

    if not sorted_issues:
        lines.append("No significant issues found in this pull request.")
        return "\n".join(lines)

    lines.extend([
        "| File | Line | Severity | Category | Problem | Suggested Fix |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ])

    for issue in sorted_issues[:20]:
        file_name = str(issue.get("file", "unknown")).replace("|", "\\|")
        line_num = str(issue.get("line", "-"))
        sev = str(issue.get("severity", "low")).upper()
        cat = str(issue.get("category", "general")).replace("|", "\\|")
        prob = str(issue.get("problem", "")).replace("\n", " ").replace("|", "\\|")
        fix = str(issue.get("fix", "")).replace("\n", " ").replace("|", "\\|")
        lines.append(f"| `{file_name}` | {line_num} | **{sev}** | {cat} | {prob} | {fix} |")

    return "\n".join(lines)

def main() -> int:
    token = os.getenv("GITHUB_TOKEN")
    api_key = os.getenv("ANTHROPIC_API_KEY")
    repo = os.getenv("GITHUB_REPOSITORY")
    pr_number = os.getenv("PR_NUMBER")

    if not all([token, api_key, repo, pr_number]):
        print("Error: Missing one or more required environment variables.", file=sys.stderr)
        return 1

    base_headers = {
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    try:
        diff_resp = requests.get(
            f"{GITHUB_API}/repos/{repo}/pulls/{pr_number}",
            headers={**base_headers, "Accept": "application/vnd.github.v3.diff"},
            timeout=30,
        )
        diff_resp.raise_for_status()

        filtered_diff, truncated = filter_diff(diff_resp.text)
        if not filtered_diff:
            return 0

        review = review_diff(filtered_diff)
        body = format_comment(review, truncated)

        comments_url = f"{GITHUB_API}/repos/{repo}/issues/{pr_number}/comments"
        comments_resp = requests.get(
            comments_url,
            headers={**base_headers, "Accept": "application/vnd.github+json"},
            timeout=30,
        )
        comments_resp.raise_for_status()

        existing_id = None
        for comment in comments_resp.json():
            if MARKER in (comment.get("body") or ""):
                existing_id = comment.get("id")
                break

        if existing_id:
            patch_resp = requests.patch(
                f"{GITHUB_API}/repos/{repo}/issues/comments/{existing_id}",
                headers={**base_headers, "Accept": "application/vnd.github+json"},
                json={"body": body},
                timeout=30,
            )
            patch_resp.raise_for_status()
        else:
            post_resp = requests.post(
                comments_url,
                headers={**base_headers, "Accept": "application/vnd.github+json"},
                json={"body": body},
                timeout=30,
            )
            post_resp.raise_for_status()

        return 0
    except Exception as exc:
        print(f"PR review failed: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    sys.exit(main())
