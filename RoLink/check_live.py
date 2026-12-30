"""Read-only integration probe. Never applies a plan."""
import asyncio
import json
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from setup_local import ROOT


async def main():
    params=StdioServerParameters(command=str(ROOT/"RoLink-x86_64.AppImage"),args=["--mcp"])
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        print([t.name for t in (await client.list_tools()).tools])
        async def call(name,**params):
            result=await client.call_tool(name, params)
            assert not result.isError, result.content
            return result.structuredContent or json.loads(result.content[0].text)
        for _ in range(20):
            ps=(await call("projects"))["result"]
            if ps:
                break
            await asyncio.sleep(1)
        print(ps)
        assert len(ps)==1 and ps[0]["title"] in {"RoLinkCheck.rbxlx","RoLinkTest.rbxlx"}
        sid=ps[0]["session"]
        if len(sys.argv)>1:
            assert sys.argv[1]!=sid
            assert (await client.call_tool("inspect_place",dict(session=sys.argv[1]))).isError
        data=await call("inspect_place",session=sid)
        print("spawn",data["spawn"],"count",data["count"])
        assert data["fixture"]
        for root in ("Workspace","Lighting","ServerScriptService"):
            tree=await call("browse",session=sid,root=root)
            print(root, tree["object"],tree["total"])
        for kind in ("house","road","rails","interior"):
            preview=await call("preview_build",session=sid,kind=kind,origin=[24,0,0],count=5)
            print(kind,len(preview["actions"]))
        print("errors read",len((await call("errors",session=sid))["messages"]))
        assert data["objects"]==(await call("inspect_place",session=sid))["objects"]
        print("Workspace unchanged")


if __name__=="__main__":
    asyncio.run(main())
