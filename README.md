# River Publisher MCP

[Русский](README.ru.md) · [Download ZIP](https://github.com/RiverProductionHQ/river-publisher-mcp/archive/refs/heads/main.zip)

[River Publisher](https://riverproduction.ru/produkty/river-publisher/en/) is River Production’s web app for video clipping and social media scheduling on VK, Telegram and MAX. This repository helps AI assistants plan posts.

For example, publishing three clips to two channels takes six placements. Use `river_local_calendar` to plan the slots and `river_local_campaign_link` to label links by channel. The four local tools work without a River account. Connecting to the hosted service and scheduling a real post require separate permissions.

## Connect a River Publisher account

Add `https://post.riverproduction.ru/mcp` to a client that supports Streamable HTTP and OAuth. See [remote.json](remote.json) for a sample client entry. Merge it with your existing configuration. Use the sign-in screen and select only the channels and permissions you need. Start with read access.

> Call river_get_guide for the start section, then river_list_channels. Show channel names and connection states. Do not change or publish anything.

With a write grant, check the channel, content and date before you authorize `river_create_draft`. Verify the response. Scheduling is a separate action. Available actions depend on your account. The hosted service is separate from the MIT release.

## Try the offline planner

Use Python 3.12. Run `python -m pip install -r requirements.txt` in a fresh virtual environment. For stdio clients replace both paths in this example. On Windows use forward slashes and the environment's Scripts/python.exe.

```json
{
  "mcpServers": {
    "river-planner": {
      "command": "/path/to/venv/bin/python",
      "args": ["/path/to/publisher.py"]
    }
  }
}
```

| Tool | Result |
|---|---|
| river_local_caption | Character budget, duplicate hashtags and link count |
| river_local_calendar | Up to 31 slots in a named time zone and UTC, with DST checks |
| river_local_campaign_link | A campaign link without visiting the destination |
| river_local_draft_preview | Draft arguments with a stable request ID. Use a unique reference for each new draft |

> Plan three daily posts at 18:30 starting 2030-01-02 in Asia/Yekaterinburg. Use the first UTC slot to preview a draft for channel demo with reference orbit-01 and caption “Look up!” Use local tools only.

The first UTC slot is 2030-01-02T13:30:00Z. A preview returns `saved: false`. The planner stores nothing and never calls the hosted service. Your AI client may have its own data policy. Use fictional examples in tests and issue reports.

Run `python -m unittest` to start a real stdio client and test all four tools locally.

[River Production](https://github.com/RiverProductionHQ) · [River Publisher](https://riverproduction.ru/produkty/river-publisher/) · [MIT](LICENSE)
