from __future__ import annotations

import json
import logging
import re
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse

from app.config import ADMIN_PASSWORD
from app.knowledge_base import knowledge_base
from app.services.pdf_importer import import_one_pdf

logger = logging.getLogger(__name__)
router = APIRouter()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
RAW_DIR = PROJECT_ROOT / "data" / "raw"
KNOWLEDGE_DIR = PROJECT_ROOT / "data" / "knowledge"
OFFICIAL_DIR = PROJECT_ROOT / "data" / "official"
MANIFEST_PATH = OFFICIAL_DIR / "knowledge_manifest.json"
MAX_UPLOAD_BYTES = 30 * 1024 * 1024

CATEGORY_LABELS = {
    "freshman_handbook": "新生手册",
    "onboarding_process": "报到流程",
    "registration_materials": "材料清单",
    "campus_life": "校园生活",
    "parent_guide": "家长指南",
    "academic_calendar": "校历文字版",
    "other": "其他资料",
}


def require_admin(x_admin_password: str | None = Header(default=None)) -> None:
    if not ADMIN_PASSWORD:
        raise HTTPException(status_code=503, detail="管理员后台未配置")

    if x_admin_password != ADMIN_PASSWORD:
        raise HTTPException(status_code=401, detail="管理密码不正确")


def now_iso() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat()


def safe_slug(value: str, fallback: str = "knowledge") -> str:
    slug = re.sub(r"[^a-zA-Z0-9_\-]+", "_", value.strip()).strip("_").lower()
    return slug[:80] or fallback


def load_manifest() -> list[dict]:
    try:
        if not MANIFEST_PATH.exists():
            return []
        data = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            return data["items"]
    except Exception:
        logger.exception("知识库 manifest 读取失败，已按空列表处理")
    return []


def save_manifest(items: list[dict]) -> None:
    OFFICIAL_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(
        json.dumps({"items": items}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def public_item(item: dict) -> dict:
    return {
        "id": item.get("id"),
        "title": item.get("title"),
        "category": item.get("category"),
        "category_label": CATEGORY_LABELS.get(item.get("category"), "其他资料"),
        "year": item.get("year"),
        "raw_file": item.get("raw_file"),
        "knowledge_file": item.get("knowledge_file"),
        "updated_at": item.get("updated_at"),
    }


def resolve_project_file(path_value: str | None) -> Path | None:
    if not path_value:
        return None

    path = (PROJECT_ROOT / path_value).resolve()
    if path == PROJECT_ROOT or PROJECT_ROOT not in path.parents:
        return None
    return path


@router.get("/admin")
def admin_page():
    return FileResponse(FRONTEND_DIR / "admin.html")


@router.get("/api/admin/knowledge")
def list_knowledge(x_admin_password: str | None = Header(default=None)):
    require_admin(x_admin_password)
    return {"items": [public_item(item) for item in load_manifest()]}


@router.get("/api/admin/knowledge/export")
def export_knowledge(x_admin_password: str | None = Header(default=None)):
    require_admin(x_admin_password)
    items = load_manifest()

    temp_file = tempfile.SpooledTemporaryFile(max_size=20 * 1024 * 1024)
    with zipfile.ZipFile(temp_file, mode="w", compression=zipfile.ZIP_DEFLATED) as archive:
        if MANIFEST_PATH.exists():
            archive.write(MANIFEST_PATH, "data/official/knowledge_manifest.json")
        else:
            archive.writestr(
                "data/official/knowledge_manifest.json",
                json.dumps({"items": items}, ensure_ascii=False, indent=2),
            )

        for item in items:
            for key in ("raw_file", "knowledge_file"):
                path = resolve_project_file(item.get(key))
                if path and path.exists() and path.is_file():
                    archive.write(path, path.relative_to(PROJECT_ROOT).as_posix())

        archive.writestr(
            "README_导入说明.txt",
            "将压缩包内的 data/raw、data/knowledge、data/official 文件合并回项目根目录，"
            "然后提交 Git 或重新部署服务即可保留老师上传的资料。\n",
        )

    temp_file.seek(0)
    filename = f"knowledge_export_{datetime.now(UTC).strftime('%Y%m%d%H%M%S')}.zip"
    return StreamingResponse(
        temp_file,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/api/admin/knowledge/upload")
async def upload_knowledge(
    title: str = Form(...),
    category: str = Form("other"),
    year: str = Form(""),
    overwrite: bool = Form(False),
    file: UploadFile = File(...),
    x_admin_password: str | None = Header(default=None),
):
    require_admin(x_admin_password)

    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="只支持上传 PDF 文件")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="PDF 文件为空")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="PDF 文件不能超过 30MB")
    if not content.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="文件内容不像有效 PDF")

    category = category if category in CATEGORY_LABELS else "other"
    title = title.strip() or Path(file.filename).stem
    year_part = safe_slug(year, "undated")
    category_part = safe_slug(category)
    time_part = datetime.now(UTC).strftime("%Y%m%d%H%M%S")
    item_id = safe_slug(f"{category_part}_{year_part}_{time_part}")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    KNOWLEDGE_DIR.mkdir(parents=True, exist_ok=True)
    raw_path = RAW_DIR / f"{item_id}.pdf"
    knowledge_path = KNOWLEDGE_DIR / f"{item_id}.md"

    if raw_path.exists() and not overwrite:
        raise HTTPException(status_code=409, detail="同名资料已存在")

    raw_path.write_bytes(content)

    try:
        import_one_pdf(
            pdf_path=raw_path,
            output_path=knowledge_path,
            title=title,
            chunk_pages=3,
            min_chars=80,
            overwrite=True,
        )
    except (FileExistsError, ValueError) as exc:
        raw_path.unlink(missing_ok=True)
        knowledge_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("PDF 转 Markdown 失败")
        raw_path.unlink(missing_ok=True)
        knowledge_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="PDF 转换失败，请确认文件不是纯扫描件") from exc

    item = {
        "id": item_id,
        "title": title,
        "category": category,
        "year": year.strip(),
        "original_filename": file.filename,
        "raw_file": str(raw_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "knowledge_file": str(knowledge_path.relative_to(PROJECT_ROOT)).replace("\\", "/"),
        "updated_at": now_iso(),
    }

    items = [entry for entry in load_manifest() if entry.get("id") != item_id]
    items.insert(0, item)
    save_manifest(items)
    knowledge_base.reload()

    return {"ok": True, "item": public_item(item)}


@router.delete("/api/admin/knowledge/{item_id}")
def delete_knowledge(item_id: str, x_admin_password: str | None = Header(default=None)):
    require_admin(x_admin_password)
    item_id = safe_slug(item_id)
    items = load_manifest()
    target = next((item for item in items if item.get("id") == item_id), None)
    if not target:
        raise HTTPException(status_code=404, detail="资料不存在")

    for key in ("raw_file", "knowledge_file"):
        path_value = target.get(key)
        path = resolve_project_file(path_value)
        if path and path.exists():
            path.unlink()

    save_manifest([item for item in items if item.get("id") != item_id])
    knowledge_base.reload()
    return {"ok": True}
