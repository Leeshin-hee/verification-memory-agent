"""실험은 임시 폴더로 격리하고 외부 모델을 사용하지 않는다."""

import tempfile, csv, itertools
from project import *
from pathlib import Path


async def evaluate(folder):
    os.environ["RECALL_DIR"] = str(folder)
    os.environ.pop("GEMINI_API_KEY", None)
    db = folder / "history.json"
    file = folder / "export.py"
    rows = []
    async with create_runtime() as call:
        g = build_graph(call)
        for policy, old, new, enc, failed, q in itertools.product(
            ["reuse", "change", "merge", "full", "spec"],
            SEP,
            SEP,
            ["utf-8", "utf-8-sig"],
            [False, True],
            CASES,
        ):
            fixture = {"verified": [enc, SEP[old]]}
            if failed:
                fixture[new] = [["utf-8", SEP[new]]]
            db.write_text(json.dumps(fixture))
            file.unlink(missing_ok=True)
            r = await run(g, q, new, policy, "y")
            a = r["attempts"]
            assert file.exists() and r["status"] == "verified"
            assert json.loads(db.read_text())["verified"] == ["utf-8-sig", SEP[new]]
            rows.append(
                [
                    policy,
                    old,
                    new,
                    enc,
                    int(failed),
                    r["emotion"],
                    int(a[0]["ok"]),
                    len(a) - 1,
                    int(a[0]["bom"]),
                    int(a[0]["delimiter"]),
                    r["status"],
                ]
            )
        before = (db.read_bytes(), file.read_bytes())
        assert (await run(g, CASES[0], "erp", decision="n"))["status"] == "rejected"
        assert (await run(g, "날씨", "erp", decision="y"))["status"] == "handoff"
        assert before == (db.read_bytes(), file.read_bytes())
        for q in [
            "CSV 저장 오류 고쳐줘",
            "CSV 저장 에러",
            "CSV 내보내기가 깨져",
            "한글이 깨져",
            "CSV 저장 오류인데 답답하지 않아",
            "CSV 저장 오류 원인만 알려줘",
        ]:
            r = await run(g, q, "erp", decision="n")
            print(q, r["emotion"], r["status"], [d[:3] for d in r["docs"]])
    with open("results.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            "policy old new encoding failure emotion first retry bom delimiter status".split()
        )
        w.writerows(rows)
    for name in ["reuse", "change", "merge", "full", "spec"]:
        print(name, sum(row[6] for row in rows if row[0] == name))


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        asyncio.run(evaluate(Path(d)))
