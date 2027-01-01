"""Evaluate OSV severity metadata against the approved Pulse policy."""

import json
import sys
from pathlib import Path

from cvss import CVSS2, CVSS3, CVSS4
from cvss.exceptions import CVSSError

RANK = {"unknown": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def severity(advisory):
    ratings = []
    label = str(advisory.get("database_specific", {}).get("severity", "")).lower()
    if label == "moderate":
        label = "medium"
    if label in RANK:
        ratings.append(label)
    for item in advisory.get("severity", []):
        vector = item.get("score", "")
        try:
            if item["type"] == "CVSS_V2":
                score = CVSS2(vector).scores()[0]
            elif item["type"] == "CVSS_V3":
                score = CVSS3(vector).scores()[0]
            elif item["type"] == "CVSS_V4":
                score = CVSS4(vector).scores()[0]
            else:
                continue
        except (ValueError, KeyError, CVSSError):
            continue
        ratings.append(
            "critical"
            if score >= 9
            else "high"
            if score >= 7
            else "medium"
            if score >= 4
            else "low"
        )
    return max(ratings, key=RANK.get, default="unknown")


def evaluate(report):
    blocked = False
    for result in report["results"]:
        for package in result["packages"]:
            advisories = package.get("vulnerabilities", [])
            by_id = {a["id"]: a for a in advisories}
            for group in package.get("groups", []):
                members = [by_id[i] for i in group["ids"] if i in by_id]
                highest = max((severity(a) for a in members), key=RANK.get, default="unknown")
                for member in members:
                    member["_group_severity"] = highest
            for advisory in advisories:
                level = advisory.get("_group_severity", severity(advisory))
                action = (
                    "BLOCK"
                    if level in ("critical", "high")
                    else ("ADVISORY" if level == "low" else "REVIEW REQUIRED")
                )
                blocked |= action == "BLOCK"
                print(f"{action} [{level.upper()}] {advisory['id']}")
    return blocked


if __name__ == "__main__":
    sys.exit(1 if evaluate(json.loads(Path(sys.argv[1]).read_text(encoding="utf8"))) else 0)
