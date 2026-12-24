import os
import unittest
from unittest.mock import patch

import pymupdf
from fastapi.testclient import TestClient

from backend.app import core
from backend.app.main import app

class CoreTests(unittest.TestCase):
    def test_chunking_overlaps_and_terminates(self):
        text = "abcdefghij" * 300
        chunks = core.chunk_text(text, size=100, overlap=20)
        self.assertEqual(chunks[0][-20:], chunks[1][:20])
        self.assertTrue(chunks[-1].endswith(text[-20:]))
        with self.assertRaises(ValueError):
            core.chunk_text(text, size=10, overlap=10)

    def test_retrieval_ranking(self):
        hits = core.rank_chunks([1, 0], [[0, 1], [1, 0]], ["irrelevant", "python"], 1)
        self.assertEqual(hits[0]["text"], "python")
        self.assertEqual(hits[0]["id"], "C2")

    def test_pdf_extraction(self):
        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text((72, 72), "Python developer with practical experience building APIs using FastAPI.")
        data = doc.tobytes()
        doc.close()
        self.assertIn("FastAPI", core.parse_cv("cv.pdf", data))
        with self.assertRaises(core.AnalysisError):
            core.parse_cv("cv.txt", data)

    @patch.dict(os.environ, {"GEMINI_API_KEY":"test"}, clear=True)
    @patch("backend.app.core.retrieval_vectors", side_effect=lambda chunks, reqs: ([[1.0, 0.0]] * (len(chunks) + len(reqs)), "semantic"))
    @patch("backend.app.core.httpx.Client")
    @patch("backend.app.core.llm_json")
    def test_report_rejects_unretrieved_evidence(self, llm, client, retrieval):
        llm.side_effect = [
            ({"requirements":[{"text":"Python experience", "priority":"required"}]}, {"provider":"gemini", "model":"test"}),
            ({"assessments":[{"requirement_id":"R1", "status":"matched", "evidence_ids":["C999"], "explanation":"claimed"}]}, {"provider":"groq", "model":"test"}),
        ]
        report = core.analyze("Python developer with experience in backend applications. " * 3, "Python experience required.")
        self.assertEqual(report["score"], 0)
        self.assertEqual(report["requirements"][0]["status"], "not_enough_evidence")
        self.assertEqual(report["requirements"][0]["evidence"], [])

    def test_api_validation(self):
        client = TestClient(app)
        self.assertEqual(client.get("/health").status_code, 200)
        r = client.post("/analyze", files={"cv":("cv.txt", b"test")}, data={"job_description":"x" * 100, "consent":"false"})
        self.assertEqual(r.status_code, 400)

if __name__ == "__main__":
    unittest.main()
