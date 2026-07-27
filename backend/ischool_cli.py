#!/usr/bin/env python3
"""iSchool command line and MCP stdio client for third-party agents."""
from __future__ import annotations

import argparse
import json
import os
import sys
from configparser import ConfigParser
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


CONFIG_DIR = Path.home() / ".ischool"
CONFIG_FILE = CONFIG_DIR / "config.ini"
DEFAULT_BASE_URL = "http://localhost:8000/api/v1/public"


class ApiError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _load_config() -> ConfigParser:
    config = ConfigParser()
    if CONFIG_FILE.exists():
        config.read(CONFIG_FILE, encoding="utf-8")
    if "default" not in config:
        config["default"] = {}
    return config


def _save_config(config: ConfigParser) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with CONFIG_FILE.open("w", encoding="utf-8") as handle:
        config.write(handle)
    try:
        CONFIG_FILE.chmod(0o600)
    except OSError:
        pass


def _api_key() -> str:
    config = _load_config()
    key = os.environ.get("ISCHOOL_API_KEY") or config["default"].get("api_key")
    if not key:
        raise ApiError("未配置 API Key，请运行 config set --key <api_key>")
    return key


def _base_url() -> str:
    config = _load_config()
    value = os.environ.get("ISCHOOL_BASE_URL") or config["default"].get("base_url") or DEFAULT_BASE_URL
    value = value.rstrip("/")
    if not value.endswith("/api/v1/public"):
        value += "/api/v1/public"
    return value


