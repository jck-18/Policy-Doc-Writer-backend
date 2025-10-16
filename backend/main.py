#!/usr/bin/env python3
"""
FastAPI Main Application - Document Processing Pipeline

This FastAPI application exposes all endpoints necessary for the document processing pipeline,
including PDF chunking, document editing, PDF assembly, and run management.

Endpoints:
- PDF Processing: Upload and chunk PDF documents
- Document Editing: Edit chunks using LLM with versioning
- PDF Assembly: Reconstruct PDFs from edited chunks
- Run Management: List, manage, and track processing runs
- File Management: Download processed files and view results

Usage:
    uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""

from fastapi import FastAPI, HTTPException, UploadFile, File, Form, Depends, BackgroundTasks
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import os
import json
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
import asyncio
from contextlib import asynccontextmanager

# Import our modules
from pdf_chunker import PDFChunker, save_chunks_to_json, create_stripped_chunks
from document_editor import DocumentEditor
from html_pdf_assembler import HTMLPDFAssembler
from run_manager import RunManager
from config import OPENAI_API_KEY

# Global instances
run_manager = RunManager()
document_editor = DocumentEditor()
pdf_assembler = HTMLPDFAssembler()

# Helper function to normalize run_id
def normalize_run_id(run_id: str) -> str:
    """Normalize run_id to handle both '6' and 'run_6' formats"""
    if not run_id.startswith('run_'):
        return f"run_{run_id}"
    return run_id

# Pydantic Models
class RunInfo(BaseModel):
    run_id: str
    created_at: str
    source_pdf: str
    description: str
    status: str
    total_chunks: int
    processing_time: Optional[float] = None

class ChunkInfo(BaseModel):
    id: str
    content: str
    chunk_type: str
    page_number: int
    hierarchy_level: int

class EditRequest(BaseModel):
    run_id: str
    instruction: str
    version: Optional[str] = None

class EditFromFileRequest(BaseModel):
    run_id: str
    instruction_file_path: str
    version: Optional[str] = None

class AssemblyRequest(BaseModel):
    run_id: str
    version: Optional[str] = None
    output_filename: Optional[str] = None

class ProcessingStatus(BaseModel):
    run_id: str
    status: str
    message: str
    progress: Optional[float] = None

class ErrorResponse(BaseModel):
    error: str
    detail: Optional[str] = None
    timestamp: str

class ResolveEditRequestModel(BaseModel):
    old_content: str
    new_content: str
    status: str  # 'accepted' | 'rejected'
    chunk_id: Optional[str] = None

class DiffItem(BaseModel):
    chunk_id: str
    old_content: str
    new_content: str
    chunk_type: Optional[str] = None

# FastAPI App
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    print("🚀 Starting Document Processing Pipeline API")
    print(f"📁 Runs directory: {run_manager.runs_base_dir}")
    print(f"🔑 OpenAI API Key configured: {'Yes' if OPENAI_API_KEY else 'No'}")
    
    # Ensure runs directory exists
    run_manager.runs_base_dir.mkdir(exist_ok=True)
    
    yield
    
    # Shutdown
    print("🛑 Shutting down Document Processing Pipeline API")

app = FastAPI(
    title="Document Processing Pipeline API",
    description="A comprehensive API for processing PDF documents, editing content with LLM, and assembling final documents",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for serving generated files
app.mount("/files", StaticFiles(directory="runs"), name="files")

# Health Check
@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0",
        "openai_configured": bool(OPENAI_API_KEY)
    }

# Run Management Endpoints
@app.get("/runs", response_model=List[RunInfo], tags=["Run Management"])
async def list_runs():
    """
    List all processing runs
    
    Returns a list of all runs with their metadata including status, creation time, and chunk counts.
    """
    try:
        runs = run_manager.list_runs()
        valid_runs = []
        
        for run in runs:
            try:
                # Ensure all required fields are present with defaults
                run_data = {
                    'run_id': run.get('run_id', 'unknown'),
                    'created_at': run.get('created_at', datetime.now().isoformat()),
                    'source_pdf': run.get('source_pdf', ''),
                    'description': run.get('description', 'No description'),
                    'status': run.get('status', 'unknown'),
                    'total_chunks': run.get('total_chunks', 0),
                    'processing_time': run.get('processing_time')
                }
                valid_runs.append(RunInfo(**run_data))
            except Exception as run_error:
                print(f"⚠️ Skipping invalid run {run.get('run_id', 'unknown')}: {run_error}")
                continue
        
        return valid_runs
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list runs: {str(e)}")

@app.get("/runs/{run_id}", response_model=RunInfo, tags=["Run Management"])
async def get_run_info(run_id: str):
    """
    Get detailed information about a specific run
    
    Returns metadata for the specified run including processing status and file paths.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        run_info = run_manager.get_run_info(run_id)
        if not run_info:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        return RunInfo(**run_info)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get run info: {str(e)}")

