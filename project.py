"""ch9_starter project.py의 StateGraph, 중단/재개, 워커 구조 변형."""

import asyncio, sys, argparse, os, json
from contextlib import asynccontextmanager
from uuid import uuid4
from typing_extensions import TypedDict
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from rag_tools import search_policy
from config import ROOT, STYLE_RULES, SEP, CASES


class State(TypedDict, total=False):
    message: str
    profile: str
    policy: str
    emotion: str
    docs: list
    system: dict
    queue: list
    attempts: list
    reply: str
    status: str


@asynccontextmanager
async def create_runtime():
    server = StdioServerParameters(
        command=sys.executable,
        args=[str(ROOT / "mcp_server.py")],
        env={"RECALL_DIR": os.getenv("RECALL_DIR", str(ROOT / "runtime"))},
    )
    async with stdio_client(server) as streams, ClientSession(*streams) as session:
        await session.initialize()

        async def call(name, **kw):
            r = await session.call_tool(name, kw)
            if r.isError:
                raise RuntimeError(r.content[0].text)
            return json.loads(r.content[0].text)

        yield call


def build_graph(call):
    def analyze(s):
        q = s["message"]
        emotion = (
            "답답함"
            if any(w in q for w in ["답답", "짜증", "지쳤"])
            else "불안" if "불안" in q else "중립"
        )
        return dict(emotion=emotion, attempts=[])

    def document(s):
        return dict(docs=search_policy(s["message"]))

    async def system(s):
        return dict(system=await call("inspect_project", profile=s["profile"]))

    def research(s):
        x = s["system"]
        mem = x["memory"]
        old = mem.get("verified", ["utf-8", ","])
        docs = {d[:3]: d for d in s["docs"]}
        if (
            "csv" not in s["message"].lower()
            or "utf-8-sig" not in docs.get("1.1", "")
            or "현재 실행 프로필" not in docs.get("1.2", "")
        ):
            return dict(queue=[])
        enc = "utf-8-sig"
        current = [old[0], x["sep"]]
        merged = [enc, x["sep"]]
        preferred = old if old[1] == x["sep"] and "verified" in mem else merged
        plan = {
            "reuse": [old, merged],
            "change": [current, merged],
            "merge": [preferred, merged],
            "full": [preferred, merged],
            "spec": [merged],
        }[s["policy"]]
        if s["policy"] == "full":
            plan = [p for p in plan if p not in mem.get(s["profile"], [])]
        if len(plan) == 2 and plan[0] == plan[1]:
            plan.pop()
        return dict(queue=plan)

    async def write(s):
        if not s["queue"]:
            return dict(
                reply="근거 부족 또는 후보 소진. 담당자 검토 필요", status="handoff"
            )
        enc, sep = s["queue"][0]
        x = s["system"]
        old = x["memory"].get("verified")
        delta = (
            "초기 설정"
            if not old
            else (
                "기존 값 유지"
                if old == [enc, sep]
                else "기존 값 " + repr(old) + " 갱신"
            )
        )
        prefix = STYLE_RULES[s["emotion"]]
        if s["emotion"] == "답답함":
            prefix += (
                f' 현재 환경의 실패 기록 {len(x["memory"].get(s["profile"],[]))}건.'
            )
        reply = f"{prefix}\n{delta} | {enc}, 구분자 {sep!r} → runtime/export.py"
        if os.getenv("GEMINI_API_KEY"):
            import httpx

            model = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
            prompt = f"다음 문서만 근거로 인코딩과 프로필 규칙을 한 문장으로 설명해. 실행 완료를 주장하지 마. {s['docs']} 프로필 {s['profile']}"
            async with httpx.AsyncClient(timeout=25) as client:
                r = await client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]},
                    json={"contents": [{"parts": [{"text": prompt}]}]},
                )
                r.raise_for_status()
                reply += (
                    "\nAI 설명(검토용) "
                    + r.json()["candidates"][0]["content"]["parts"][0]["text"]
                )
        return dict(reply=reply)

    def approve(s):
        decision = interrupt(
            {"draft": s["reply"], "docs": s["docs"], "system": s["system"]}
        )
        return dict(status="approved" if decision == "approve" else "rejected")

    async def check(s):
        enc, sep = s["queue"][0]
        result = await call("verify_patch", profile=s["profile"], enc=enc, sep=sep)
        return dict(
            attempts=s["attempts"] + [result],
            queue=s["queue"][1:],
            status="verified" if result["ok"] else "retry",
        )

    b = StateGraph(State)
    for fn in [analyze, document, system, research, write, approve, check]:
        b.add_node(fn.__name__, fn)
    b.add_edge(START, "analyze")
    b.add_conditional_edges(
        "analyze", lambda s: "system" if s["emotion"] == "답답함" else "document"
    )
    b.add_conditional_edges(
        "system", lambda s: "research" if s.get("docs") is not None else "document"
    )
    b.add_conditional_edges(
        "document", lambda s: "research" if s.get("system") else "system"
    )
    b.add_edge("research", "write")
    b.add_conditional_edges("write", lambda s: "approve" if s["queue"] else END)
    b.add_conditional_edges(
        "approve", lambda s: "check" if s["status"] == "approved" else END
    )
    b.add_conditional_edges(
        "check", lambda s: END if s["status"] == "verified" else "write"
    )
    return b.compile(checkpointer=InMemorySaver())


async def run(graph, q, profile, policy="full", decision=None):
    cfg = {"configurable": {"thread_id": str(uuid4())}}
    out = await graph.ainvoke(dict(message=q, profile=profile, policy=policy), cfg)
    while "__interrupt__" in out:
        a = out["__interrupt__"][0].value
        if decision is None:
            print("RAG", *a["docs"], sep="\n")
            print("MCP", profile, repr(a["system"]["sep"]), a["system"]["memory"])
            print(a["draft"])
        choice = decision or input("수정 및 검증 승인? [y/N] ")
        out = await graph.ainvoke(
            Command(resume="approve" if choice == "y" else "reject"), cfg
        )
    return out


async def main():
    p = argparse.ArgumentParser()
    p.add_argument("profile", choices=SEP)
    p.add_argument("question", nargs="?", default=CASES[0])
    p.add_argument(
        "--policy", choices=["reuse", "change", "merge", "full", "spec"], default="full"
    )
    a = p.parse_args()
    async with create_runtime() as call:
        r = await run(build_graph(call), a.question, a.profile, a.policy)
        print(r["status"], r["attempts"])


if __name__ == "__main__":
    asyncio.run(main())
