import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.app import core
from backend.app import main

class FeatureTests(unittest.TestCase):
    def setUp(self):
        main._requests.clear()

    def test_fallback_reports_provider_actually_used(self):
        providers = [("gemini", "primary", "a"), ("groq", "backup", "b")]
        with patch.object(core, "call_model", side_effect=[core.AnalysisError("unavailable"), ({"ok": True}, "routed-model")]):
            result, used = core.llm_json(None, providers, "", {})
        self.assertTrue(result["ok"])
        self.assertEqual(used, {"provider": "groq", "model": "routed-model"})

    def test_api_token_enforced(self):
        client = TestClient(main.app)
        with patch.dict(os.environ, {"API_ACCESS_TOKEN":"secret", "REQUIRE_API_TOKEN":"true"}):
            response = client.post("/analyze", files={"cv": ("cv.pdf", b"content")}, data={"job_description": "job description " * 5, "consent":"true"})
        self.assertEqual(response.status_code, 401)

    def test_rate_limit_is_enforced(self):
        client = TestClient(main.app)
        with patch.dict(os.environ, {"API_ACCESS_TOKEN":"", "REQUIRE_API_TOKEN":"false"}), patch.object(main, "RATE_LIMIT", 1):
            first = client.post("/analyze", files={"cv": ("cv.pdf", b"content")}, data={"job_description":"job description " * 5, "consent":"false"})
            second = client.post("/analyze", files={"cv": ("cv.pdf", b"content")}, data={"job_description":"job description " * 5, "consent":"false"})
        self.assertEqual(first.status_code, 400)
        self.assertEqual(second.status_code, 429)

    def test_semantic_failure_falls_back_to_keywords(self):
        with patch.object(core, "embedding_model", side_effect=RuntimeError("unavailable")):
            vectors, method = core.retrieval_vectors(["python developer"], ["python"])
        self.assertEqual(method, "keyword fallback")
        self.assertEqual(len(vectors), 2)

if __name__ == "__main__":
    unittest.main()