@app.delete("/runs/{run_id}", tags=["Run Management"])
async def delete_run(run_id: str):
    """
    Delete a specific run and all its associated files
    
    Permanently removes the run directory and all contained files.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        run_path = run_manager.runs_base_dir / run_id
        if not run_path.exists():
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        
        shutil.rmtree(run_path)
        return {"message": f"Run {run_id} deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete run: {str(e)}")

# PDF Processing Endpoints
@app.post("/process/pdf", response_model=RunInfo, tags=["PDF Processing"])
async def process_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    description: str = Form("")
):
    """
    Upload and process a PDF file into semantic chunks
    
    Uploads a PDF file and processes it into meaningful chunks using LLM-based analysis.
    Returns run information for tracking the processing status.
    """
    try:
        # Validate file type
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="File must be a PDF")
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        try:
            # Create new run (copies tmp file into runs directory)
            run_id = run_manager.create_new_run(tmp_file_path, description)
            
            # Process PDF in background using the copied input PDF inside the run folder
            background_tasks.add_task(process_pdf_background, run_id)
            
            # Get run info
            run_info = run_manager.get_run_info(run_id)
            return RunInfo(**run_info)
            
        finally:
            # Clean up temporary file (safe since file was copied into run folder)
            os.unlink(tmp_file_path)
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process PDF: {str(e)}")

async def process_pdf_background(run_id: str):
    """Background task to process PDF"""
    try:
        # Update status
        run_manager.current_run_id = run_id
        run_manager.current_run_path = run_manager.runs_base_dir / run_id
        run_manager.update_run_status("processing")
        
        # Process PDF
        chunker = PDFChunker()
        run_info = run_manager.get_run_info(run_id) or {}
        input_pdf_path = run_info.get('input_pdf')
        if not input_pdf_path or not Path(input_pdf_path).exists():
            raise FileNotFoundError(f"Input PDF not found for run {run_id}")
        document_structure = chunker.process_pdf(input_pdf_path)
        
        # Convert to dictionary
        chunks_data = {
            'document_id': document_structure.document_id,
            'total_pages': document_structure.total_pages,
            'chunks': [chunk.__dict__ for chunk in document_structure.chunks],
            'hierarchy_tree': document_structure.hierarchy_tree,
            'metadata': document_structure.metadata
        }
        
        # Save chunks
        chunks_file = run_manager.save_chunks(chunks_data)
        
        # Create stripped version
        chunks_dir = run_manager.get_chunks_dir()
        stripped_file = chunks_dir / "chunks_stripped.json"
        stripped_data = create_stripped_chunks(chunks_data)
        
        with open(stripped_file, 'w', encoding='utf-8') as f:
            json.dump(stripped_data, f, indent=2, ensure_ascii=False)
        
        # Update status
        run_manager.update_run_status("completed")
        
    except Exception as e:
        run_manager.update_run_status("failed")
        print(f"Background processing failed for {run_id}: {str(e)}")

# Chunk Management Endpoints
@app.get("/runs/{run_id}/chunks", response_model=List[ChunkInfo], tags=["Chunk Management"])
async def get_chunks(run_id: str, version: Optional[str] = None):
    """
    Get chunks for a specific run and version
    
    Returns the chunks for the specified run. If version is provided, returns chunks for that version.
    Otherwise, returns the latest version chunks.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
            
        run_path = run_manager.runs_base_dir / run_id
        if not run_path.exists():
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        
        # Determine chunks file path
        if version:
            chunks_file = run_path / "versions" / version / "chunks.json"
        else:
            # Try latest version first
            latest_file = run_path / "latest.txt"
            if latest_file.exists():
                with open(latest_file, 'r', encoding='utf-8') as f:
                    version = f.read().strip()
                chunks_file = run_path / "versions" / version / "chunks.json"
            else:
                # Fallback to original chunks
                chunks_file = run_path / "chunks" / "chunks.json"
        
        if not chunks_file.exists():
            raise HTTPException(status_code=404, detail=f"Chunks not found for run {run_id}")
        
        # Load chunks
        with open(chunks_file, 'r', encoding='utf-8') as f:
            chunks_data = json.load(f)
        
        chunks = chunks_data.get('chunks', [])
        return [ChunkInfo(**chunk) for chunk in chunks]
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get chunks: {str(e)}")

