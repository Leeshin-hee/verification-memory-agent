"""ch9 주문 조회/요청 도구를 로컬 예제 조회/검증으로 교체."""

import os, json, subprocess, sys, tempfile
from pathlib import Path
from mcp.server.fastmcp import FastMCP
from config import ROOT, SEP

mcp = FastMCP("csv-repair", log_level="ERROR")
folder = Path(os.getenv("RECALL_DIR", ROOT / "runtime"))
folder.mkdir(exist_ok=True)
db = folder / "history.json"
target = folder / "export.py"


def source(enc, sep):
    assert enc in ("utf-8", "utf-8-sig") and sep in SEP.values()
    return f"""import csv
with open('bike.csv','w',encoding={enc!r},newline='') as f:
    csv.writer(f, delimiter={sep!r}).writerows([['대여소','건수'],['오산',3]])
"""


@mcp.tool()
def inspect_project(profile: str) -> dict:
    """현재 프로필과 직전 성공 및 실패 기록 조회."""
    memory = json.loads(db.read_text(encoding="utf8")) if db.exists() else {}
    return dict(
        profile=profile,
        sep=SEP[profile],
        code=target.read_text(encoding="utf8") if target.exists() else "미생성",
        memory=memory,
    )


@mcp.tool()
def verify_patch(profile: str, enc: str, sep: str) -> dict:
    """허용된 템플릿만 임시 폴더에서 실행하고 바이트를 독립 비교."""
    state = inspect_project(profile)
    mem = state["memory"]
    code = source(enc, sep)
    with tempfile.TemporaryDirectory() as d:
        p = subprocess.run(
            [sys.executable, "-I", "-c", code], cwd=d, capture_output=True, timeout=5
        )
        raw = (Path(d) / "bike.csv").read_bytes() if not p.returncode else b""
    expected = ("대여소@건수\r\n오산@3\r\n".replace("@", state["sep"])).encode(
        "utf-8-sig"
    )
    ok = raw == expected
    pair = [enc, sep]
    if ok:
        tmp = folder / "export.tmp"
        tmp.write_text(code, encoding="utf8")
        tmp.replace(target)
        mem["verified"] = pair
    else:
        failed = mem.setdefault(profile, [])
        if pair not in failed:
            failed.append(pair)
    tmp = folder / "history.tmp"
    tmp.write_text(json.dumps(mem), encoding="utf8")
    tmp.replace(db)
    return dict(
        ok=ok,
        bom=raw.startswith(b"\xef\xbb\xbf"),
        delimiter=state["sep"].encode() in raw,
        error=p.stderr.decode(errors="replace")[:150],
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
