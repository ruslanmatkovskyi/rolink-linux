<div align="center">

# RoLink

**Connect AI coding assistants to Roblox Studio on Linux.**

![Platform](https://img.shields.io/badge/Linux-18181B?style=flat-square&logo=linux&logoColor=white)
![Studio launcher](https://img.shields.io/badge/Studio-Vinegar-2563EB?style=flat-square)
![Protocol](https://img.shields.io/badge/Protocol-MCP-0F766E?style=flat-square)
[![License](https://img.shields.io/badge/License-GPLv3-52525B?style=flat-square)](https://github.com/ruslanmatkovskyi/rolink-linux/blob/main/LICENSE)

[Official repository](https://github.com/ruslanmatkovskyi/rolink-linux) · [Releases](https://github.com/ruslanmatkovskyi/rolink-linux/releases) · [Report an issue](https://github.com/ruslanmatkovskyi/rolink-linux/issues/new)

</div>

An assistant reading your Luau files can see a reference to `Workspace.Tram`. Can it tell you whether that model exists in the place you have open, which parts are anchored, or what changed after your last edit?

**RoLink** is a Model Context Protocol (MCP) bridge designed to give coding assistants such as Codex that missing context. It targets Roblox Studio running on Linux through Vinegar.

> [!NOTE]
> RoLink is in early development. The walkthrough below illustrates the intended workflow. Check the [release notes](https://github.com/ruslanmatkovskyi/rolink-linux/releases) for available builds, setup instructions, and supported tools.

## A first session

Suppose you're building a tram line and the doors won't move. Start with a question that leaves the scene untouched.

> Find `Workspace.Tram` in the open place. List the door parts, their paths, and any constraints connecting them to the body. Flag anything that could prevent movement. Don't change the scene.

Once you've checked the findings, narrow the edit to a single door.

> Show me the smallest change that would let the front door slide. Wait for approval, then apply it to the front door only. Read back the affected properties and tell me how to test it in Studio.

The useful part is the last step. You can compare the assistant's report with Explorer and test the result in Studio before applying the same fix to the rest of the tram.

## How the connection works

```mermaid
flowchart LR
    A["Codex or another MCP client"] <-->|MCP| B["RoLink server"]
    B <--> C["Luau plugin in Roblox Studio"]
```

**Vinegar** launches Studio on Linux. **RoLink** sits between the assistant and the Studio plugin. The server exposes tools over MCP, while the plugin handles requests inside the open place and returns results to the client.

## Preparing your setup

1. Launch Roblox Studio through Vinegar and confirm you can open a test place.
2. Choose an assistant that supports MCP, such as Codex.
3. Use the server, Studio plugin, and configuration instructions from the same [RoLink release](https://github.com/ruslanmatkovskyi/rolink-linux/releases). If no build is listed, setup instructions are still pending.
4. Start with a read-only check. Ask the assistant to identify the open place and list the top-level objects in `Workspace`. Compare the result with Explorer.

> [!TIP]
> Save a copy of your place before allowing edits. Review tool calls in your client, especially those that run Luau or modify multiple objects.

## Contributing

A useful Linux bug report tells us where the connection stopped. Did Studio launch? Did the MCP client discover the tools? Did a tool call reach the right place?

[Open an issue](https://github.com/ruslanmatkovskyi/rolink-linux/issues/new) with your distribution, Vinegar installation method, Studio version, MCP client, and RoLink revision. Include the smallest steps that reproduce the problem, the expected result, and the exact error. Remove tokens and private project data from logs.

For a larger change, please open an issue first so we can agree on the behavior and how to test it.

## Project and license

Created by [@ruslanmatkovskyi](https://github.com/ruslanmatkovskyi). The upstream project is **[ruslanmatkovskyi/rolink-linux](https://github.com/ruslanmatkovskyi/rolink-linux)**.

If you publish a fork, please label it clearly and link back to the upstream project so users know which build they're running and where to report issues.

RoLink is licensed under the [GNU General Public License v3.0](LICENSE). It is an independent community project unaffiliated with Roblox Corporation or the Vinegar project.