@app.get("/runs/{run_id}/document", tags=["Document Display"])
async def get_formatted_document(run_id: str, version: Optional[str] = None, show_pending: bool = False):
    """
    Get formatted document content for UI display
    
    Returns the document as properly formatted sections that look like a real document,
    rather than raw chunks. This is what the UI should display to users.
    
    If show_pending=True, includes pending edits as EditableContent objects.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
            
        run_path = run_manager.runs_base_dir / run_id
        if not run_path.exists():
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        
        # Determine chunks file path
        if version:
            chunks_file = run_path / "versions" / version / "chunks.json"
        else:
            # Try latest version first
            latest_file = run_path / "latest.txt"
            if latest_file.exists():
                with open(latest_file, 'r', encoding='utf-8') as f:
                    version = f.read().strip()
                chunks_file = run_path / "versions" / version / "chunks.json"
            else:
                # Fallback to original chunks
                chunks_file = run_path / "chunks" / "chunks.json"
        
        if not chunks_file.exists():
            raise HTTPException(status_code=404, detail=f"Chunks not found for run {run_id}")
        
        # Load chunks
        with open(chunks_file, 'r', encoding='utf-8') as f:
            chunks_data = json.load(f)
        
        chunks = chunks_data.get('chunks', [])
        
        # Get pending diffs if requested - SIMPLIFIED APPROACH
        pending_diffs = {}
        if show_pending:
            try:
                # Simple approach: just get the latest version and compare with original
                latest_version = document_editor.get_latest_version(run_id)
                if latest_version and latest_version != "v1":
                    # Compare latest version with original chunks
                    latest_file = run_path / "versions" / latest_version / "chunks.json"
                    original_file = run_path / "chunks" / "chunks.json"
                    
                    if latest_file.exists() and original_file.exists():
                        with open(latest_file, 'r', encoding='utf-8') as f:
                            latest_data = json.load(f)
                        with open(original_file, 'r', encoding='utf-8') as f:
                            original_data = json.load(f)
                        
                        latest_chunks = {c['id']: c for c in latest_data.get('chunks', [])}
                        original_chunks = {c['id']: c for c in original_data.get('chunks', [])}
                        
                        # Find differences
                        for chunk_id, latest_chunk in latest_chunks.items():
                            original_chunk = original_chunks.get(chunk_id, {})
                            if latest_chunk.get('content', '') != original_chunk.get('content', ''):
                                pending_diffs[chunk_id] = {
                                    'chunk_id': chunk_id,
                                    'old_content': original_chunk.get('content', ''),
                                    'new_content': latest_chunk.get('content', ''),
                                    'chunk_type': latest_chunk.get('chunk_type', 'paragraph')
                                }
            except Exception as e:
                print(f"Could not load pending diffs: {e}")
                # Continue without diffs
        
        # Format chunks into document sections
        formatted_sections = _format_chunks_to_document_sections_with_diffs(chunks, pending_diffs)
        
        return {
            "document_id": chunks_data.get('document_id', run_id),
            "version": version or "original",
            "sections": formatted_sections,
            "metadata": {
                "total_sections": len(formatted_sections),
                "total_chunks": len(chunks),
                "pending_edits": len(pending_diffs),
                "formatted_at": datetime.now().isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get formatted document: {str(e)}")

def _format_chunks_to_document_sections(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Convert raw chunks into properly formatted document sections for UI display
    """
    return _format_chunks_to_document_sections_with_diffs(chunks, {})

