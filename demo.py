"""데모용 임시 폴더. y/n은 재현용 자동 입력."""

import tempfile
from project import *


async def demo():
    os.environ.pop("GEMINI_API_KEY", None)
    with tempfile.TemporaryDirectory() as d:
        os.environ["RECALL_DIR"] = d
        async with create_runtime() as call:
            g = build_graph(call)
            for profile, q, choice in [
                ("excel", CASES[0], "y"),
                ("erp", CASES[0], "n"),
                ("erp", CASES[1], "y"),
            ]:
                r = await run(g, q, profile, decision=choice)
                x = r["system"]
                print(
                    json.dumps(
                        dict(
                            q=q,
                            profile=profile,
                            sep=repr(x["sep"]),
                            memory=x["memory"],
                            docs=r["docs"],
                            reply=r["reply"],
                            choice=choice,
                            status=r["status"],
                            tests=r["attempts"],
                            after=await call("inspect_project", profile=profile),
                        ),
                        ensure_ascii=False,
                    )
                )


if __name__ == "__main__":
    asyncio.run(demo())
