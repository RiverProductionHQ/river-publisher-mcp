import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import publisher as rp
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class Planner(unittest.TestCase):
    def test_calendar(self):
        slots = rp.river_local_calendar("2030-04-04T20:45", "Asia/Yekaterinburg", 3)
        self.assertEqual(slots[2]["utc"], "2030-04-06T15:45:00Z")

    def test_dst(self):
        self.assertEqual(
            [
                x["utc"][11:16]
                for x in rp.river_local_calendar("2025-03-29T12:00", "Europe/Berlin", 2)
            ],
            ["11:00", "10:00"],
        )
        for start in ["2025-10-26T02:11", "2025-03-30T02:11"]:
            with self.assertRaises(ValueError):
                rp.river_local_calendar(start, "Europe/Berlin")

    def test_link(self):
        with patch("socket.create_connection", side_effect=AssertionError):
            url = rp.river_local_campaign_link(
                "https://example.org/a?k=&utm_source=old#b",
                "video",
                "social",
                "launch 1",
            )
        self.assertEqual(
            url,
            "https://example.org/a?k=&utm_source=video&utm_medium=social&utm_campaign=launch+1#b",
        )
        with self.assertRaises(ValueError):
            rp.river_local_campaign_link("file:///data", "a", "b", "c")

    def test_caption(self):
        check = rp.river_local_caption("Привет #река #Река", 10)
        self.assertFalse(check["fits"])
        self.assertEqual(check["repeated_tags"], ["река"])
        with self.assertRaises(ValueError):
            rp.river_local_caption("   ")

    def test_preview(self):
        args = ("demo", "First 🌊", "2030-02-20T14:00:00+05:00", "sample-1")
        result = rp.river_local_draft_preview(*args)
        self.assertEqual(result, rp.river_local_draft_preview(*args))
        self.assertEqual(result["arguments"]["date"], "2030-02-20T09:00:00Z")
        self.assertFalse(result["saved"])
        with self.assertRaises(ValueError):
            rp.river_local_draft_preview("demo", "Hi", "2030-01-01", "1")


class Wire(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        params = StdioServerParameters(
            command=sys.executable,
            args=[str(Path(__file__).with_name("publisher.py").resolve())],
        )
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            samples = {
                "river_local_calendar": {"start": "2028-08-03T19:00", "zone": "UTC"},
                "river_local_draft_preview": {
                    "channel_id": "demo",
                    "content": "Hi",
                    "reference": "one",
                    "date": "2028-08-03T19:00Z",
                },
                "river_local_caption": {"content": "Hello"},
                "river_local_campaign_link": {
                    "url": "https://example.org",
                    "source": "video",
                    "medium": "organic",
                    "campaign": "summer",
                },
            }
            self.assertEqual({tool.name for tool in tools}, set(samples))
            for tool in tools:
                self.assertTrue(tool.annotations.readOnlyHint)
                response = await client.call_tool(tool.name, samples[tool.name])
                self.assertFalse(response.isError, response.content)
            bad = await client.call_tool(
                "river_local_calendar", dict(samples["river_local_calendar"], count=99)
            )
            self.assertTrue(bad.isError)


if __name__ == "__main__":
    unittest.main()
