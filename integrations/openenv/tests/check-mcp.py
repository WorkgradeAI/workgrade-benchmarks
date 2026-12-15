"""Exercise both MCP protocol generations with the public Python SDK 2.3."""
from hashlib import sha256
import asyncio
import json
import sys
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen, Request
from urllib.error import HTTPError

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "https://openenv.workgrade.org"


def get(url):
    with urlopen(Request(url, headers={"User-Agent":"Workgrade-practice-check/1.0"}),timeout=30) as raw:
        return json.load(raw)


async def exercise(modern, orders, truth):
    async with streamable_http_client(base + "/mcp") as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=30) as client:
            if modern:
                version = (await client.discover()).supported_versions
            else:
                handshake = await client.initialize()
                assert handshake.server_info.name == "workgrade-benchmarks"
                version = handshake.protocol_version
            tools = (await client.list_tools()).tools
            assert {tool.name for tool in tools} == {"workgrade_grade","workgrade_prompt","workgrade_results"}

            async def call(name, expect_error=False, **params):
                data = await client.call_tool("workgrade_" + name, params)
                assert bool(data.is_error) == expect_error, data.content[0].text[:180]
                empty = json.loads(data.content[0].text)
                if not expect_error:
                    assert empty == data.structured_content
                return empty

            menu = await call("results")
            assert menu["release"] == truth["source"]
            assert {m["id"] for m in menu["models"]} == {r["model"] for r in truth["rows"]}
            for model, study in [("gpt-5.6-luna","records"),("gpt-5.6-luna","field"),("claude-fable-5-2","shift"),
                                 ("qwen3.8-flash-next-ud-q4-k-xl","core")]:
                data = await call("results",model=model,study=study)
                expected = [r for r in truth["rows"] if r["model"]==model and r["study"]==study]
                assert expected and len(expected)==data["count"]
                for score, raw in zip(data["rows"], expected, strict=True):
                    for k in ("study","condition","effort","points","unit","total","passed","at",
                              "suites","firstAttempts","thinking"):
                        assert score.get(k) == raw.get(k)
                    if study == "records":
                        labels = {"history":"A", "repeat2":"B", "repeat3":"C"}
                        if raw["condition"] in labels:
                            assert score["label"] == "Full history " + labels[raw["condition"]]
                        url = urlsplit(score["example"])
                        assert (url.scheme,url.netloc,url.path,url.fragment) == (
                            "https","workgrade.org","/research/","order")
                        query = parse_qs(url.query)
                        assert query["slot"] == [raw["condition"]] and query["model"] == [model]
                    else:
                        assert "example" not in score
                    if study == "field":
                        assert score["label"] == raw["label"]
                        assert (score["customerNote"] == "withheld") == (raw["condition"] in {"tools", "baseline"})
                        guest = urlsplit(score["guestExample"])
                        assert (guest.netloc, guest.path, guest.fragment) == ("workgrade.org", "/benchmarks/", "trial")
                        params = parse_qs(guest.query)
                        assert params["a"] == [model + "," + raw["condition"]]
                        if raw["condition"] == "requested":
                            assert params["b"] == [model + ",lookup-ofone_provider_pair"]
                        assert params["task"] == ["hos04"] and params["metric"] == ["recall"]
                    else:
                        assert "guestExample" not in score and "customerNote" not in score
            short = await call("results",model="Qwen3.8 27B",study="records")
            assert short["id"]=="qwen3.8:27b-mlx"
            assert short["recordCoverage"]["scored"]==2 and len(short["recordCoverage"]["missing"])==5
            assert all(row["reply"]=="unreadable" and "misses" not in row for row in short["rows"])
            assert "error" in await call("results",expect_error=True,model="qwen3.8-27b",study="records")
            packet = await call("results",model="Grok 4.5",study="records")
            assert packet["packetScoringNote"].endswith("/studies/record-changes/packet.md")
            row = next(row for row in packet["rows"] if row["condition"]=="update")
            assert row["points"]==14 and len(row["misses"])==1
            url=urlsplit(row["misses"][0]["evidence"])
            assert url.hostname=="workgrade.org" and url.fragment=="order"
            assert parse_qs(url.query)["industry"]==["legal_compliance"]
            assert parse_qs(url.query)["slot"]==["update"]
            assert "error" in await call("results",expect_error=True,model="unreleased-id-check")
            scores=[]
            for row in orders:
                exercise = await call("prompt",condition=row["condition"])
                assert set(exercise)=={"condition","prompt_sha256","label","prompt"}
                assert exercise["prompt"]==row["prompt"]
                assert sha256(exercise["prompt"].encode()).hexdigest()==row["prompt_sha256"]
                ref = {k:exercise[k] for k in ("condition","prompt_sha256")}
                result = await call("grade",answer=row["sample"],**ref)
                assert result["correct"]==sum(result["grades"].values())
                assert len(result["missed"])==15-result["correct"]
                scores.append(result["correct"])
            assert scores == [14,14,15,15,15]
            assert (await call("grade",answer="{}",**ref))["correct"]==0
            assert "error" in await call("grade",expect_error=True,answer="{}",
                condition="single",prompt_sha256=ref["prompt_sha256"])
            print("Protocol", version, "tools",len(tools),"models",len(menu["models"]),"replay",scores)


async def main():
    truth = get("https://workgrade.org/results/scores.json")
    orders = get(base+"/orders")["versions"]
    for mode in (False,True):
        await exercise(mode, orders, truth)
    try:
        urlopen(Request(base+"/mcp",data=b"{}",headers={
            "Content-Type":"application/json","Origin":"https://unrelated.invalid"}),timeout=15)
    except HTTPError as error:
        assert error.code==403
    else:
        raise AssertionError("Unexpected browser origin accepted")
    print("Confirmed independent read-only tools and browser origin handling.")


if __name__=="__main__":
    asyncio.run(main())