def _request(method: str, path: str, data: dict | None = None, params: dict | None = None) -> dict:
    query = {key: value for key, value in (params or {}).items() if value is not None}
    url = f"{_base_url()}{path}"
    if query:
        url += "?" + urlencode(query)
    body = json.dumps(data, ensure_ascii=False).encode("utf-8") if data is not None else None
    request = Request(
        url,
        data=body,
        method=method,
        headers={"X-API-Key": _api_key(), "Content-Type": "application/json", "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        try:
            payload = json.loads(exc.read().decode("utf-8"))
            detail = payload.get("detail") or payload.get("message") or str(exc)
        except (ValueError, UnicodeDecodeError):
            detail = str(exc)
        if isinstance(detail, dict):
            detail = detail.get("message") or json.dumps(detail, ensure_ascii=False)
        raise ApiError(str(detail), exc.code) from exc
    except URLError as exc:
        raise ApiError(f"无法连接 iSchool：{exc.reason}") from exc


def _payload(result: dict) -> Any:
    return result.get("data", result)


def _print(value: Any, json_output: bool) -> None:
    if json_output:
        print(json.dumps(value, ensure_ascii=False, indent=2))
        return
    if isinstance(value, list):
        for item in value:
            print(f"- {item.get('content') or item.get('name') or item.get('subject_name') or item}")
            if isinstance(item, dict) and item.get("id"):
                print(f"  id: {item['id']}")
        return
    print(json.dumps(value, ensure_ascii=False, indent=2))


def dispatch(action: str, params: dict[str, Any] | None = None) -> dict:
    values = dict(params or {})
    if action in {"list_tasks", "ischool_list_tasks"}:
        return _request("GET", "/tasks", params=values)
    if action in {"get_task", "ischool_get_task"}:
        task_id = values.pop("task_id", None)
        if not task_id:
            raise ApiError("缺少 task_id")
        return _request("GET", f"/tasks/{task_id}")
    if action in {"create_task", "ischool_create_task"}:
        return _request("POST", "/tasks", values)
    if action in {"update_task", "ischool_update_task"}:
        task_id = values.pop("task_id", None)
        if not task_id:
            raise ApiError("缺少 task_id")
        return _request("PATCH", f"/tasks/{task_id}", values)
    if action in {"start_task", "ischool_start_task"}:
        task_id = values.pop("task_id", None)
        if not task_id:
            raise ApiError("缺少 task_id")
        return _request("PATCH", f"/tasks/{task_id}", {"status": "进行中"})
    if action in {"complete_task", "ischool_complete_task"}:
        task_id = values.pop("task_id", None)
        if not task_id:
            raise ApiError("缺少 task_id")
        return _request("PATCH", f"/tasks/{task_id}/complete", values)
    if action in {"delete_task", "ischool_delete_task"}:
        task_id = values.pop("task_id", None)
        if not task_id:
            raise ApiError("缺少 task_id")
        return _request("DELETE", f"/tasks/{task_id}")
    if action in {"learning_analytics", "ischool_learning_analytics"}:
        return _request("GET", "/analytics", params=values)
    if action in {"list_subjects", "ischool_list_subjects"}:
        return _request("GET", "/subjects")
    if action in {"list_courses", "ischool_list_courses"}:
        return _request("GET", "/courses", params=values)
    if action in {"list_chapters", "ischool_list_chapters"}:
        if not values.get("course_id"):
            raise ApiError("缺少 course_id")
        return _request("GET", "/chapters", params=values)
    if action in {"list_textbooks", "ischool_list_textbooks"}:
        return _request("GET", "/textbooks", params=values)
    raise ApiError(f"未知 action: {action}")


TOOLS = [
    {"name": "ischool_list_tasks", "description": "按日期或范围查询学习任务", "inputSchema": {"type": "object", "properties": {"date": {"type": "string"}, "from": {"type": "string"}, "to": {"type": "string"}, "status": {"type": "string"}}}},
    {"name": "ischool_get_task", "description": "按 ID 获取任务详情", "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}}, "required": ["task_id"]}},
    {"name": "ischool_create_task", "description": "创建普通任务或绑定课程/视频的课程任务", "inputSchema": {"type": "object", "properties": {"date": {"type": "string", "description": "YYYY-MM-DD"}, "content": {"type": "string"}, "task_type": {"type": "string", "enum": ["video_task", "generic"]}, "priority": {"type": "string", "enum": ["高", "中", "低"]}, "subject_id": {"type": "string"}, "course_id": {"type": "string"}, "chapter_id": {"type": "string"}, "estimated_minutes": {"type": "integer"}, "planned_start_at": {"type": "string"}, "planned_end_at": {"type": "string"}}, "required": ["date", "content"]}},
    {"name": "ischool_update_task", "description": "更新任务内容、绑定、预计时间或状态", "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}, "content": {"type": "string"}, "course_id": {"type": ["string", "null"]}, "chapter_id": {"type": ["string", "null"]}, "estimated_minutes": {"type": "integer"}, "planned_start_at": {"type": ["string", "null"]}, "planned_end_at": {"type": ["string", "null"]}, "status": {"type": "string", "enum": ["未开始", "进行中", "已完成"]}}, "required": ["task_id"]}},
    {"name": "ischool_start_task", "description": "开始任务并记录实际开始时间", "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}}, "required": ["task_id"]}},
    {"name": "ischool_complete_task", "description": "完成任务并记录质量与实际用时", "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}, "completion_quality": {"type": "string", "enum": ["仓促", "正好", "轻松"]}, "actual_minutes": {"type": "integer"}}, "required": ["task_id"]}},
    {"name": "ischool_delete_task", "description": "删除任务", "inputSchema": {"type": "object", "properties": {"task_id": {"type": "string"}}, "required": ["task_id"]}},
    {"name": "ischool_learning_analytics", "description": "查询学习时长、任务完成率、按时率与学科分布", "inputSchema": {"type": "object", "properties": {"from": {"type": "string"}, "to": {"type": "string"}}}},
    {"name": "ischool_list_subjects", "description": "查询学科", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "ischool_list_courses", "description": "查询已选课程", "inputSchema": {"type": "object", "properties": {}}},
    {"name": "ischool_list_chapters", "description": "查询课程视频及学习进度", "inputSchema": {"type": "object", "properties": {"course_id": {"type": "string"}, "unfinished_first": {"type": "boolean"}}, "required": ["course_id"]}},
    {"name": "ischool_list_textbooks", "description": "查询教材", "inputSchema": {"type": "object", "properties": {"subject_id": {"type": "string"}}}},
]


def _mcp_response(request_id: Any, result: Any = None, error: dict | None = None) -> dict:
    response = {"jsonrpc": "2.0", "id": request_id}
    if error is not None:
        response["error"] = error
    else:
        response["result"] = result
    return response


def run_mcp() -> None:
    for raw_line in sys.stdin:
        if not raw_line.strip():
            continue
        message: dict[str, Any] = {}
        try:
            message = json.loads(raw_line)
            method = message.get("method")
            request_id = message.get("id")
            if method == "initialize":
                result = {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "ischool", "version": "2.0.0"}}
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                params = message.get("params") or {}
                payload = dispatch(params.get("name", ""), params.get("arguments") or {})
                text = json.dumps(payload, ensure_ascii=False)
                result = {"content": [{"type": "text", "text": text}], "structuredContent": payload}
            elif method == "ping":
                result = {}
            elif method and method.startswith("notifications/"):
                continue
            else:
                print(json.dumps(_mcp_response(request_id, error={"code": -32601, "message": "Method not found"})), flush=True)
                continue
            if request_id is not None:
                print(json.dumps(_mcp_response(request_id, result=result), ensure_ascii=False), flush=True)
        except ApiError as exc:
            print(json.dumps(_mcp_response(message.get("id"), error={"code": -32000, "message": str(exc)}), ensure_ascii=False), flush=True)
        except Exception as exc:
            print(json.dumps(_mcp_response(None, error={"code": -32603, "message": str(exc)}), ensure_ascii=False), flush=True)


def _task_payload(args: argparse.Namespace) -> dict:
    payload = {
        "date": args.date,
        "content": args.content,
        "task_type": args.task_type,
        "priority": args.priority,
        "estimated_minutes": args.minutes,
    }
    for name in ("subject_id", "course_id", "chapter_id"):
        value = getattr(args, name, None)
        if value:
            payload[name] = value
    if args.start:
        payload["planned_start_at"] = f"{args.date}T{args.start}:00"
    if args.end:
        payload["planned_end_at"] = f"{args.date}T{args.end}:00"
    return payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="iSchool task, analytics and Agent CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    config = sub.add_parser("config", help="管理本地配置")
    config_sub = config.add_subparsers(dest="config_action", required=True)
    config_set = config_sub.add_parser("set")
    config_set.add_argument("--key")
    config_set.add_argument("--url")
    config_sub.add_parser("show")

    task = sub.add_parser("task", help="任务管理")
    task_sub = task.add_subparsers(dest="task_action", required=True)
    task_list = task_sub.add_parser("list")
    task_list.add_argument("--date")
    task_list.add_argument("--from", dest="from_date")
    task_list.add_argument("--to", dest="to_date")
    task_list.add_argument("--status")
    task_get = task_sub.add_parser("get")
    task_get.add_argument("task_id")
    task_create = task_sub.add_parser("create")
    task_create.add_argument("--date", required=True)
    task_create.add_argument("--content", required=True)
    task_create.add_argument("--type", dest="task_type", choices=["video_task", "generic"], default="generic")
    task_create.add_argument("--priority", choices=["高", "中", "低"], default="中")
    task_create.add_argument("--subject-id")
    task_create.add_argument("--course-id")
    task_create.add_argument("--chapter-id")
    task_create.add_argument("--minutes", type=int, default=0)
    task_create.add_argument("--start", help="HH:MM")
    task_create.add_argument("--end", help="HH:MM")
    for action in ("start", "delete"):
        action_parser = task_sub.add_parser(action)
        action_parser.add_argument("task_id")
    task_complete = task_sub.add_parser("complete")
    task_complete.add_argument("task_id")
    task_complete.add_argument("--quality", choices=["仓促", "正好", "轻松"])
    task_complete.add_argument("--minutes", type=int)

    analytics = sub.add_parser("analytics", help="学习数据")
    analytics.add_argument("--from", dest="from_date")
    analytics.add_argument("--to", dest="to_date")
    sub.add_parser("subjects")
    sub.add_parser("courses")
    chapters = sub.add_parser("chapters")
    chapters.add_argument("--course-id", required=True)
    chapters.add_argument("--unfinished-first", action="store_true")
    textbooks = sub.add_parser("textbooks")
    textbooks.add_argument("--subject-id")
    sub.add_parser("agent", help="从 stdin 读取单个 JSON action")
    sub.add_parser("mcp", help="启动 MCP JSON-RPC stdio server")
    return parser


def main() -> None:
    json_output = "--json" in sys.argv
    argv = [value for value in sys.argv[1:] if value != "--json"]
    args = build_parser().parse_args(argv)
    if args.command == "mcp":
        run_mcp()
        return
    if args.command == "config":
        config = _load_config()
        if args.config_action == "set":
            if args.key:
                config["default"]["api_key"] = args.key
            if args.url:
                config["default"]["base_url"] = args.url
            _save_config(config)
            print("配置已保存")
        else:
            key = config["default"].get("api_key", "")
            print(json.dumps({"api_key": key[:12] + "****" if key else None, "base_url": config["default"].get("base_url", DEFAULT_BASE_URL)}, ensure_ascii=False, indent=2))
        return
    if args.command == "agent":
        request = json.loads(sys.stdin.read())
        result = dispatch(request.get("action", "list_tasks"), request.get("params") or {})
    elif args.command == "task":
        if args.task_action == "list":
            result = dispatch("list_tasks", {"date": args.date, "from": args.from_date, "to": args.to_date, "status": args.status})
        elif args.task_action == "get":
            result = dispatch("get_task", {"task_id": args.task_id})
        elif args.task_action == "create":
            result = dispatch("create_task", _task_payload(args))
        elif args.task_action == "start":
            result = dispatch("start_task", {"task_id": args.task_id})
        elif args.task_action == "complete":
            result = dispatch("complete_task", {"task_id": args.task_id, "completion_quality": args.quality, "actual_minutes": args.minutes})
        else:
            result = dispatch("delete_task", {"task_id": args.task_id})
    elif args.command == "analytics":
        result = dispatch("learning_analytics", {"from": args.from_date, "to": args.to_date})
    elif args.command == "subjects":
        result = dispatch("list_subjects")
    elif args.command == "courses":
        result = dispatch("list_courses")
    elif args.command == "chapters":
        result = dispatch("list_chapters", {"course_id": args.course_id, "unfinished_first": args.unfinished_first})
    else:
        result = dispatch("list_textbooks", {"subject_id": args.subject_id})
    _print(_payload(result), json_output)


if __name__ == "__main__":
    try:
        main()
    except ApiError as error:
        print(json.dumps({"error": str(error), "status": error.status}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
