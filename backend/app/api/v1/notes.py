"""笔记 API 路由"""
import os
import base64
import uuid
from urllib.parse import quote
from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, File, Form, UploadFile
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.auth import get_current_user
from app.models.user import User
from app.models.course import Course
from app.models.course_chapter import CourseChapter
from app.schemas.note import NoteCreate, NoteUpdate, NoteResponse
from app.services import note_service

router = APIRouter()


@router.get("/courses/{course_id}/notes", response_model=dict)
def get_notes(
    course_id: str,
    chapter_id: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """获取当前用户的课程笔记列表，可按章节过滤"""
    notes = note_service.get_notes(db, course_id, user_id=current_user.id, chapter_id=chapter_id)
    return {"code": 0, "message": "ok", "data": notes}


@router.post("/courses/{course_id}/notes", response_model=dict)
def create_note(
    course_id: str,
    data: NoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """创建笔记"""
    data.course_id = course_id
    note = note_service.create_note(db, data, user_id=current_user.id)
    return {"code": 0, "message": "ok", "data": note}


@router.put("/notes/{note_id}", response_model=dict)
def update_note(
    note_id: str,
    data: NoteUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """更新笔记"""
    note = note_service.update_note(db, note_id, data, user_id=current_user.id)
    return {"code": 0, "message": "ok", "data": note}


@router.delete("/notes/{note_id}")
def delete_note(
    note_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除笔记"""
    note_service.delete_note(db, note_id, user_id=current_user.id)
    return {"code": 0, "message": "ok"}


@router.post("/courses/{course_id}/screenshot", response_model=dict)
async def take_screenshot(
    course_id: str,
    file: UploadFile = File(None),
    timestamp: int = Form(...),
    chapter_id: str = Form(""),
    content: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """截取视频帧并创建截图笔记（优先用前端 canvas 上传的截图，速度快）"""
    if file:
        # 前端 canvas 直接截取上传，毫秒级
        image_bytes = await file.read()
        note = note_service.save_screenshot(
            db, course_id, timestamp, image_bytes,
            chapter_id=chapter_id or None, content=content or None,
            user_id=current_user.id
        )
    else:
        # 备选：后端 ffmpeg 截图（插件源等需要）
        note = note_service.take_screenshot(db, course_id, timestamp, content,
                                            chapter_id=chapter_id or None, user_id=current_user.id)
    return {"code": 0, "message": "ok", "data": note}


@router.get("/screenshots/{note_id}")
def get_screenshot(note_id: str):
    """获取截图文件"""
    file_path = note_service.get_screenshot_file(note_id)
    return FileResponse(file_path, media_type="image/jpeg")


@router.get("/courses/{course_id}/notes/export")
def export_notes_html(
    course_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """导出课程笔记为美观的自包含 HTML 文件"""
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="课程不存在")

    notes = note_service.get_notes(db, course_id, user_id=current_user.id)
    if not notes:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="暂无笔记可导出")

    # 章节名称映射
    chapters = db.query(CourseChapter).filter(
        CourseChapter.course_id == course_id
    ).all()
    chapter_map = {ch.id: ch.name for ch in chapters}

    html = _build_notes_html(course.name, notes, current_user.username, chapter_map)
    filename = f"{_sanitize_filename(course.name)}_笔记.html"
    encoded = quote(filename, safe='')
    return Response(
        content=html,
        media_type="text/html; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded}"},
    )


def _sanitize_filename(name: str) -> str:
    """移除文件名中不允许的字符"""
    for ch in r'\\/:*?"<>|':
        name = name.replace(ch, "_")
    return name.strip() or "笔记"


def _fmt_ts(seconds: float) -> str:
    """格式化时间戳为 MM:SS 或 HH:MM:SS"""
    s = int(seconds)
    h, m = divmod(s, 3600)
    m, s = divmod(m, 60)
    if h > 0:
        return f"{h:02d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def _simple_markdown(text: str) -> str:
    """简单的 markdown → HTML 渲染（处理笔记中常用的格式）"""
    import html as _html
    # 先转义 HTML
    text = _html.escape(text)
    # 代码块 (```...```)
    lines = text.split("\n")
    result = []
    in_code = False
    code_buffer = []
    for line in lines:
        if line.startswith("```"):
            if in_code:
                code_text = _html.escape("\n".join(code_buffer))
                result.append(f'<pre><code>{code_text}</code></pre>')
                code_buffer = []
                in_code = False
            else:
                in_code = True
        elif in_code:
            code_buffer.append(line)
        else:
            result.append(line)
    if in_code and code_buffer:
        code_text = _html.escape("\n".join(code_buffer))
        result.append(f'<pre><code>{code_text}</code></pre>')
    text = "\n".join(result)

    # 行内代码
    import re
    text = re.sub(r'`([^`]+)`', r'<code>\1</code>', text)
    # 加粗 **text**
    text = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', text)
    # 斜体 *text*
    text = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', text)
    # 链接 [text](url)
    text = re.sub(r'\[(.+?)\]\((.+?)\)', r'<a href="\2" target="_blank" rel="noopener">\1</a>', text)
    # 换行
    text = text.replace("\n", "<br>")
    return text


def _embed_screenshot(screenshot_path: str | None) -> str:
    """将截图文件嵌入为 base64 图片标签"""
    if not screenshot_path or not os.path.isfile(screenshot_path):
        return ""
    try:
        file_size = os.path.getsize(screenshot_path)
        if file_size > 2 * 1024 * 1024:  # > 2MB 跳过，太大了
            return '<p style="color:#999;font-style:italic">[截图文件过大，未嵌入]</p>'
        with open(screenshot_path, "rb") as f:
            data = base64.b64encode(f.read()).decode()
        ext = os.path.splitext(screenshot_path)[1].lower()
        mime = "image/png" if ext == ".png" else "image/jpeg"
        return f'<div class="note-img"><img src="data:{mime};base64,{data}" alt="截图" loading="lazy"></div>'
    except Exception:
        return ""


def _build_notes_html(
    course_name: str,
    notes: list,
    username: str,
    chapter_map: dict[str, str],
) -> str:
    """构建美观的笔记导出 HTML"""
    from datetime import datetime, timezone
    export_time = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    total = len(notes)

    # 按章节分组
    chapters_used: dict[str, list] = {}
    no_chapter: list = []
    for n in notes:
        ch_id = getattr(n, "chapter_id", None) or ""
        if ch_id:
            chapters_used.setdefault(ch_id, []).append(n)
        else:
            no_chapter.append(n)

    # 排序：有章节的先排，没章节的排最后
    sorted_chapters = sorted(chapters_used.items(), key=lambda x: chapter_map.get(x[0], x[0]))

    # 构建笔记条目 HTML
    def render_note(n) -> str:
        ts = _fmt_ts(n.timestamp)
        content = _simple_markdown(n.content)
        img_html = _embed_screenshot(n.screenshot_path) if n.note_type == "screenshot" else ""
        created = n.created_at.strftime("%Y-%m-%d %H:%M") if n.created_at else ""
        tag = '<span class="tag tag-screenshot">截图</span>' if n.note_type == "screenshot" else '<span class="tag tag-note">笔记</span>'
        return f"""
        <div class="note">
          <div class="note-head">
            <span class="note-time">{ts}</span>
            {tag}
          </div>
          {img_html}
          <div class="note-content">{content}</div>
          <div class="note-date">{created}</div>
        </div>"""

    notes_html_parts = []

    # 有章节的笔记
    for ch_id, ch_notes in sorted_chapters:
        ch_name = chapter_map.get(ch_id, "未命名章节")
        notes_html_parts.append(f'<h2 class="chapter-title">{_html_escape(ch_name)}</h2>')
        for n in ch_notes:
            notes_html_parts.append(render_note(n))

    # 无章节的笔记
    if no_chapter:
        notes_html_parts.append(f'<h2 class="chapter-title">其他笔记</h2>')
        for n in no_chapter:
            notes_html_parts.append(render_note(n))

    notes_html = "".join(notes_html_parts)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{_html_escape(course_name)} - 笔记导出</title>
<style>
  *, *::before, *::after {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", sans-serif;
    background: #fff;
    color: #1d1d1d;
    font-size: 14px;
    line-height: 1.7;
    -webkit-font-smoothing: antialiased;
    padding: 48px 24px;
  }}
  .container {{
    max-width: 800px;
    margin: 0 auto;
  }}
  .header {{
    margin-bottom: 40px;
    padding-bottom: 20px;
    border-bottom: 1px solid #e5e5e5;
  }}
  .header h1 {{
    font-size: 22px;
    font-weight: 600;
    color: #000;
    margin-bottom: 6px;
  }}
  .header .meta {{
    font-size: 13px;
    color: #999;
  }}
  .chapter-title {{
    font-size: 15px;
    font-weight: 600;
    color: #333;
    margin: 28px 0 12px;
  }}
  .note {{
    margin-bottom: 16px;
  }}
  .note-head {{
    display: flex;
    align-items: center;
    gap: 8px;
    margin-bottom: 2px;
  }}
  .note-time {{
    font-size: 12px;
    font-weight: 500;
    color: #c96442;
    font-family: ui-monospace, "SF Mono", "JetBrains Mono", Consolas, monospace;
  }}
  .tag {{
    font-size: 11px;
    color: #aaa;
  }}
  .tag-screenshot {{ color: #d97706; }}
  .note-content {{
    color: #333;
  }}
  .note-content code {{
    background: #f5f5f5;
    padding: 1px 5px;
    border-radius: 3px;
    font-size: 13px;
    font-family: ui-monospace, "SF Mono", "JetBrains Mono", Consolas, monospace;
    color: #c96442;
  }}
  .note-content pre {{
    background: #f8f8f8;
    border: 1px solid #eee;
    border-radius: 4px;
    padding: 12px 14px;
    margin: 8px 0;
    overflow-x: auto;
    font-size: 13px;
    font-family: ui-monospace, "SF Mono", "JetBrains Mono", Consolas, monospace;
    line-height: 1.5;
  }}
  .note-content pre code {{
    background: none;
    padding: 0;
    font-size: inherit;
    color: inherit;
  }}
  .note-content strong {{ font-weight: 600; color: #000; }}
  .note-content a {{ color: #c96442; text-decoration: none; }}
  .note-content a:hover {{ text-decoration: underline; }}
  .note-content em {{ font-style: italic; color: #666; }}
  .note-date {{
    margin-top: 2px;
    font-size: 12px;
    color: #ccc;
  }}
  .note-img {{ margin: 6px 0; }}
  .note-img img {{
    max-width: 100%;
    border-radius: 4px;
  }}
  .footer {{
    margin-top: 40px;
    padding-top: 16px;
    border-top: 1px solid #eee;
    font-size: 12px;
    color: #ccc;
    text-align: center;
  }}
  @media print {{
    body {{ padding: 0; }}
  }}
</style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>{_html_escape(course_name)}</h1>
    <div class="meta">{total} 条笔记 · 导出于 {export_time} · 用户 {_html_escape(username)}</div>
  </div>
  {notes_html}
  <div class="footer">由 iSchool 在线课堂生成</div>
</div>
</body>
</html>"""


def _html_escape(text: str) -> str:
    import html
    return html.escape(text)
