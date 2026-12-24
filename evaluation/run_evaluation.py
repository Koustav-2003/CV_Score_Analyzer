import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.core import analyze

cases = json.loads((Path(__file__).parent / "cases.json").read_text(encoding="utf-8"))
for case in cases:
    print(f"\n{case['name']}")
    print(f"Review: {case['review']}")
    try:
        report = analyze(case["cv_text"], case["job_description"])
        print(f"Retrieval: {report['retrieval_method']}; models: {report['models_used']}")
        for item in report["requirements"]:
            print(f"  {item['status']}: {item['requirement']}")
    except Exception as exc:
        print(f"  Analysis failed: {exc}")
