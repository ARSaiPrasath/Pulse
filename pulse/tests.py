from unittest.mock import patch

import redis
from django.db import OperationalError
from django.test import SimpleTestCase
from django.urls import reverse
from rest_framework.test import APIClient


class HealthTests(SimpleTestCase):
    def setUp(self):
        self.client = APIClient()

    @patch("pulse.health.redis.Redis.from_url")
    @patch("pulse.health.connection")
    def test_healthy_dependencies(self, db, redis_client):
        redis_client.return_value.__enter__.return_value.ping.return_value = True
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"status": "ok", "checks": {"postgres": "ok", "redis": "ok"}},
        )
        db.cursor.return_value.__enter__.return_value.execute.assert_called_once_with(
            "SELECT 1"
        )

    @patch("pulse.health.redis.Redis.from_url")
    @patch("pulse.health.connection")
    def test_postgres_unavailable(self, db, redis_client):
        db.cursor.side_effect = OperationalError("db secret")
        redis_client.return_value.__enter__.return_value.ping.return_value = True
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["checks"], {"postgres": "unavailable", "redis": "ok"})
        self.assertNotIn("db secret", response.content.decode())

    @patch("pulse.health.redis.Redis.from_url")
    @patch("pulse.health.connection")
    def test_redis_unavailable(self, db, redis_client):
        redis_client.return_value.__enter__.return_value.ping.side_effect = (
            redis.exceptions.ConnectionError("redis secret")
        )
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["checks"], {"postgres": "ok", "redis": "unavailable"})
        self.assertNotIn("redis secret", response.content.decode())
