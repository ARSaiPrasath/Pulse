"""Local contract tests. No GitHub credentials, application imports or outbound calls."""

import base64
import unittest
from unittest.mock import patch

import review


class Rules(unittest.TestCase):
    def test_changed_lines(self):
        diff = "@@ -2,2 +2,3 @@\n same\n-old\n+new\n++plus\n@@ -8 +9 @@\n-old\n+end"
        self.assertEqual(list(review.added_lines(diff)), [3, 4, 9])

    def test_risk_patterns(self):
        source = """
idempotency_key = models.CharField(unique=True)
public_id = models.UUIDField(default=uuid.uuid4())
Notification.objects.get(public_id=value)
logger.info("to %s", notification.recipient_email)
class Example(serializers.ModelSerializer):
    class Meta:
        fields = "__all__"
"""
        self.assertEqual(
            set(review.pulse_checks(source)),
            {
                (2, "PULSE001"),
                (3, "PULSE002"),
                (4, "PULSE003"),
                (5, "PULSE004"),
                (8, "PULSE005"),
            },
        )

    def test_safe_patterns(self):
        source = """
idempotency_key = models.CharField(max_length=255)
public_id = models.UUIDField(default=uuid.uuid4, unique=True)
Notification.objects.get(public_id=value, project=project)
logger.info("delivery %s", delivery.id)
class Example(serializers.ModelSerializer):
    class Meta:
        fields = ["public_id"]
"""
        self.assertEqual(list(review.pulse_checks(source)), [])

    def test_real_ruff(self):
        self.assertIn((1, "F821"), set(review.lint("print(undefined_name)")))
        self.assertIn((1, "invalid-syntax"), set(review.lint("def broken(")))

    def test_security_rules_and_safe_alternatives(self):
        unsafe = """import pickle
import requests
def send(url, data):
    requests.post(url, verify=False, timeout=5)
    return pickle.loads(data)
"""
        self.assertEqual(set(review.lint(unsafe)), {(4, "S501"), (5, "S301")})
        safe = unsafe.replace("pickle", "json").replace("verify=False", "verify=True")
        self.assertEqual(list(review.lint(safe)), [])

    def test_django_html_and_query_checks(self):
        source = """from django.utils.safestring import mark_safe
from django.db.models.expressions import RawSQL
def example(message, query, params):
    return mark_safe(message), RawSQL(query, params)
"""
        self.assertEqual(set(review.lint(source)), {(4, "S308"), (4, "S611")})


class Publishing(unittest.TestCase):
    def setUp(self):
        quiet = patch("builtins.print")
        quiet.start()
        self.addCleanup(quiet.stop)
        self.pr = {"number": 42, "head": {"sha": "abc"}, "changed_files": 1, "state": "open"}
        self.file = {
            "filename": "pulse/views.py",
            "sha": "123",
            "status": "modified",
            "additions": 1,
            "patch": "@@ -1 +1,2 @@\n print(old)\n+print(new)",
        }
        self.source = "print(old)\nprint(new)"
        self.comments = []
        self.responses = []
        self.live = self.pr
        mock = patch.object(review, "api", side_effect=self.api)
        mock.start()
        self.addCleanup(mock.stop)

    def api(self, path, body=None, paginate=False):
        if path == "pulls/42/files?per_page=100" and paginate:
            return [self.file]
        if path == "git/blobs/123":
            return {
                "size": len(self.source),
                "encoding": "base64",
                "content": base64.b64encode(self.source.encode()).decode(),
            }
        if path == "pulls/42/comments?per_page=100" and paginate:
            return self.comments
        if path == "pulls/42":
            return self.live
        if path == "pulls/42/reviews":
            self.responses.append(body)
            return {}
        self.fail(path)

    def test_only_changed_lines_and_no_echo_or_duplicates(self):
        review.review(self.pr, post=True)
        (payload,) = self.responses
        self.assertEqual(payload["commit_id"], "abc")
        self.assertEqual(payload["event"], "COMMENT")
        (comment,) = payload["comments"]
        self.assertEqual(
            (comment["path"], comment["line"], comment["side"]), ("pulse/views.py", 2, "RIGHT")
        )
        self.assertIn("F821", comment["body"])
        self.assertNotIn("new", comment["body"])
        self.comments = [dict(comment, user={"login": "github-actions[bot]"})]
        review.review(self.pr, post=True)
        self.assertEqual(len(self.responses), 1)

    def test_preview_stale_head_and_closed_review_do_not_post(self):
        review.review(self.pr)
        self.live = dict(self.pr, head={"sha": "changed"})
        review.review(self.pr, post=True)
        self.live = dict(self.pr, state="closed")
        review.review(self.pr, post=True)
        self.assertFalse(self.responses)

    def test_clean_file_and_incomplete_diff(self):
        self.source = "raise RuntimeError('must never execute')\nprint(1)"
        review.review(self.pr, post=True)
        self.file.pop("patch")
        self.source = "print(undefined_name)"
        review.review(self.pr, post=True)
        self.assertFalse(self.responses)

    def test_batch_limit(self):
        self.source = "print(missing)\n" * 12
        self.file.update(additions=12, patch="@@ -0,0 +1,12 @@\n" + "+print(missing)\n" * 12)
        review.review(self.pr, post=True)
        self.assertEqual(len(self.responses[0]["comments"]), review.LIMIT)

    def test_security_first_and_no_source_in_review(self):
        self.source = "print(unknown)\n" * 12 + 'password = "only-a-synthetic-test-value"\n'
        self.file.update(additions=13, patch="@@ -0,0 +1,13 @@\n" + "+changed\n" * 13)
        review.review(self.pr, post=True)
        self.assertEqual(len(self.responses), 1)
        comments = self.responses[0]["comments"]
        self.assertEqual(len(comments), review.LIMIT)
        self.assertIn("Security · MEDIUM · S105", comments[0]["body"])
        self.assertEqual(comments[0]["line"], 13)
        self.assertNotIn("synthetic-test-value", str(self.responses))

    def test_tenant_finding_is_security_and_deduplicates(self):
        self.source = "from pulse.models import Notification\nNotification.objects.get(public_id=1)"
        review.review(self.pr, post=True)
        (comment,) = self.responses[0]["comments"]
        self.assertIn("Security · MEDIUM · PULSE003", comment["body"])
        self.comments = [dict(comment, user={"login": "github-actions[bot]"})]
        review.review(self.pr, post=True)
        self.assertEqual(len(self.responses), 1)

    def test_high_security_blocks_preview(self):
        self.source = (
            "import requests\nrequests.get('https://example.com', verify=False, timeout=5)"
        )
        self.assertTrue(review.review(self.pr))
        self.assertFalse(self.responses)
