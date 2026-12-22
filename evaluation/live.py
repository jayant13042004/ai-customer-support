"""Small opt-in provider comparison. Never prints credentials or chat content."""

import json
from pathlib import Path

from app.retrieval import ingest

from evaluation.cases import cases
from evaluation.run import evaluate

if __name__ == "__main__":
    ingest()
    results = []
    for provider in ["gemini", "groq"]:
        for case in cases():
            if case["id"] not in ("1-0", "8-0", "22-0", "29-0"):
                continue
            a = evaluate(case, provider)
            result = dict(
                provider=provider,
                case=case["id"],
                intent=a["intent"],
                outcome=a["outcome"],
                matched=all(a[k] == case[k] for k in ("intent", "tools", "outcome"))
                and a["fragment"],
                reason=a["reason"],
                ms=round(a["latency"]),
                calls=[
                    dict(
                        status=u.get("status"),
                        model=u["model"],
                        tokens=u["tokens"].get("total_tokens"),
                    )
                    for u in a["usage"]
                ],
            )
            results.append(result)
            print(result, flush=True)
    Path("evaluation/live.json").write_text(
        json.dumps(results, indent=2), encoding="utf8"
    )
