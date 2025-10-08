#!/usr/bin/env python3
"""
Document Editor - LLM Agent for Editing PDF Chunks

This module provides an LLM-powered agent that can edit document chunks based on user instructions.
It supports edit, delete, and add operations with intelligent positioning and ID generation.

Features:
- Natural language instruction processing
- Edit, delete, and add operations
- Intelligent chunk positioning (chunk_0003a, chunk_0003b)
- Logical content arrangement
- Preserves document structure and formatting

Usage:
    python document_editor.py <run_id> <instruction>
    python document_editor.py run_4 "Change interest rate from 5% to 7%"
"""

import json
import argparse
import os
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import openai
from config import OPENAI_API_KEY
import re
from datetime import datetime
import fitz  # PyMuPDF for document processing
from docx import Document  # python-docx for Word documents


class DocumentEditor:
    """LLM-powered document editor for chunk-based document modification"""
    
    def __init__(self):
        self.client = openai.OpenAI(api_key=OPENAI_API_KEY)
        self.runs_dir = Path("runs")
        
    def edit_document(self, run_id: str, instruction: str, version: str = None) -> Dict[str, Any]:
        """
        Edit document chunks based on user instruction
        
        Args:
            run_id: The run ID containing the chunks to edit
            instruction: Natural language instruction for editing
            version: Optional version identifier (auto-generated if not provided)
            
        Returns:
            Dictionary containing edit results and updated chunks
        """
        print(f"📝 Editing document for run: {run_id}")
        print(f"📋 Instruction: {instruction}")
        
        # Get or create version
        if not version:
            version = self._get_next_version(run_id)
        
        print(f"🔢 Version: {version}")
        
        # Save instruction as markdown file
        instruction_md_path = self._save_text_instruction_markdown(run_id, instruction, version)
        
        # Load chunks (from previous version if exists)
        chunks_data = self._load_chunks_for_version(run_id, version)
        if not chunks_data:
            raise ValueError(f"No chunks found for run: {run_id}")
        
        # Get LLM edit suggestions
        edit_suggestions = self._get_llm_edit_suggestions(chunks_data, instruction)
        
        # Apply edits
        updated_chunks = self._apply_edits(chunks_data, edit_suggestions)
        
        # Save to versioned folder
        final_path = self._save_versioned_chunks(run_id, version, updated_chunks, edit_suggestions, instruction_md_path)
        
        return {
            'run_id': run_id,
            'version': version,
            'instruction': instruction,
            'instruction_md': instruction_md_path,
            'edits_applied': len(edit_suggestions.get('edits', [])),
            'final_path': final_path,
            'edit_suggestions': edit_suggestions
        }
    
    def edit_document_from_file(self, run_id: str, instruction_file: str, version: str = None) -> Dict[str, Any]:
        """
        Edit document chunks based on instructions from a document file
        
        Args:
            run_id: The run ID containing the chunks to edit
            instruction_file: Path to document containing instructions (PDF, TXT, MD, DOCX)
            version: Optional version identifier (auto-generated if not provided)
            
        Returns:
            Dictionary containing edit results and updated chunks
        """
        print(f"📝 Editing document for run: {run_id}")
        print(f"📄 Instruction file: {instruction_file}")
        
        # Get or create version
        if not version:
            version = self._get_next_version(run_id)
        
        print(f"🔢 Version: {version}")
        
        # Process instruction document
        instruction_content = self._process_instruction_document(instruction_file)
        
        # Save instruction as markdown in run folder
        instruction_md_path = self._save_instruction_markdown(run_id, instruction_content, instruction_file, version)
        
        # Load chunks (from previous version if exists)
        chunks_data = self._load_chunks_for_version(run_id, version)
        if not chunks_data:
            raise ValueError(f"No chunks found for run: {run_id}")
        
        # Get LLM edit suggestions using the processed instruction
        edit_suggestions = self._get_llm_edit_suggestions(chunks_data, instruction_content)
        
        # Apply edits
        updated_chunks = self._apply_edits(chunks_data, edit_suggestions)
        
        # Save to versioned folder
        final_path = self._save_versioned_chunks(run_id, version, updated_chunks, edit_suggestions, instruction_md_path)
        
        return {
            'run_id': run_id,
            'version': version,
            'instruction_file': instruction_file,
            'instruction_md': instruction_md_path,
            'edits_applied': len(edit_suggestions.get('edits', [])),
            'final_path': final_path,
            'edit_suggestions': edit_suggestions
        }
    
    def _load_chunks(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Load chunks from run directory"""
        run_path = self.runs_dir / run_id / "chunks"
        chunks_file = run_path / "chunks.json"
        stripped_file = run_path / "chunks_stripped.json"
        
        if not chunks_file.exists():
            print(f"❌ Chunks file not found: {chunks_file}")
            return None
        
        with open(chunks_file, 'r', encoding='utf-8') as f:
            chunks_data = json.load(f)
        
        with open(stripped_file, 'r', encoding='utf-8') as f:
            stripped_data = json.load(f)
        
        return {
            'full_chunks': chunks_data,
            'stripped_chunks': stripped_data
        }
    
    def _get_llm_edit_suggestions(self, chunks_data: Dict[str, Any], instruction: str) -> Dict[str, Any]:
        """Get edit suggestions from LLM"""
        stripped_chunks = chunks_data['stripped_chunks']['chunks']
        
        # Create context for LLM
        context = self._create_edit_context(stripped_chunks)
        
        # Create prompt
        prompt = self._create_edit_prompt(context, instruction)
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4",
                messages=[
                    {
                        "role": "system", 
                        "content": "You are an expert legal document editor specializing in template documents. You understand that legal templates contain placeholders in [brackets] like [Date], [Amount], [Company Name] that represent variables to be filled in later. When editing content, you should replace these placeholders with actual values when the user requests specific changes, but preserve the template structure for other placeholders. You can edit, delete, or add chunks to legal documents while maintaining proper legal document structure."
                    },
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=4000
            )
            
            llm_response = response.choices[0].message.content
            return self._parse_edit_response(llm_response)
            
        except Exception as e:
            print(f"❌ LLM edit suggestions failed: {str(e)}")
            return {'edits': [], 'summary': 'Failed to process instruction'}
    
    def _create_edit_context(self, chunks: List[Dict[str, Any]]) -> str:
        """Create context string from chunks for LLM"""
        context_parts = []
        
        for i, chunk in enumerate(chunks):
            context_parts.append(f"Chunk {i+1}:")
            context_parts.append(f"  ID: {chunk['id']}")
            context_parts.append(f"  Type: {chunk['chunk_type']}")
            context_parts.append(f"  Content: {chunk['content'][:200]}{'...' if len(chunk['content']) > 200 else ''}")
            context_parts.append("")
        
        return "\n".join(context_parts)
    
    def _create_edit_prompt(self, context: str, instruction: str) -> str:
        """Create prompt for LLM edit suggestions"""
        return f"""
You are editing a legal document template. Based on the user's instruction, identify which chunks need to be modified.

IMPORTANT: This document contains placeholders in [brackets] like [Date], [Amount], [Company Name], etc. 
These represent variables that will be filled in later. When editing:

Available actions:
- "edit": Modify existing content (replace relevant placeholders with actual values when user specifies)
- "delete": Remove entire chunk
- "add": Create new chunk (use ID format like chunk_0003a, chunk_0003b for positioning)

Common placeholders in legal templates:
[Date], [Amount], [Company Name], [Address], [City], [State], [ZIP Code], [Country], 
[Interest Rate], [Loan Amount], [Disbursement Date], [Payment Method], [Number], 
[Instalment Amount], [First Payment Date], [Day], [Late Fee Amount], [Late Fee Percentage], 
[Purpose of the Loan], [Jurisdiction], [Threshold Amount], [Name], [Title]

Document chunks:
{context}

User instruction: {instruction}

Instructions:
1. Analyze the instruction and identify relevant chunks
2. For "edit" actions: 
   - If user specifies a value (e.g., "change interest rate to 7%"), replace [Interest Rate]% with 7%
   - If user specifies a company name, replace [Company Name] with the actual name
   - If user specifies an amount, replace [Amount] with the actual amount
   - Preserve other placeholders that weren't specifically mentioned
3. For "add" actions: Use appropriate placeholders for new content that follows template conventions
4. For "delete" actions: Remove entire chunk
5. Determine logical position and use appropriate ID (e.g., chunk_0003a to insert after chunk_0003)
6. Preserve legal document structure and terminology
7. Maintain proper chunk types
8. Provide clear reasoning for each edit

Examples of placeholder handling:
- User: "Change interest rate to 7%" → Replace "[Interest Rate]%" with "7%"
- User: "Change company name to ABC Corp" → Replace "[Company Name]" with "ABC Corp"
- User: "Set loan amount to $50,000" → Replace "[Loan Amount]" with "$50,000"
- User: "Add late payment clause" → Create new clause with placeholders like "[Late Fee Amount]"

Respond with JSON in this format:
{{
  "edits": [
    {{
      "action": "edit|delete|add",
      "chunk_id": "chunk_0004",
      "old_content": "original content or null for add",
      "new_content": "new content or null for delete", 
      "chunk_type": "clause|header|paragraph|etc",
      "reasoning": "explanation of the change"
    }}
  ],
  "summary": "Brief summary of all changes made"
}}

Respond with valid JSON only:
"""
    
    def _parse_edit_response(self, response: str) -> Dict[str, Any]:
        """Parse LLM response into edit suggestions"""
        try:
            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                raise ValueError("No JSON object found in response")
            
            json_str = response[json_start:json_end]
            edit_data = json.loads(json_str)
            
            if 'edits' not in edit_data:
                raise ValueError("No 'edits' key found in response")
            
            return edit_data
            
        except Exception as e:
            print(f"❌ Failed to parse edit response: {str(e)}")
            print(f"Response: {response[:200]}...")
            return {'edits': [], 'summary': 'Failed to parse response'}
    
    def _apply_edits(self, chunks_data: Dict[str, Any], edit_suggestions: Dict[str, Any]) -> Dict[str, Any]:
        """Apply edits to chunks data"""
        full_chunks = chunks_data['full_chunks']['chunks'].copy()
        stripped_chunks = chunks_data['stripped_chunks']['chunks'].copy()
        
        edits = edit_suggestions.get('edits', [])
        applied_edits = []
        
        for edit in edits:
            action = edit.get('action')
            chunk_id = edit.get('chunk_id')
            
            if action == 'edit':
                success = self._apply_edit_action(full_chunks, stripped_chunks, edit)
                if success:
                    applied_edits.append(edit)
                    
            elif action == 'delete':
                success = self._apply_delete_action(full_chunks, stripped_chunks, chunk_id)
                if success:
                    applied_edits.append(edit)
                    
            elif action == 'add':
                success = self._apply_add_action(full_chunks, stripped_chunks, edit)
                if success:
                    applied_edits.append(edit)
        
        # Sort chunks by ID to maintain logical order
        full_chunks.sort(key=lambda x: self._chunk_id_sort_key(x['id']))
        stripped_chunks.sort(key=lambda x: self._chunk_id_sort_key(x['id']))
        
        # Update metadata
        chunks_data['full_chunks']['chunks'] = full_chunks
        chunks_data['stripped_chunks']['chunks'] = stripped_chunks
        chunks_data['full_chunks']['metadata']['edited_at'] = datetime.now().isoformat()
        chunks_data['full_chunks']['metadata']['edits_applied'] = len(applied_edits)
        chunks_data['stripped_chunks']['metadata']['edited_at'] = datetime.now().isoformat()
        chunks_data['stripped_chunks']['metadata']['edits_applied'] = len(applied_edits)
        
        return chunks_data
    
    def _chunk_id_sort_key(self, chunk_id: str) -> Tuple[str, int, str]:
        """Create sort key for chunk IDs to handle chunk_0003a, chunk_0003b format"""
        # Extract base ID and suffix
        match = re.match(r'chunk_(\d+)([a-z]*)', chunk_id)
        if match:
            base_num = int(match.group(1))
            suffix = match.group(2) or ''
            return (base_num, len(suffix), suffix)
        return (999999, 0, '')  # Fallback for unexpected formats
    
    def _apply_edit_action(self, full_chunks: List[Dict], stripped_chunks: List[Dict], edit: Dict) -> bool:
        """Apply edit action to chunks"""
        chunk_id = edit.get('chunk_id')
        new_content = edit.get('new_content')
        new_chunk_type = edit.get('chunk_type')
        
        # Find and update full chunk
        for chunk in full_chunks:
            if chunk['id'] == chunk_id:
                chunk['content'] = new_content
                if new_chunk_type:
                    chunk['chunk_type'] = new_chunk_type
                chunk['metadata']['edited'] = True
                chunk['metadata']['edited_at'] = datetime.now().isoformat()
                break
        else:
            print(f"⚠️ Chunk not found for edit: {chunk_id}")
            return False
        
        # Find and update stripped chunk
        for chunk in stripped_chunks:
            if chunk['id'] == chunk_id:
                chunk['content'] = new_content
                if new_chunk_type:
                    chunk['chunk_type'] = new_chunk_type
                break
        else:
            print(f"⚠️ Stripped chunk not found for edit: {chunk_id}")
            return False
        
        print(f"✅ Edited chunk: {chunk_id}")
        return True
    
    def _apply_delete_action(self, full_chunks: List[Dict], stripped_chunks: List[Dict], chunk_id: str) -> bool:
        """Apply delete action to chunks"""
        # Remove from full chunks
        full_chunks[:] = [chunk for chunk in full_chunks if chunk['id'] != chunk_id]
        
        # Remove from stripped chunks
        stripped_chunks[:] = [chunk for chunk in stripped_chunks if chunk['id'] != chunk_id]
        
        print(f"✅ Deleted chunk: {chunk_id}")
        return True
    
    def _apply_add_action(self, full_chunks: List[Dict], stripped_chunks: List[Dict], edit: Dict) -> bool:
        """Apply add action to chunks"""
        chunk_id = edit.get('chunk_id')
        new_content = edit.get('new_content')
        chunk_type = edit.get('chunk_type', 'paragraph')
        
        # Create new full chunk
        new_full_chunk = {
            'id': chunk_id,
            'content': new_content,
            'chunk_type': chunk_type,
            'page_number': 0,  # Default page
            'position': {'x': 0, 'y': 0, 'width': 0, 'height': 0},
            'formatting': {'avg_font_size': 10, 'is_bold': False, 'is_italic': False, 'font_families': []},
            'hierarchy_level': 3,
            'parent_id': None,
            'children_ids': [],
            'metadata': {
                'llm_generated': True,
                'added_by_editor': True,
                'added_at': datetime.now().isoformat(),
                'content_length': len(new_content),
                'word_count': len(new_content.split())
            }
        }
        
        # Create new stripped chunk
        new_stripped_chunk = {
            'id': chunk_id,
            'content': new_content,
            'chunk_type': chunk_type
        }
        
        # Add to chunks
        full_chunks.append(new_full_chunk)
        stripped_chunks.append(new_stripped_chunk)
        
        print(f"✅ Added chunk: {chunk_id}")
        return True
    
    def _save_final_chunks(self, run_id: str, updated_chunks: Dict[str, Any], edit_suggestions: Dict[str, Any], instruction_md_path: str = None) -> str:
        """Save updated chunks to final folder"""
        # Create final directory
        final_dir = self.runs_dir / run_id / "final"
        final_dir.mkdir(exist_ok=True)
        
        # Save full chunks
        full_chunks_file = final_dir / "final_chunks.json"
        with open(full_chunks_file, 'w', encoding='utf-8') as f:
            json.dump(updated_chunks['full_chunks'], f, indent=2, ensure_ascii=False)
        
        # Save stripped chunks
        stripped_chunks_file = final_dir / "final_chunks_stripped.json"
        with open(stripped_chunks_file, 'w', encoding='utf-8') as f:
            json.dump(updated_chunks['stripped_chunks'], f, indent=2, ensure_ascii=False)
        
        # Save edit log
        edit_log = {
            'run_id': run_id,
            'timestamp': datetime.now().isoformat(),
            'edit_suggestions': edit_suggestions,
            'files_created': {
                'full_chunks': str(full_chunks_file),
                'stripped_chunks': str(stripped_chunks_file)
            }
        }
        
        # Add instruction markdown path if provided
        if instruction_md_path:
            edit_log['instruction_md'] = instruction_md_path
        
        edit_log_file = final_dir / "edit_log.json"
        with open(edit_log_file, 'w', encoding='utf-8') as f:
            json.dump(edit_log, f, indent=2, ensure_ascii=False)
        
        print(f"📁 Final chunks saved to: {final_dir}")
        return str(final_dir)
    
    def _process_instruction_document(self, instruction_file: str) -> str:
        """Process instruction document and extract text content"""
        file_path = Path(instruction_file)
        
        if not file_path.exists():
            raise FileNotFoundError(f"Instruction file not found: {instruction_file}")
        
        file_extension = file_path.suffix.lower()
        
        try:
            if file_extension == '.pdf':
                return self._extract_text_from_pdf(instruction_file)
            elif file_extension in ['.txt', '.md']:
                return self._extract_text_from_text_file(instruction_file)
            elif file_extension == '.docx':
                return self._extract_text_from_docx(instruction_file)
            else:
                raise ValueError(f"Unsupported file format: {file_extension}")
                
        except Exception as e:
            raise ValueError(f"Failed to process instruction document: {str(e)}")
    
    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF instruction document"""
        doc = fitz.open(pdf_path)
        text_parts = []
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            page_text = page.get_text()
            if page_text.strip():
                text_parts.append(f"Page {page_num + 1}:\n{page_text}")
        
        doc.close()
        return "\n\n".join(text_parts)
    
    def _extract_text_from_text_file(self, file_path: str) -> str:
        """Extract text from text/markdown instruction document"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    def _extract_text_from_docx(self, docx_path: str) -> str:
        """Extract text from Word document instruction"""
        doc = Document(docx_path)
        text_parts = []
        
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)
        
        return '\n'.join(text_parts)
    
    def _save_instruction_markdown(self, run_id: str, instruction_content: str, original_file: str, version: str = None) -> str:
        """Save instruction content as markdown file in run folder"""
        run_path = self.runs_dir / run_id
        run_path.mkdir(exist_ok=True)
        
        # Create instructions directory
        instructions_dir = run_path / "instructions"
        instructions_dir.mkdir(exist_ok=True)
        
        # Generate markdown filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_name = Path(original_file).stem
        version_suffix = f"_v{version[1:]}" if version else ""
        md_filename = f"instruction_{timestamp}{version_suffix}_{original_name}.md"
        md_path = instructions_dir / md_filename
        
        # Create markdown content
        md_content = f"""# Document Editing Instructions

**Source File:** {original_file}
**Generated:** {datetime.now().isoformat()}
**Run ID:** {run_id}
**Version:** {version or 'N/A'}

## Instructions

{instruction_content}

---

*This file was automatically generated from the instruction document and used to edit the document chunks.*
"""
        
        # Save markdown file
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(md_content)
        
        print(f"📄 Instruction saved as markdown: {md_path}")
        return str(md_path)
    
    def _save_text_instruction_markdown(self, run_id: str, instruction: str, version: str = None) -> str:
        """Save text instruction as markdown file in run folder"""
        run_path = self.runs_dir / run_id
        run_path.mkdir(exist_ok=True)
        
        # Create instructions directory
        instructions_dir = run_path / "instructions"
        instructions_dir.mkdir(exist_ok=True)
        
        # Generate markdown filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        version_suffix = f"_v{version[1:]}" if version else ""
        md_filename = f"instruction_{timestamp}{version_suffix}_text.md"
        md_path = instructions_dir / md_filename
        
        # Create markdown content
        md_content = f"""# Document Editing Instructions

**Source:** Text Instruction
**Generated:** {datetime.now().isoformat()}
**Run ID:** {run_id}
**Version:** {version or 'N/A'}

## Instruction

{instruction}

---

*This file was automatically generated from the text instruction and used to edit the document chunks.*
"""
        
        # Save markdown file
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(md_content)
        
        print(f"📄 Text instruction saved as markdown: {md_path}")
        return str(md_path)
    
    def _get_next_version(self, run_id: str) -> str:
        """Get the next version number for a run"""
        run_path = self.runs_dir / run_id
        versions_dir = run_path / "versions"
        
        if not versions_dir.exists():
            return "v1"
        
        # Find existing versions
        existing_versions = []
        for item in versions_dir.iterdir():
            if item.is_dir() and item.name.startswith('v'):
                try:
                    version_num = int(item.name[1:])  # Extract number from v1, v2, etc.
                    existing_versions.append(version_num)
                except ValueError:
                    continue
        
        if not existing_versions:
            return "v1"
        
        next_version_num = max(existing_versions) + 1
        return f"v{next_version_num}"
    
    def _load_chunks_for_version(self, run_id: str, version: str) -> Optional[Dict[str, Any]]:
        """Load chunks for a specific version (or original if v1)"""
        run_path = self.runs_dir / run_id
        
        if version == "v1":
            # Load original chunks
            return self._load_chunks(run_id)
        
        # Load from previous version
        prev_version = self._get_previous_version(version)
        if prev_version:
            prev_version_path = run_path / "versions" / prev_version
            chunks_file = prev_version_path / "chunks.json"
            stripped_file = prev_version_path / "chunks_stripped.json"
        else:
            # Fallback to original chunks
            return self._load_chunks(run_id)
        
        if not chunks_file.exists() or not stripped_file.exists():
            # Fallback to original chunks
            return self._load_chunks(run_id)
        
        try:
            with open(chunks_file, 'r', encoding='utf-8') as f:
                full_chunks = json.load(f)
            
            with open(stripped_file, 'r', encoding='utf-8') as f:
                stripped_chunks = json.load(f)
            
            return {
                'full_chunks': full_chunks,
                'stripped_chunks': stripped_chunks
            }
        except Exception as e:
            print(f"⚠️ Failed to load version {prev_version}, using original chunks: {str(e)}")
            return self._load_chunks(run_id)
    
    def _get_previous_version(self, version: str) -> Optional[str]:
        """Get the previous version number"""
        try:
            version_num = int(version[1:])  # Extract number from v1, v2, etc.
            if version_num <= 1:
                return None
            return f"v{version_num - 1}"
        except ValueError:
            return None
    
    def _save_versioned_chunks(self, run_id: str, version: str, updated_chunks: Dict[str, Any], 
                              edit_suggestions: Dict[str, Any], instruction_md_path: str = None) -> str:
        """Save updated chunks to versioned folder"""
        run_path = self.runs_dir / run_id
        
        # Create version directory
        version_dir = run_path / "versions" / version
        version_dir.mkdir(parents=True, exist_ok=True)
        
        # Save full chunks
        full_chunks_file = version_dir / "chunks.json"
        with open(full_chunks_file, 'w', encoding='utf-8') as f:
            json.dump(updated_chunks['full_chunks'], f, indent=2, ensure_ascii=False)
        
        # Save stripped chunks
        stripped_chunks_file = version_dir / "chunks_stripped.json"
        with open(stripped_chunks_file, 'w', encoding='utf-8') as f:
            json.dump(updated_chunks['stripped_chunks'], f, indent=2, ensure_ascii=False)
        
        # Save version metadata
        version_metadata = {
            'version': version,
            'run_id': run_id,
            'timestamp': datetime.now().isoformat(),
            'edits_applied': len(edit_suggestions.get('edits', [])),
            'edit_suggestions': edit_suggestions,
            'files_created': {
                'full_chunks': str(full_chunks_file),
                'stripped_chunks': str(stripped_chunks_file)
            }
        }
        
        # Add instruction markdown path if provided
        if instruction_md_path:
            version_metadata['instruction_md'] = instruction_md_path
        
        # Add previous version info
        prev_version = self._get_previous_version(version)
        if prev_version:
            version_metadata['previous_version'] = prev_version
        
        version_metadata_file = version_dir / "version_metadata.json"
        with open(version_metadata_file, 'w', encoding='utf-8') as f:
            json.dump(version_metadata, f, indent=2, ensure_ascii=False)
        
        # Update latest version file (Windows-compatible)
        latest_file = run_path / "latest.txt"
        with open(latest_file, 'w', encoding='utf-8') as f:
            f.write(version)
        
        print(f"📁 Version {version} saved to: {version_dir}")
        return str(version_dir)
    
    def list_versions(self, run_id: str) -> List[Dict[str, Any]]:
        """List all versions for a run"""
        run_path = self.runs_dir / run_id
        versions_dir = run_path / "versions"
        
        if not versions_dir.exists():
            return []
        
        versions = []
        for version_dir in versions_dir.iterdir():
            if version_dir.is_dir() and version_dir.name.startswith('v'):
                metadata_file = version_dir / "version_metadata.json"
                if metadata_file.exists():
                    try:
                        with open(metadata_file, 'r', encoding='utf-8') as f:
                            metadata = json.load(f)
                        versions.append(metadata)
                    except Exception as e:
                        print(f"⚠️ Failed to load metadata for {version_dir.name}: {str(e)}")
        
        # Sort by version number
        versions.sort(key=lambda x: int(x['version'][1:]) if x['version'].startswith('v') else 0)
        return versions
    
    def get_latest_version(self, run_id: str) -> Optional[str]:
        """Get the latest version for a run"""
        run_path = self.runs_dir / run_id
        latest_file = run_path / "latest.txt"
        
        if latest_file.exists():
            try:
                with open(latest_file, 'r', encoding='utf-8') as f:
                    return f.read().strip()
            except Exception:
                pass
        
        # Fallback: find latest version from versions directory
        versions = self.list_versions(run_id)
        if versions:
            return versions[-1]['version']
        
        return None


def main():
    """Main function for command-line usage"""
    parser = argparse.ArgumentParser(description='Edit document chunks using LLM with versioning')
    parser.add_argument('run_id', help='Run ID containing chunks to edit')
    parser.add_argument('instruction', nargs='?', help='Natural language instruction for editing')
    parser.add_argument('--file', '-f', help='Path to instruction document (PDF, TXT, MD, DOCX)')
    parser.add_argument('--version', '-v', help='Version identifier (auto-generated if not provided)')
    parser.add_argument('--list-runs', '-l', action='store_true', help='List available runs')
    parser.add_argument('--list-versions', action='store_true', help='List all versions for the run')
    
    args = parser.parse_args()
    
    if args.list_runs:
        # List available runs
        runs_dir = Path("runs")
        if runs_dir.exists():
            runs = [d.name for d in runs_dir.iterdir() if d.is_dir()]
            print("Available runs:")
            for run in sorted(runs):
                print(f"  - {run}")
        return
    
    # Initialize editor
    editor = DocumentEditor()
    
    # Handle list versions command
    if args.list_versions:
        versions = editor.list_versions(args.run_id)
        if not versions:
            print(f"No versions found for run: {args.run_id}")
            return
        
        print(f"\n📋 Versions for run: {args.run_id}")
        print("-" * 60)
        for version in versions:
            print(f"Version: {version['version']}")
            print(f"  Timestamp: {version['timestamp']}")
            print(f"  Edits Applied: {version['edits_applied']}")
            if 'previous_version' in version:
                print(f"  Previous: {version['previous_version']}")
            print()
        return
    
    # Validate arguments
    if not args.instruction and not args.file:
        print("❌ Error: Either provide an instruction or use --file for instruction document")
        return
    
    if args.instruction and args.file:
        print("❌ Error: Provide either instruction text or instruction file, not both")
        return
    
    try:
        if args.file:
            # Edit document from file
            result = editor.edit_document_from_file(args.run_id, args.file, args.version)
            
            print(f"\n✅ Document editing complete!")
            print(f"🔢 Version: {result['version']}")
            print(f"📄 Instruction file: {result['instruction_file']}")
            print(f"📄 Instruction MD: {result['instruction_md']}")
            print(f"📊 Edits applied: {result['edits_applied']}")
            print(f"📁 Final folder: {result['final_path']}")
            
        else:
            # Edit document from text instruction
            result = editor.edit_document(args.run_id, args.instruction, args.version)
            
            print(f"\n✅ Document editing complete!")
            print(f"🔢 Version: {result['version']}")
            print(f"📄 Instruction MD: {result['instruction_md']}")
            print(f"📊 Edits applied: {result['edits_applied']}")
            print(f"📁 Final folder: {result['final_path']}")
        
        if result['edit_suggestions'].get('summary'):
            print(f"📝 Summary: {result['edit_suggestions']['summary']}")
        
        # Show next steps
        print(f"\n💡 Next steps:")
        print(f"   • Continue editing: python document_editor.py {args.run_id} --instruction 'your next instruction'")
        print(f"   • List versions: python document_editor.py {args.run_id} --list-versions")
        print(f"   • Edit specific version: python document_editor.py {args.run_id} --instruction 'instruction' --version v2")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


if __name__ == "__main__":
    main()
