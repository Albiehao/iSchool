from __future__ import annotations

import io
import json
import sys
import unittest

import ischool_cli


class CliTests(unittest.TestCase):
    def test_parser_supports_course_task_and_json_anywhere(self):
        parser = ischool_cli.build_parser()
        args = parser.parse_args([
            "task", "create", "--date", "2026-07-23", "--content", "高数",
            "--type", "video_task", "--course-id", "course-1", "--minutes", "45",
        ])
        self.assertEqual(args.course_id, "course-1")
        self.assertEqual(args.minutes, 45)

    def test_mcp_initialize_and_tool_catalog(self):
        input_stream = io.StringIO(
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
            + "\n"
            + json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            + "\n"
        )
        output_stream = io.StringIO()
        old_stdin, old_stdout = sys.stdin, sys.stdout
        try:
            sys.stdin, sys.stdout = input_stream, output_stream
            ischool_cli.run_mcp()
        finally:
            sys.stdin, sys.stdout = old_stdin, old_stdout

        responses = [json.loads(line) for line in output_stream.getvalue().splitlines()]
        self.assertEqual(responses[0]["result"]["serverInfo"]["version"], "2.0.0")
        tool_names = {tool["name"] for tool in responses[1]["result"]["tools"]}
        self.assertIn("ischool_create_task", tool_names)
        self.assertIn("ischool_learning_analytics", tool_names)
        self.assertIn("ischool_delete_task", tool_names)

    def test_public_openapi_contains_agent_routes(self):
        from app.api.v1.tasks_public import get_openapi_spec

        spec = get_openapi_spec()
        self.assertIn("/tasks", spec["paths"])
        self.assertIn("/tasks/{task_id}", spec["paths"])
        self.assertIn("/analytics", spec["paths"])
        self.assertNotIn("/openapi.json", spec["paths"])


if __name__ == "__main__":
    unittest.main()
