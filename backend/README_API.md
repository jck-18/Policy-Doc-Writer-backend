# Document Processing Pipeline API

A comprehensive FastAPI application for processing PDF documents, editing content with LLM, and assembling final documents.

## Features

- **PDF Processing**: Upload and chunk PDF documents into semantic pieces
- **LLM-Powered Editing**: Edit document chunks using natural language instructions
- **Version Control**: Track multiple versions of edited documents
- **PDF Assembly**: Reconstruct PDFs from edited chunks using HTML/CSS
- **Run Management**: Organize and track processing runs
- **File Management**: Download processed files and view results

## Quick Start

### Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Start the API server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Access the API

- **API Documentation**: http://localhost:8000/docs
- **Alternative Docs**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/health

## API Endpoints

### Health & Status

#### `GET /health`
Check API health and configuration status.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00",
  "version": "1.0.0",
  "openai_configured": true
}
```

### Run Management

#### `GET /runs`
List all processing runs with their metadata.

**Response:**
```json
[
  {
    "run_id": "run_1",
    "created_at": "2024-01-15T10:00:00",
    "source_pdf": "document.pdf",
    "description": "Business loan agreement",
    "status": "completed",
    "total_chunks": 45,
    "processing_time": 12.5
  }
]
```

#### `GET /runs/{run_id}`
Get detailed information about a specific run.

#### `DELETE /runs/{run_id}`
Delete a run and all its associated files.

### PDF Processing

#### `POST /process/pdf`
Upload and process a PDF file into semantic chunks.

**Request:**
- `file`: PDF file (multipart/form-data)
- `description`: Optional description (form field)

**Response:**
```json
{
  "run_id": "run_1",
  "created_at": "2024-01-15T10:00:00",
  "source_pdf": "document.pdf",
  "description": "Business loan agreement",
  "status": "processing",
  "total_chunks": 0
}
```

**Example cURL:**
```bash
curl -X POST "http://localhost:8000/process/pdf" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@document.pdf" \
  -F "description=Business loan agreement"
```

### Chunk Management

#### `GET /runs/{run_id}/chunks`
Get chunks for a specific run and version.

**Query Parameters:**
- `version`: Optional version identifier (default: latest)

**Response:**
```json
[
  {
    "id": "chunk_0001",
    "content": "BUSINESS LOAN AGREEMENT\n\nThis Business Loan Agreement...",
    "chunk_type": "header",
    "page_number": 1,
    "hierarchy_level": 0
  }
]
```

#### `GET /runs/{run_id}/chunks/stripped`
Get stripped chunks optimized for LLM editing.

**Response:**
```json
{
  "document_id": "document",
  "total_chunks": 45,
  "chunks": [
    {
      "id": "chunk_0001",
      "content": "BUSINESS LOAN AGREEMENT...",
      "chunk_type": "header"
    }
  ]
}
```

### Document Editing

#### `POST /edit/text`
Edit document chunks using text instruction.

**Request:**
```json
{
  "run_id": "run_1",
  "instruction": "Change interest rate from 5% to 7%",
  "version": "v1"
}
```

**Response:**
```json
{
  "run_id": "run_1",
  "version": "v2",
  "instruction": "Change interest rate from 5% to 7%",
  "instruction_md": "/path/to/instruction.md",
  "edits_applied": 3,
  "final_path": "/path/to/version/folder",
  "edit_suggestions": {
    "edits": [...],
    "summary": "Updated interest rate in loan terms"
  }
}
```

#### `POST /edit/file`
Edit document chunks using instruction from a file.

**Request:**
```json
{
  "run_id": "run_1",
  "instruction_file_path": "/path/to/instructions.pdf",
  "version": "v1"
}
```

#### `GET /runs/{run_id}/versions`
List all versions for a run.

#### `GET /runs/{run_id}/latest-version`
Get the latest version identifier.

### PDF Assembly

#### `POST /assemble/pdf`
Assemble PDF from chunks.

**Request:**
```json
{
  "run_id": "run_1",
  "version": "v2",
  "output_filename": "final_document.pdf"
}
```

**Response:**
```json
{
  "message": "PDF assembled successfully",
  "output_path": "/path/to/final_document.pdf",
  "download_url": "/files/run_1/output/final_document.pdf"
}
```

#### `GET /runs/{run_id}/output`
List all output files for a run.

### File Management

#### `GET /download/{run_id}/output/{filename}`
Download an output file (PDF, HTML).

#### `GET /download/{run_id}/chunks`
Download chunks JSON file.

### Utilities

#### `GET /runs/{run_id}/status`
Get processing status for a run.

**Response:**
```json
{
  "run_id": "run_1",
  "status": "completed",
  "message": "Processing completed successfully",
  "progress": 100.0
}
```

## Usage Examples

### Complete Workflow

1. **Upload and Process PDF:**
```bash
curl -X POST "http://localhost:8000/process/pdf" \
  -F "file=@loan_agreement.pdf" \
  -F "description=Business loan agreement template"
