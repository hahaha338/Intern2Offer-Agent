from __future__ import annotations

from io import BytesIO
from pathlib import Path


TEXT_SUFFIXES = {".txt", ".md", ".markdown"}


def parse_resume_file(filename: str, data: bytes) -> str:
    suffix = Path(filename).suffix.lower()
    if not data:
        raise ValueError("上传文件为空。")
    if suffix in TEXT_SUFFIXES:
        return _decode_text(data)
    if suffix == ".pdf":
        return _parse_pdf(data)
    if suffix == ".docx":
        return _parse_docx(data)
    raise ValueError("暂不支持该文件类型，请上传 txt、md、pdf 或 docx。")


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return data.decode(encoding).strip()
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="ignore").strip()


def _parse_pdf(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise ValueError("当前环境未安装 pypdf，暂时无法解析 PDF。可以先上传 txt/md，或执行 pip install pypdf。") from exc
    reader = PdfReader(BytesIO(data))
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    return text.strip()


def _parse_docx(data: bytes) -> str:
    try:
        import docx
    except ImportError as exc:
        raise ValueError("当前环境未安装 python-docx，暂时无法解析 DOCX。可以先上传 txt/md，或执行 pip install python-docx。") from exc
    document = docx.Document(BytesIO(data))
    parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts).strip()
