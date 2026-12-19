import asyncio
import shutil
import subprocess
import tempfile
import uuid
from pathlib import Path
import pymupdf
from fastapi import BackgroundTasks, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from pdf2docx import Converter

app = FastAPI(title="DOCX ↔ PDF Converter")

MAX_BYTES = 20 * 1024 * 1024  # 20 MB


def find_soffice() -> Path:
    for name in ("soffice", "libreoffice"):
        found = shutil.which(name)
        if found:
            return Path(found)
    fallback = Path(r"D:\LibreOffice\program\soffice.exe")
    if fallback.exists():
        return fallback
    raise RuntimeError("LibreOffice not found on PATH.")


def cleanup_dir(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)


def run_pdf_to_docx(pdf_path: Path, docx_path: Path) -> None:
    cv = Converter(str(pdf_path))
    try:
        cv.convert(str(docx_path))
    finally:
        cv.close()


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    html_path = Path(__file__).parent / "templates" / "index.html"
    return HTMLResponse(html_path.read_text(encoding="utf-8"))


@app.post("/convert")
async def convert_docx_to_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    filename = Path(file.filename or "document.docx").name
    if not filename.lower().endswith(".docx"):
        raise HTTPException(status_code=400, detail="Only .docx files are supported.")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 20 MB limit.")

    soffice = find_soffice()
    temp_dir = Path(tempfile.mkdtemp(prefix=f"docx_{uuid.uuid4().hex}_"))
    background_tasks.add_task(cleanup_dir, temp_dir)

    input_path = temp_dir / "input.docx"
    input_path.write_bytes(data)

    cmd = [
        str(soffice),
        "--headless",
        "--nologo",
        "--nofirststartwizard",
        "--convert-to",
        "pdf",
        "--outdir",
        str(temp_dir),
        str(input_path),
    ]

    try:
        proc = await asyncio.to_thread(
            subprocess.run, cmd, capture_output=True, text=True, timeout=120
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Conversion timed out.")

    pdf_path = temp_dir / "input.pdf"
    if proc.returncode != 0 or not pdf_path.exists():
        err = (proc.stderr or proc.stdout or "LibreOffice failed").strip()
        raise HTTPException(status_code=500, detail=f"Conversion failed: {err}")

    return FileResponse(
        path=pdf_path,
        media_type="application/pdf",
        filename=f"{Path(filename).stem}.pdf",
    )


@app.post("/convert-pdf-to-docx")
async def convert_pdf_to_docx(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    filename = Path(file.filename or "document.pdf").name
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only .pdf files are supported.")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="File exceeds 20 MB limit.")

    temp_dir = Path(tempfile.mkdtemp(prefix=f"pdf_{uuid.uuid4().hex}_"))
    background_tasks.add_task(cleanup_dir, temp_dir)

    input_path = temp_dir / "input.pdf"
    output_path = temp_dir / "output.docx"
    input_path.write_bytes(data)

    try:
        await asyncio.wait_for(
            asyncio.to_thread(run_pdf_to_docx, input_path, output_path),
            timeout=120,
        )
    except TimeoutError:
        raise HTTPException(status_code=504, detail="Conversion timed out.")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Conversion failed: {exc}")

    if not output_path.exists():
        raise HTTPException(status_code=500, detail="DOCX output was not generated.")

    return FileResponse(
        path=output_path,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=f"{Path(filename).stem}.docx",
    )

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=True)