```

2. **Check Processing Status:**
```bash
curl "http://localhost:8000/runs/run_1/status"
```

3. **Edit Document:**
```bash
curl -X POST "http://localhost:8000/edit/text" \
  -H "Content-Type: application/json" \
  -d '{
    "run_id": "run_1",
    "instruction": "Change interest rate from 5% to 7% and update company name to ABC Corp"
  }'
```

4. **Assemble Final PDF:**
```bash
curl -X POST "http://localhost:8000/assemble/pdf" \
  -H "Content-Type: application/json" \
  -d '{
    "run_id": "run_1",
    "version": "v2"
  }'
```

5. **Download Final Document:**
```bash
curl -O "http://localhost:8000/download/run_1/output/final_document.pdf"
```

### Python Client Example

```python
import requests
import json

# Base URL
BASE_URL = "http://localhost:8000"

# 1. Upload and process PDF
with open("document.pdf", "rb") as f:
    response = requests.post(
        f"{BASE_URL}/process/pdf",
        files={"file": f},
        data={"description": "Business loan agreement"}
    )
run_info = response.json()
run_id = run_info["run_id"]

# 2. Wait for processing to complete
while True:
    status = requests.get(f"{BASE_URL}/runs/{run_id}/status").json()
    if status["status"] == "completed":
        break
    time.sleep(2)

# 3. Edit document
edit_response = requests.post(
    f"{BASE_URL}/edit/text",
    json={
        "run_id": run_id,
        "instruction": "Change interest rate to 7%"
    }
)
edit_result = edit_response.json()

# 4. Assemble PDF
assemble_response = requests.post(
    f"{BASE_URL}/assemble/pdf",
    json={
        "run_id": run_id,
        "version": edit_result["version"]
    }
)
assemble_result = assemble_response.json()

# 5. Download final PDF
pdf_response = requests.get(assemble_result["download_url"])
with open("final_document.pdf", "wb") as f:
    f.write(pdf_response.content)
```

## Configuration

### Environment Variables

- `OPENAI_API_KEY`: OpenAI API key for LLM processing (required)

### File Structure

```
runs/
├── run_1/
│   ├── input/
│   │   └── document.pdf
│   ├── chunks/
│   │   ├── chunks.json
│   │   └── chunks_stripped.json
│   ├── versions/
│   │   ├── v1/
│   │   │   ├── chunks.json
│   │   │   ├── chunks_stripped.json
│   │   │   └── version_metadata.json
│   │   └── v2/
│   ├── output/
│   │   ├── final_document.pdf
│   │   └── final_document.html
│   ├── instructions/
│   │   └── instruction_*.md
│   └── run_metadata.json
```

## Error Handling

The API returns structured error responses:

```json
{
  "error": "Run not found",
  "detail": "Run run_999 not found",
  "timestamp": "2024-01-15T10:30:00"
}
```

Common HTTP status codes:
- `200`: Success
- `400`: Bad Request (invalid input)
- `404`: Not Found (run/file not found)
- `500`: Internal Server Error

## Development

### Running in Development Mode

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Running in Production

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Testing

```bash
# Test health endpoint
curl http://localhost:8000/health

# Test with sample PDF
curl -X POST "http://localhost:8000/process/pdf" \
  -F "file=@sample.pdf" \
  -F "description=Test document"
```

## Dependencies

- **FastAPI**: Web framework
- **PyMuPDF**: PDF processing
- **OpenAI**: LLM integration
- **ReportLab**: PDF generation
- **python-docx**: Word document processing
- **xhtml2pdf/weasyprint**: HTML to PDF conversion

## License

This project is part of the Document Writer system.



