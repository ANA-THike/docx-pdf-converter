# DOCX ↔ PDF Converter

A lightweight web app built with FastAPI for converting documents in both directions:

- **DOCX → PDF** with headless LibreOffice
- **PDF → DOCX** with `pdf2docx`

Upload a file through the browser and download the converted result. The maximum upload size is 20 MB.

## Features

- Drag-and-drop file upload
- DOCX-to-PDF and PDF-to-DOCX conversion
- 20 MB upload limit
- Temporary files are cleaned up after the response
- Docker support with LibreOffice included

## Project structure

```text
docx-pdf-converter/
├── app.py
├── requirements.txt
├── Dockerfile
├── .dockerignore
├── .gitignore
└── templates/
    └── index.html
```

## Run locally

### Requirements

- Python 3.10+
- **LibreOffice** installed on your computer (required for DOCX → PDF conversion). Microsoft Office is not required.

Download and install LibreOffice: https://www.libreoffice.org/download/download-libreoffice/

#### LibreOffice installation location

On Windows, the usual installation location for the 64-bit version is:

```text
C:\Program Files\LibreOffice\program\soffice.exe
```

For a 32-bit installation, it may be:

```text
C:\Program Files (x86)\LibreOffice\program\soffice.exe
```

The exact location can be different if you chose a custom folder during installation. The application looks for `soffice` on your system `PATH` first. If it is not on `PATH`, update the fallback path in the `find_soffice()` function in `app.py` to the actual location of your `soffice.exe` file. For example:

```python
fallback = Path(r"C:\Program Files\LibreOffice\program\soffice.exe")
```

On macOS and Linux, install LibreOffice using the installer or package manager for your system and make sure the `soffice` command is available on `PATH`.

### Setup

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
cd YOUR_REPOSITORY

python -m venv .venv
```

Activate the environment:

**Windows PowerShell**
```powershell
.venv\Scripts\Activate.ps1
```

**macOS / Linux**
```bash
source .venv/bin/activate
```

Install dependencies and start the app:

```bash
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8000

## Run with Docker

Docker includes LibreOffice, so you do not need to install it separately.

```bash
docker build -t docx-pdf-converter .
docker run --rm -p 8000:8000 docx-pdf-converter
```

Open http://localhost:8000

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Web interface |
| POST | `/convert` | Convert an uploaded DOCX file to PDF |
| POST | `/convert-pdf-to-docx` | Convert an uploaded PDF file to DOCX |

Both conversion endpoints expect a multipart form field named `file`.

Example:

```bash
curl -F "file=@report.docx" http://127.0.0.1:8000/convert -o report.pdf
```

## Limitations

- PDF-to-DOCX conversion works best with digital PDFs containing selectable text.
- Scanned PDFs may require OCR before conversion.
- Complex layouts, fonts, tables, and images may not be reproduced perfectly.
- Files larger than 20 MB are rejected.

## License

This project is available under the MIT License. See [LICENSE](LICENSE).