def _format_chunks_to_document_sections_with_diffs(chunks: List[Dict[str, Any]], pending_diffs: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Convert raw chunks into properly formatted document sections for UI display
    If pending_diffs is provided, chunks with pending edits will be shown as EditableContent
    """
    sections = []
    current_section = None
    
    for chunk in chunks:
        chunk_type = chunk.get('chunk_type', 'paragraph')
        content = chunk.get('content', '').strip()
        chunk_id = chunk.get('id', '')
        
        if not content:
            continue
            
        # Skip disclaimer and template metadata chunks
        if 'juro' in content.lower() or 'template' in content.lower() or 'disclaimer' in content.lower():
            continue
        
        # Check if this chunk has pending edits
        has_pending_edit = chunk_id in pending_diffs
        editable_content = None
        if has_pending_edit:
            diff = pending_diffs[chunk_id]
            # Create EditableContent object for pending edits
            editable_content = {
                'old_content': diff.get('old_content', ''),
                'new_content': diff.get('new_content', ''),
                'status': 'pending',
                'chunk_id': chunk_id
            }
            
        # Group chunks into logical sections
        if chunk_type in ['header', 'title'] and len(str(content)) > 10:
            # Start a new section
            if current_section:
                sections.append(current_section)
            
            current_section = {
                'title': str(content),
                'type': 'section',
                'content': '',  # Don't duplicate title in content
                'subsections': []
            }
            
        elif chunk_type in ['section_header', 'clause'] and len(str(content)) > 5:
            # Extract title from first line, rest as content
            content_str = str(content)
            lines = content_str.split('\n', 1)
            title = lines[0].strip()
            body_content = lines[1].strip() if len(lines) > 1 else ''
            
            # If we have pending edits, use the editable content
            if has_pending_edit and editable_content:
                body_content = editable_content
            
            # Add as subsection
            if current_section:
                current_section['subsections'].append({
                    'title': title,
                    'type': 'subsection',
                    'content': body_content
                })
            else:
                # Create a new section if none exists
                current_section = {
                    'title': 'Document Content',
                    'type': 'section',
                    'content': '',
                    'subsections': [{
                        'title': title,
                        'type': 'subsection',
                        'content': body_content
                    }]
                }
                
        else:
            # Regular content (paragraph, amount, date, etc.)
            if current_section:
                # Use editable content if available, otherwise use regular content
                content_to_add = editable_content if has_pending_edit and editable_content else content
                
                # Deduplicate content - don't add if already present
                if current_section['content']:
                    # Check if content is already in the section
                    if str(content_to_add) not in str(current_section['content']):
                        current_section['content'] += '\n\n' + str(content_to_add)
                else:
                    current_section['content'] = content_to_add
            else:
                # Create a new section for orphaned content
                content_to_add = editable_content if has_pending_edit and editable_content else content
                current_section = {
                    'title': 'Document Content',
                    'type': 'section',
                    'content': content_to_add,
                    'subsections': []
                }
    
    # Add the last section
    if current_section:
        sections.append(current_section)
    
    # If no sections were created, create one with all content
    if not sections:
        all_content = '\n\n'.join([str(chunk.get('content', '')) for chunk in chunks if chunk.get('content')])
        sections.append({
            'title': 'Document Content',
            'type': 'section',
            'content': all_content,
            'subsections': []
        })
    
    return sections

@app.get("/runs/{run_id}/chunks/stripped", tags=["Chunk Management"])
async def get_stripped_chunks(run_id: str, version: Optional[str] = None):
    """
    Get stripped chunks for LLM editing
    
    Returns a simplified version of chunks containing only id, content, and chunk_type.
    This is optimized for LLM processing and editing.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        run_path = run_manager.runs_base_dir / run_id
        if not run_path.exists():
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        
        # Determine stripped chunks file path
        if version:
            stripped_file = run_path / "versions" / version / "chunks_stripped.json"
        else:
            # Try latest version first
            latest_file = run_path / "latest.txt"
            if latest_file.exists():
                with open(latest_file, 'r', encoding='utf-8') as f:
                    version = f.read().strip()
                stripped_file = run_path / "versions" / version / "chunks_stripped.json"
            else:
                # Fallback to original stripped chunks
                stripped_file = run_path / "chunks" / "chunks_stripped.json"
        
        if not stripped_file.exists():
            raise HTTPException(status_code=404, detail=f"Stripped chunks not found for run {run_id}")
        
        # Load and return stripped chunks
        with open(stripped_file, 'r', encoding='utf-8') as f:
            return json.load(f)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get stripped chunks: {str(e)}")

# Document Editing Endpoints
@app.post("/edit/text", tags=["Document Editing"])
async def edit_document_text(request: EditRequest):
    """
    Edit document chunks using text instruction
    
    Applies edits to document chunks based on natural language instruction.
    Creates a new version with the applied changes.
    """
    try:
        result = document_editor.edit_document(
            run_id=request.run_id,
            instruction=request.instruction,
            version=request.version
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to edit document: {str(e)}")

@app.get("/runs/{run_id}/diff", tags=["Document Editing"])
async def get_pending_diff(run_id: str, version: Optional[str] = None):
    """
    Return a visualizable diff list for the frontend to render accept/reject UI.
    Uses the latest version by default; compares previous vs current version chunks.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        # Determine versions: current and previous
        current_version = version or document_editor.get_latest_version(run_id) or "v1"
        prev_version = document_editor._get_previous_version(current_version) if current_version != "v1" else None

        # Load current chunks
        run_path = run_manager.runs_base_dir / run_id
        if current_version == "v1" or not prev_version:
            current_file = run_path / "chunks" / "chunks.json"
            prev_file = None
        else:
            current_file = run_path / "versions" / current_version / "chunks.json"
            prev_file = run_path / "versions" / prev_version / "chunks.json"

        if not current_file.exists():
            raise HTTPException(status_code=404, detail="Current chunks not found")

        with open(current_file, 'r', encoding='utf-8') as f:
            current_data = json.load(f)
        current_chunks = {c['id']: c for c in current_data.get('chunks', [])}

        prev_chunks = {}
        if prev_file and prev_file.exists():
            with open(prev_file, 'r', encoding='utf-8') as f:
                prev_data = json.load(f)
            prev_chunks = {c['id']: c for c in prev_data.get('chunks', [])}

        diffs: List[Dict[str, Any]] = []
        for cid, cur in current_chunks.items():
            old_c = prev_chunks.get(cid, {}).get('content', '')
            new_c = cur.get('content', '')
            if old_c != new_c:
                diffs.append({
                    'chunk_id': cid,
                    'old_content': old_c,
                    'new_content': new_c,
                    'chunk_type': cur.get('chunk_type')
                })

        return { 'version': current_version, 'previous_version': prev_version, 'diffs': diffs }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate diff: {str(e)}")

@app.post("/runs/{run_id}/edits/resolve", tags=["Document Editing"])
async def resolve_edit(run_id: str, payload: ResolveEditRequestModel):
    """
    Accept or reject an edit by replacing chunk content (accept) or restoring old content (reject).
    Creates a new version with resolved content.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        # Load latest version baseline
        latest_version = document_editor.get_latest_version(run_id) or "v1"
        chunks_context = document_editor._load_chunks_for_version(run_id, latest_version)
        if not chunks_context:
            raise HTTPException(status_code=404, detail="No chunks found for run")

        # Build an edit suggestion in the same format the editor expects
        action = 'edit'
        new_content = payload.new_content if payload.status == 'accepted' else payload.old_content
        edit_suggestions = {
            'edits': [{
                'action': action,
                'chunk_id': 'unknown',  # Frontend should provide specific chunk_id; using content match as backup
                'old_content': payload.old_content,
                'new_content': new_content,
                'chunk_type': None,
                'reasoning': f"User {payload.status} change"
            }],
            'summary': f"User {payload.status} edit"
        }

        # Use provided chunk_id if available, otherwise try to find by content match
        target_chunk_id = payload.chunk_id
        if not target_chunk_id:
            full_chunks = chunks_context['full_chunks']['chunks']
            for ch in full_chunks:
                if ch.get('content') == payload.old_content or ch.get('content') == payload.new_content:
                    target_chunk_id = ch.get('id')
                    break
        
        if not target_chunk_id:
            raise HTTPException(status_code=400, detail="Unable to locate target chunk for resolution")
        
        edit_suggestions['edits'][0]['chunk_id'] = target_chunk_id

        # Apply a versioned save with this single change
        updated = document_editor._apply_edits(chunks_context, edit_suggestions)
        new_version = document_editor._get_next_version(run_id)
        final_path = document_editor._save_versioned_chunks(run_id, new_version, updated, edit_suggestions)

        return { 'message': 'Resolution applied', 'status': payload.status, 'version': new_version, 'final_path': final_path }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to resolve edit: {str(e)}")

@app.post("/runs/{run_id}/data_upload/map", tags=["Document Editing"])
async def upload_and_map_instruction_file(
    run_id: str,
    file: UploadFile = File(...)
):
    """
    Upload instruction file and apply edits to document chunks
    
    Uploads an instruction file (PDF, TXT, MD, DOCX) and applies the extracted instructions
    to edit the document chunks. Returns mapping results and updated document.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        
        # Validate file type
        allowed_extensions = ['.pdf', '.txt', '.md', '.docx', '.json']
        file_extension = Path(file.filename).suffix.lower()
        
        if file_extension not in allowed_extensions:
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported file format: {file_extension}. Allowed: {', '.join(allowed_extensions)}"
            )
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_file_path = tmp_file.name
        
        try:
            # Process the instruction file and apply edits
            result = document_editor.edit_document_from_file(
                run_id=run_id,
                instruction_file=tmp_file_path,
                version=None  # Auto-generate version
            )
            
            # Format response to match frontend expectations
            edit_suggestions = result.get('edit_suggestions', {})
            edits = edit_suggestions.get('edits', [])
            
            # Format items for frontend display
            formatted_items = []
            for edit in edits:
                formatted_items.append({
                    'query': edit.get('reasoning', 'Edit applied'),
                    'replacements': 1,  # Each edit is one replacement
                    'chunk_id': edit.get('chunk_id', ''),
                    'action': edit.get('action', 'edit'),
                    'old_content': edit.get('old_content', ''),
                    'new_content': edit.get('new_content', ''),
                    'chunk_type': edit.get('chunk_type', '')
                })
            
            return {
                "message": "Instruction file processed successfully",
                "items": formatted_items,
                "total_replacements": len(edits),
                "output": f"Applied {len(edits)} edits to document",
                "version": result.get('version', 'unknown')
            }
            
        finally:
            # Clean up temporary file
            os.unlink(tmp_file_path)
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process instruction file: {str(e)}")

@app.post("/edit/file", tags=["Document Editing"])
async def edit_document_file(request: EditFromFileRequest):
    """
    Edit document chunks using instruction from a file
    
    Applies edits to document chunks based on instructions from an uploaded document file.
    Supports PDF, TXT, MD, and DOCX instruction files.
    """
    try:
        result = document_editor.edit_document_from_file(
            run_id=request.run_id,
            instruction_file=request.instruction_file_path,
            version=request.version
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to edit document from file: {str(e)}")

@app.get("/runs/{run_id}/versions", tags=["Document Editing"])
async def list_versions(run_id: str):
    """
    List all versions for a run
    
    Returns a list of all versions created for the specified run, including metadata about edits applied.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        versions = document_editor.list_versions(run_id)
        return versions
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list versions: {str(e)}")

@app.get("/runs/{run_id}/latest-version", tags=["Document Editing"])
async def get_latest_version(run_id: str):
    """
    Get the latest version for a run
    
    Returns the version identifier for the most recent version of the specified run.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        latest_version = document_editor.get_latest_version(run_id)
        if not latest_version:
            raise HTTPException(status_code=404, detail=f"No versions found for run {run_id}")
        return {"latest_version": latest_version}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get latest version: {str(e)}")

# PDF Assembly Endpoints
@app.post("/assemble/pdf", tags=["PDF Assembly"])
async def assemble_pdf(request: AssemblyRequest):
    """
    Assemble PDF from chunks
    
    Reconstructs a PDF document from the processed chunks using HTML/CSS rendering.
    Returns the path to the generated PDF file.
    """
    try:
        output_path = pdf_assembler.assemble_pdf(
            run_id=request.run_id,
            version=request.version,
            output_path=request.output_filename
        )
        
        return {
            "message": "PDF assembled successfully",
            "output_path": output_path,
            "download_url": f"/files/{request.run_id}/output/{Path(output_path).name}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to assemble PDF: {str(e)}")

@app.get("/runs/{run_id}/output", tags=["PDF Assembly"])
async def list_output_files(run_id: str):
    """
    List all output files for a run
    
    Returns a list of all generated output files (PDFs, HTML) for the specified run.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        run_path = run_manager.runs_base_dir / run_id
        if not run_path.exists():
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        
        output_dir = run_path / "output"
        if not output_dir.exists():
            return {"files": []}
        
        files = []
        for file_path in output_dir.iterdir():
            if file_path.is_file():
                files.append({
                    "filename": file_path.name,
                    "size": file_path.stat().st_size,
                    "created": datetime.fromtimestamp(file_path.stat().st_ctime).isoformat(),
                    "download_url": f"/files/{run_id}/output/{file_path.name}"
                })
        
        return {"files": files}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list output files: {str(e)}")

# File Download Endpoints
@app.get("/download/{run_id}/output/{filename}", tags=["File Management"])
async def download_output_file(run_id: str, filename: str):
    """
    Download an output file
    
    Downloads a specific output file (PDF, HTML) from a run's output directory.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        file_path = run_manager.runs_base_dir / run_id / "output" / filename
        if not file_path.exists():
            raise HTTPException(status_code=404, detail=f"File {filename} not found")
        
        return FileResponse(
            path=str(file_path),
            filename=filename,
            media_type='application/octet-stream'
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download file: {str(e)}")

@app.get("/download/{run_id}/chunks", tags=["File Management"])
async def download_chunks(run_id: str, version: Optional[str] = None):
    """
    Download chunks JSON file
    
    Downloads the chunks JSON file for a specific run and version.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        run_path = run_manager.runs_base_dir / run_id
        if not run_path.exists():
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        
        # Determine chunks file path
        if version:
            chunks_file = run_path / "versions" / version / "chunks.json"
        else:
            chunks_file = run_path / "chunks" / "chunks.json"
        
        if not chunks_file.exists():
            raise HTTPException(status_code=404, detail=f"Chunks file not found")
        
        return FileResponse(
            path=str(chunks_file),
            filename=f"chunks_{run_id}_{version or 'original'}.json",
            media_type='application/json'
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to download chunks: {str(e)}")

# Utility Endpoints
@app.get("/runs/{run_id}/status", response_model=ProcessingStatus, tags=["Utilities"])
async def get_processing_status(run_id: str):
    """
    Get processing status for a run
    
    Returns the current processing status and progress information for a run.
    """
    try:
        # Normalize run_id
        run_id = normalize_run_id(run_id)
        run_info = run_manager.get_run_info(run_id)
        if not run_info:
            raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
        
        status = run_info.get('status', 'unknown')
        message = {
            'created': 'Run created, ready for processing',
            'processing': 'Currently processing PDF and creating chunks',
            'completed': 'Processing completed successfully',
            'failed': 'Processing failed'
        }.get(status, 'Unknown status')
        
        return ProcessingStatus(
            run_id=run_id,
            status=status,
            message=message,
            progress=100.0 if status == 'completed' else (50.0 if status == 'processing' else 0.0)
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")

@app.get("/", tags=["Documentation"])
async def root():
    """
    API root endpoint with documentation links
    """
    return {
        "message": "Document Processing Pipeline API",
        "version": "1.0.0",
        "documentation": "/docs",
        "health": "/health",
        "endpoints": {
            "runs": "/runs",
            "process_pdf": "/process/pdf",
            "edit_text": "/edit/text",
            "edit_file": "/edit/file",
            "assemble_pdf": "/assemble/pdf",
            "download": "/download/{run_id}/output/{filename}"
        }
    }

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content=ErrorResponse(
            error=exc.detail,
            timestamp=datetime.now().isoformat()
        ).dict()
    )

@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content=ErrorResponse(
            error="Internal server error",
            detail=str(exc),
            timestamp=datetime.now().isoformat()
        ).dict()
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

