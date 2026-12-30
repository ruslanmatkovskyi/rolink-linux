"""Interactive diagnostic MCP client. Commands use the official stdio transport."""
import asyncio
import json
import sys
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).with_name("server.py"))])
    async with stdio_client(params) as streams, ClientSession(*streams) as client:
        await client.initialize()
        print([t.name for t in (await client.list_tools()).tools])
        sid = plan = pos = None
        while True:
            line = (await asyncio.to_thread(input, "RoLink> ")).strip().split()
            if not line or line[0] == "quit":
                return
            op = line[0]
            if len(line)>1 and op == "inspect_place":
                sid, plan, pos = line[1], None, None
            args = {"session":sid}
            if op == "projects":
                args = {}
            elif op == "verify_red":
                args["position"] = pos
            elif op == "apply_red":
                args = {"plan":plan, "confirmed":line[1:] == ["YES"]}
            result = await client.call_tool(op, args)
            data = result.structuredContent or (result.content if result.isError else json.loads(result.content[0].text))
            print(data)
            if op == "preview_red" and not result.isError:
                plan, pos = (data[k] for k in ("plan","position"))


if __name__ == "__main__":
    asyncio.run(main())
