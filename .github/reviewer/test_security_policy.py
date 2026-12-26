import unittest
from unittest.mock import patch

from security_policy import evaluate, severity


class PolicyTests(unittest.TestCase):
    def test_cvss_vector_and_database_label(self):
        vector = "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"
        self.assertEqual(severity({"severity": [{"type": "CVSS_V3", "score": vector}]}), "critical")
        self.assertEqual(severity({"database_specific": {"severity": "MODERATE"}}), "medium")
        self.assertEqual(
            severity({"severity": [{"type": "CVSS_V3", "score": "invalid"}]}), "unknown"
        )

    def test_threshold_and_group_aliases(self):
        for label in ("low", "medium", "high", "critical", "unknown"):
            with self.subTest(label=label), patch("builtins.print"):
                report = {
                    "results": [
                        {
                            "packages": [
                                {
                                    "vulnerabilities": [
                                        {"id": "A", "database_specific": {"severity": label}},
                                        {"id": "B"},
                                    ],
                                    "groups": [{"ids": ["A", "B"]}],
                                }
                            ]
                        }
                    ]
                }
                self.assertEqual(evaluate(report), label in {"high", "critical"})
