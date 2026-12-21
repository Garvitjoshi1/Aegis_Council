"""Run the sample prompts through the pipeline without starting a server.

Usage: python scripts/demo.py
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
os.environ.setdefault("AEGIS_AUDIT_DB", "demo_audit.db")

from aegis.config import get_settings  # noqa: E402
from aegis.pipeline import AegisPipeline  # noqa: E402


async def main() -> None:
    pipeline = AegisPipeline(get_settings())
    samples = json.load(open(os.path.join(os.path.dirname(__file__), "..",
                                          "examples", "sample_prompts.json")))
    for sample in samples:
        result = await pipeline.council_run(sample["text"])
        print(f"\n=== {sample['name']} ===")
        print("Redacted :", result["redacted_prompt"])
        print("Findings :", [(f["type"], f["severity"]) for f in result["findings"]])
        print("Decision :", result["decision"], "| agreement:",
              result["consensus"]["agreement_score"])
        print("Final    :", result["final_answer"])
    print("\nAudit chain:", pipeline.audit.verify())


if __name__ == "__main__":
    asyncio.run(main())
