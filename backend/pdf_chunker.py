#!/usr/bin/env python3
"""
PDF Template Chunker - Intelligent PDF Processing for Agreement Templates

This script processes PDF templates (loan/rental agreements) and breaks them into
meaningful chunks while preserving formatting and creating hierarchical indexes.

Features:
- Preserves original formatting (fonts, spacing, tables, headers)
- Creates logical chunks based on content structure
- Generates position-based and hierarchical indexing
- Maintains ordering and relationships between chunks
- Foundation for LLM-based content editing

Usage:
    python pdf_chunker.py <pdf_file_path>

Requirements:
    pip install PyMuPDF pillow python-docx reportlab
"""

import fitz  # PyMuPDF
import json
import argparse
import os
import time
from typing import List, Dict, Any, Tuple, Optional
from dataclasses import dataclass, asdict
from pathlib import Path
import re
from run_manager import RunManager
import openai
from config import OPENAI_API_KEY


@dataclass
class Chunk:
    """Represents a chunk of content from the PDF"""
    id: str
    content: str
    chunk_type: str  # 'header', 'paragraph', 'table', 'list', 'signature_block', 'date', 'amount'
    page_number: int
    position: Dict[str, float]  # x, y, width, height
    formatting: Dict[str, Any]  # font info, size, style
    hierarchy_level: int  # 0=title, 1=section, 2=subsection, etc.
    parent_id: Optional[str] = None
    children_ids: List[str] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.children_ids is None:
            self.children_ids = []
        if self.metadata is None:
            self.metadata = {}


@dataclass
class DocumentStructure:
    """Represents the complete document structure"""
    document_id: str
    total_pages: int
    chunks: List[Chunk]
    hierarchy_tree: Dict[str, Any]
    metadata: Dict[str, Any]


class PDFChunker:
    """Main class for processing PDF documents into meaningful chunks using LLM"""
    
    def __init__(self):
        self.chunk_counter = 0
        self.client = openai.OpenAI(api_key=OPENAI_API_KEY)
        self.chunk_types = {
            'header': 'Document titles, section headers, and subsection titles',
            'paragraph': 'Complete paragraphs with full sentences and thoughts',
            'table': 'Tabular data, lists of items, or structured information',
            'list': 'Bulleted or numbered lists',
            'signature_block': 'Signature sections, authorization blocks, or witness areas',
            'date': 'Date information, deadlines, or time-related content',
            'amount': 'Monetary amounts, financial figures, or numerical values',
            'clause': 'Legal clauses, terms, or conditions',
            'definition': 'Definitions, explanations, or clarifications',
            'contact_info': 'Contact information, addresses, or identification details'
        }
        
    def process_pdf(self, pdf_path: str) -> DocumentStructure:
        """
        Main method to process a PDF file into chunks
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            DocumentStructure containing all chunks and metadata
        """
        print(f"Processing PDF: {pdf_path}")
        
        # Open PDF document
        doc = fitz.open(pdf_path)
        document_id = Path(pdf_path).stem
        
        chunks = []
        all_blocks = []
        
        # Extract content from each page
        for page_num in range(len(doc)):
            print(f"Processing page {page_num + 1}/{len(doc)}")
            page = doc[page_num]
            
            # Get text blocks with formatting
            blocks = self._extract_page_blocks(page, page_num)
            all_blocks.extend(blocks)
        
        # Process blocks into chunks
        chunks = self._create_chunks_from_blocks(all_blocks)
        
        # Build hierarchy
        hierarchy_tree = self._build_hierarchy_tree(chunks)
        
        # Create document structure
        document_structure = DocumentStructure(
            document_id=document_id,
            total_pages=len(doc),
            chunks=chunks,
            hierarchy_tree=hierarchy_tree,
            metadata={
                'source_file': pdf_path,
                'total_chunks': len(chunks),
                'processing_timestamp': str(__import__('datetime').datetime.now())
            }
        )
        
        doc.close()
        return document_structure
    
    def _extract_page_blocks(self, page, page_num: int) -> List[Dict]:
        """Extract text blocks from a page with formatting information"""
        blocks = []
        
        # Get text blocks
        text_dict = page.get_text("dict")
        
        for block in text_dict["blocks"]:
            if "lines" in block:  # Text block
                block_info = {
                    'page': page_num,
                    'bbox': block['bbox'],  # (x0, y0, x1, y1)
                    'type': 'text',
                    'lines': []
                }
                
                for line in block["lines"]:
                    line_info = {
                        'bbox': line['bbox'],
                        'spans': []
                    }
                    
                    for span in line["spans"]:
                        span_info = {
                            'text': span['text'],
                            'bbox': span['bbox'],
                            'font': span['font'],
                            'size': span['size'],
                            'flags': span['flags'],  # bold, italic, etc.
                            'color': span['color']
                        }
                        line_info['spans'].append(span_info)
                    
                    block_info['lines'].append(line_info)
                
                blocks.append(block_info)
            
            elif "image" in block:  # Image block
                block_info = {
                    'page': page_num,
                    'bbox': block['bbox'],
                    'type': 'image',
                    'image_data': block['image']
                }
                blocks.append(block_info)
        
        return blocks
    
    def _create_chunks_from_blocks(self, blocks: List[Dict]) -> List[Chunk]:
        """Convert blocks into meaningful chunks using LLM-based semantic analysis"""
        chunks = []
        
        # Group blocks by page
        pages = {}
        for block in blocks:
            if block['type'] != 'text':
                continue
                
            page_num = block['page']
            if page_num not in pages:
                pages[page_num] = []
            pages[page_num].append(block)
        
        # Process each page with LLM
        for page_num, page_blocks in pages.items():
            print(f"Processing page {page_num + 1} with LLM...")
            
            # Sort blocks by vertical position
            page_blocks.sort(key=lambda b: b['bbox'][1])
            
            # Extract text content from all blocks on this page
            page_text = self._extract_page_text(page_blocks)
            
            if not page_text.strip():
                continue
            
            # Use LLM to create meaningful chunks
            llm_chunks = self._llm_chunk_page_text(page_text, page_blocks, page_num)
            chunks.extend(llm_chunks)
        
        # Post-process to establish parent-child relationships
        chunks = self._establish_hierarchy_relationships(chunks)
        
        return chunks
    
    def _extract_page_text(self, page_blocks: List[Dict]) -> str:
        """Extract all text content from page blocks"""
        texts = []
        for block in page_blocks:
            block_text = self._extract_text_from_block(block)
            if block_text.strip():
                texts.append(block_text.strip())
        return '\n'.join(texts)
    
    def _llm_chunk_page_text(self, page_text: str, page_blocks: List[Dict], page_num: int) -> List[Chunk]:
        """Use LLM to create meaningful chunks from page text"""
        try:
            # Create prompt for LLM
            prompt = self._create_chunking_prompt(page_text)
            
            # Call OpenAI API
            response = self.client.chat.completions.create(
                model="gpt-4.1",
                messages=[
                    {"role": "system", "content": "You are an expert at analyzing legal documents and creating meaningful semantic chunks. You understand document structure, legal terminology, and can identify different types of content."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=10000
            )
            
            # Parse LLM response
            llm_response = response.choices[0].message.content
            chunks_data = self._parse_llm_chunks_response(llm_response)
            
            # Convert to Chunk objects
            chunks = []
            for chunk_data in chunks_data:
                chunk = self._create_chunk_from_llm_data(chunk_data, page_blocks, page_num)
                if chunk:
                    chunks.append(chunk)
            
            return chunks
            
        except Exception as e:
            print(f"LLM chunking failed for page {page_num + 1}: {str(e)}")
            # Fallback to simple chunking
            return self._fallback_chunking(page_text, page_blocks, page_num)
    
    def _create_chunking_prompt(self, page_text: str) -> str:
        """Create a prompt for LLM to chunk the page text"""
        chunk_types_desc = "\n".join([f"- {k}: {v}" for k, v in self.chunk_types.items()])
        
        prompt = f"""
Analyze the following text from a legal document page and break it into meaningful semantic chunks.

Available chunk types:
{chunk_types_desc}

Instructions:
1. Create meaningful chunks that represent complete thoughts, sections, or logical units
2. Each chunk should be self-contained and make sense on its own
3. Preserve the original text exactly - do not modify or summarize
4. Group related sentences and paragraphs together
5. Identify the most appropriate chunk type for each chunk
6. Maintain the original order of content

Text to analyze:
---
{page_text}
---

Please respond with a JSON array where each element has:
- "content": the exact text content of the chunk
- "chunk_type": one of the available chunk types
- "reasoning": brief explanation of why this is a meaningful chunk

Example format:
[
  {{
    "content": "BUSINESS LOAN AGREEMENT\\n\\nThis Business Loan Agreement (\"Agreement\") is made and entered into...",
    "chunk_type": "header",
    "reasoning": "Document title and introductory statement"
  }},
  {{
    "content": "1. LOAN AMOUNT\\n\\nThe Lender agrees to lend to the Borrower the principal amount of $[Amount]...",
    "chunk_type": "clause",
    "reasoning": "Complete loan amount clause with terms"
  }}
]

Respond with valid JSON only:
"""
        return prompt
    
    def _parse_llm_chunks_response(self, response: str) -> List[Dict[str, Any]]:
        """Parse the LLM response into chunk data"""
        try:
            # Extract JSON from response
            json_start = response.find('[')
            json_end = response.rfind(']') + 1
            
            if json_start == -1 or json_end == 0:
                raise ValueError("No JSON array found in response")
            
            json_str = response[json_start:json_end]
            chunks_data = json.loads(json_str)
            
            if not isinstance(chunks_data, list):
                raise ValueError("Response is not a JSON array")
            
            return chunks_data
            
        except Exception as e:
            print(f"Failed to parse LLM response: {str(e)}")
            print(f"Response: {response[:200]}...")
            return []
    
    def _create_chunk_from_llm_data(self, chunk_data: Dict[str, Any], page_blocks: List[Dict], page_num: int) -> Optional[Chunk]:
        """Create a Chunk object from LLM chunk data"""
        try:
            content = chunk_data.get('content', '').strip()
            chunk_type = chunk_data.get('chunk_type', 'paragraph')
            reasoning = chunk_data.get('reasoning', '')
            
            if not content:
                return None
            
            # Find the best matching block for positioning
            best_block = self._find_best_matching_block(content, page_blocks)
            
            if best_block:
                position = {
                    'x': best_block['bbox'][0],
                    'y': best_block['bbox'][1],
                    'width': best_block['bbox'][2] - best_block['bbox'][0],
                    'height': best_block['bbox'][3] - best_block['bbox'][1]
                }
                formatting = self._extract_formatting_info(best_block)
            else:
                # Fallback positioning
                position = {'x': 0, 'y': 0, 'width': 0, 'height': 0}
                formatting = {'avg_font_size': 10, 'is_bold': False, 'is_italic': False, 'font_families': []}
            
            # Create chunk
            chunk_id = f"chunk_{self.chunk_counter:04d}"
            self.chunk_counter += 1
            
            chunk = Chunk(
                id=chunk_id,
                content=content,
                chunk_type=chunk_type,
                page_number=page_num,
                position=position,
                formatting=formatting,
                hierarchy_level=self._determine_hierarchy_level(content, formatting),
                metadata={
                    'llm_generated': True,
                    'llm_reasoning': reasoning,
                    'content_length': len(content),
                    'word_count': len(content.split())
                }
            )
            
            return chunk
            
        except Exception as e:
            print(f"Failed to create chunk from LLM data: {str(e)}")
            return None
    
    def _find_best_matching_block(self, content: str, page_blocks: List[Dict]) -> Optional[Dict]:
        """Find the best matching block for positioning based on content overlap"""
        if not page_blocks:
            return None
        
        content_words = set(content.lower().split())
        best_block = None
        best_score = 0
        
        for block in page_blocks:
            block_text = self._extract_text_from_block(block)
            block_words = set(block_text.lower().split())
            
            # Calculate overlap score
            overlap = len(content_words.intersection(block_words))
            total_words = len(content_words.union(block_words))
            
            if total_words > 0:
                score = overlap / total_words
                if score > best_score:
                    best_score = score
                    best_block = block
        
        return best_block if best_score > 0.1 else page_blocks[0]  # Fallback to first block
    
    def _fallback_chunking(self, page_text: str, page_blocks: List[Dict], page_num: int) -> List[Chunk]:
        """Fallback chunking when LLM fails"""
        chunks = []
        
        # Simple paragraph-based chunking
        paragraphs = page_text.split('\n\n')
        
        for i, paragraph in enumerate(paragraphs):
            if not paragraph.strip():
                continue
            
            chunk_id = f"chunk_{self.chunk_counter:04d}"
            self.chunk_counter += 1
            
            # Simple chunk type detection
            chunk_type = 'paragraph'
            if len(paragraph.split()) < 10:
                chunk_type = 'header'
            elif any(word in paragraph.lower() for word in ['signature', 'signed', 'witness']):
                chunk_type = 'signature_block'
            
            # Use first block for positioning
            best_block = page_blocks[0] if page_blocks else None
            
            chunk = Chunk(
                id=chunk_id,
                content=paragraph.strip(),
                chunk_type=chunk_type,
                page_number=page_num,
                position={
                    'x': best_block['bbox'][0] if best_block else 0,
                    'y': best_block['bbox'][1] if best_block else 0,
                    'width': best_block['bbox'][2] - best_block['bbox'][0] if best_block else 0,
                    'height': best_block['bbox'][3] - best_block['bbox'][1] if best_block else 0
                },
                formatting=self._extract_formatting_info(best_block) if best_block else {},
                hierarchy_level=0,
                metadata={'fallback_chunking': True}
            )
            
            chunks.append(chunk)
        
        return chunks
    
    
    def _extract_text_from_block(self, block: Dict) -> str:
        """Extract plain text from a text block"""
        text_parts = []
        
        for line in block['lines']:
            line_text = ""
            for span in line['spans']:
                line_text += span['text']
            text_parts.append(line_text)
        
        return '\n'.join(text_parts)
    
    def _determine_chunk_type(self, text: str, block: Dict) -> str:
        """Simple chunk type detection (fallback when LLM is not used)"""
        text_lower = text.lower().strip()
        
        # Simple heuristics for fallback
        if len(text.split()) < 10 and (text.isupper() or any(word in text_lower for word in ['agreement', 'terms', 'conditions'])):
            return 'header'
        elif any(word in text_lower for word in ['signature', 'signed', 'witness', 'authorized']):
            return 'signature_block'
        elif any(word in text_lower for word in ['$', 'amount', 'dollar', 'payment', 'loan']):
            return 'amount'
        elif any(word in text_lower for word in ['date', 'january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']):
            return 'date'
        else:
            return 'paragraph'
    
    
    def _get_average_font_size(self, block: Dict) -> float:
        """Calculate average font size in a block"""
        sizes = []
        for line in block['lines']:
            for span in line['spans']:
                sizes.append(span['size'])
        
        return sum(sizes) / len(sizes) if sizes else 10
    
    def _determine_hierarchy_level(self, text: str, formatting: Dict) -> int:
        """Determine hierarchy level based on content and formatting"""
        text_lower = text.lower().strip()
        
        # Level 0: Document title
        if formatting.get('avg_font_size', 10) > 16 and len(text.split()) < 10:
            return 0
        
        # Level 1: Major sections
        if formatting.get('avg_font_size', 10) > 14 or formatting.get('is_bold', False):
            return 1
        
        # Level 2: Subsections
        if formatting.get('avg_font_size', 10) > 12:
            return 2
        
        # Level 3: Regular content
        return 3
    
    def _extract_formatting_info(self, block: Dict) -> Dict:
        """Extract formatting information from block"""
        all_sizes = []
        all_flags = []
        
        for line in block['lines']:
            for span in line['spans']:
                all_sizes.append(span['size'])
                all_flags.append(span['flags'])
        
        return {
            'avg_font_size': sum(all_sizes) / len(all_sizes) if all_sizes else 10,
            'max_font_size': max(all_sizes) if all_sizes else 10,
            'min_font_size': min(all_sizes) if all_sizes else 10,
            'is_bold': any(flags & 2**4 for flags in all_flags),
            'is_italic': any(flags & 2**1 for flags in all_flags),
            'font_families': list(set(span['font'] for line in block['lines'] for span in line['spans']))
        }
    
    def _establish_hierarchy_relationships(self, chunks: List[Chunk]) -> List[Chunk]:
        """Establish parent-child relationships between chunks"""
        # Sort chunks by page and position
        chunks.sort(key=lambda c: (c.page_number, c.position['y']))
        
        # Build hierarchy based on levels and proximity
        for i, chunk in enumerate(chunks):
            # Find potential parent (previous chunk with lower hierarchy level)
            for j in range(i-1, -1, -1):
                potential_parent = chunks[j]
                
                # Same page and parent has lower hierarchy level
                if (potential_parent.page_number == chunk.page_number and 
                    potential_parent.hierarchy_level < chunk.hierarchy_level):
                    
                    # Check if chunk is positioned below parent
                    if chunk.position['y'] > potential_parent.position['y']:
                        chunk.parent_id = potential_parent.id
                        potential_parent.children_ids.append(chunk.id)
                        break
        
        return chunks
    
    def _build_hierarchy_tree(self, chunks: List[Chunk]) -> Dict[str, Any]:
        """Build a hierarchical tree structure"""
        # Find root chunks (no parent)
        root_chunks = [c for c in chunks if c.parent_id is None]
        
        def build_subtree(chunk: Chunk) -> Dict[str, Any]:
            return {
                'id': chunk.id,
                'content': chunk.content[:100] + '...' if len(chunk.content) > 100 else chunk.content,
                'type': chunk.chunk_type,
                'level': chunk.hierarchy_level,
                'children': [build_subtree(child) for child in chunks 
                           if child.id in chunk.children_ids]
            }
        
        return {
            'roots': [build_subtree(chunk) for chunk in root_chunks],
            'total_chunks': len(chunks),
            'max_depth': max((c.hierarchy_level for c in chunks), default=0)
        }


class PDFReconstructor:
    """Class for reconstructing PDF from chunks (foundation for LLM integration)"""
    
    def __init__(self):
        self.doc = None
        self.current_page = None
    
    def reconstruct_from_chunks(self, chunks: List[Chunk], output_path: str):
        """
        Reconstruct PDF from chunks (placeholder for future LLM integration)
        This is a foundation - will be enhanced with LLM editing capabilities
        """
        print(f"Reconstructing PDF to: {output_path}")
        print("Note: This is a foundation for future LLM integration")
        print("Current chunks:")
        
        for chunk in chunks:
            print(f"  - {chunk.id}: {chunk.chunk_type} - {chunk.content[:50]}...")
        
        # TODO: Implement actual PDF reconstruction
        # This will be enhanced when we add LLM editing capabilities
        pass


def save_chunks_to_json(document_structure: DocumentStructure, output_path: str):
    """Save document structure to JSON file and create stripped version for LLM editing"""
    # Full chunks data
    data = {
        'document_id': document_structure.document_id,
        'total_pages': document_structure.total_pages,
        'chunks': [asdict(chunk) for chunk in document_structure.chunks],
        'hierarchy_tree': document_structure.hierarchy_tree,
        'metadata': document_structure.metadata
    }
    
    # Save full chunks
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    # Create stripped version for LLM editing
    stripped_path = output_path.replace('.json', '_stripped.json')
    stripped_data = create_stripped_chunks(data)
    
    with open(stripped_path, 'w', encoding='utf-8') as f:
        json.dump(stripped_data, f, indent=2, ensure_ascii=False)
    
    print(f"Full chunks saved to: {output_path}")
    print(f"Stripped chunks saved to: {stripped_path}")
    print(f"Stripped version contains only: id, content, chunk_type for LLM editing")


def create_stripped_chunks(full_chunks_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create a stripped-down version of chunks with only essential fields for LLM editing
    
    Args:
        full_chunks_data: Full chunks data with all formatting and positioning info
        
    Returns:
        Stripped chunks data with only id, content, and chunk_type
    """
    stripped_chunks = []
    
    for chunk in full_chunks_data.get('chunks', []):
        stripped_chunk = {
            'id': chunk.get('id'),
            'content': chunk.get('content'),
            'chunk_type': chunk.get('chunk_type')
        }
        stripped_chunks.append(stripped_chunk)
    
    return {
        'document_id': full_chunks_data.get('document_id'),
        'total_chunks': len(stripped_chunks),
        'chunks': stripped_chunks,
        'metadata': {
            'description': 'Stripped version for LLM editing - contains only id, content, and chunk_type',
            'created_at': str(__import__('datetime').datetime.now()),
            'original_chunks_file': 'chunks.json'
        }
    }


def merge_edited_chunks(original_chunks_file: str, edited_stripped_file: str, output_file: str = None):
    """
    Merge edited stripped chunks back with original full chunks data
    
    Args:
        original_chunks_file: Path to original full chunks JSON file
        edited_stripped_file: Path to edited stripped chunks JSON file
        output_file: Path for merged output file (defaults to original_chunks_file + '_merged.json')
    """
    # Load original full chunks
    with open(original_chunks_file, 'r', encoding='utf-8') as f:
        original_data = json.load(f)
    
    # Load edited stripped chunks
    with open(edited_stripped_file, 'r', encoding='utf-8') as f:
        edited_data = json.load(f)
    
    # Create mapping of edited chunks by ID
    edited_chunks_map = {}
    for chunk in edited_data.get('chunks', []):
        edited_chunks_map[chunk['id']] = chunk['content']
    
    # Merge edited content back into original chunks
    merged_chunks = []
    for chunk in original_data.get('chunks', []):
        chunk_id = chunk.get('id')
        
        # If this chunk was edited, use the new content
        if chunk_id in edited_chunks_map:
            chunk['content'] = edited_chunks_map[chunk_id]
            # Add editing metadata
            if 'metadata' not in chunk:
                chunk['metadata'] = {}
            chunk['metadata']['edited'] = True
            chunk['metadata']['edited_at'] = str(__import__('datetime').datetime.now())
        else:
            if 'metadata' not in chunk:
                chunk['metadata'] = {}
            chunk['metadata']['edited'] = False
        
        merged_chunks.append(chunk)
    
    # Create merged data
    merged_data = {
        'document_id': original_data.get('document_id'),
        'total_pages': original_data.get('total_pages'),
        'chunks': merged_chunks,
        'hierarchy_tree': original_data.get('hierarchy_tree'),
        'metadata': {
            **original_data.get('metadata', {}),
            'merged_at': str(__import__('datetime').datetime.now()),
            'edited_chunks_count': len(edited_chunks_map),
            'original_file': original_chunks_file,
            'edited_file': edited_stripped_file
        }
    }
    
    # Generate output filename if not provided
    if output_file is None:
        base_name = original_chunks_file.replace('.json', '')
        output_file = f"{base_name}_merged.json"
    
    # Save merged chunks
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(merged_data, f, indent=2, ensure_ascii=False)
    
    print(f"Merged chunks saved to: {output_file}")
    print(f"Edited {len(edited_chunks_map)} chunks")
    
    return output_file


def load_chunks_from_json(json_path: str) -> DocumentStructure:
    """Load document structure from JSON file"""
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    chunks = [Chunk(**chunk_data) for chunk_data in data['chunks']]
    
    return DocumentStructure(
        document_id=data['document_id'],
        total_pages=data['total_pages'],
        chunks=chunks,
        hierarchy_tree=data['hierarchy_tree'],
        metadata=data['metadata']
    )


def print_chunk_summary(document_structure: DocumentStructure):
    """Print a summary of the chunked document"""
    print(f"\n=== Document Summary: {document_structure.document_id} ===")
    print(f"Total pages: {document_structure.total_pages}")
    print(f"Total chunks: {len(document_structure.chunks)}")
    
    # Count by type
    type_counts = {}
    for chunk in document_structure.chunks:
        type_counts[chunk.chunk_type] = type_counts.get(chunk.chunk_type, 0) + 1
    
    print(f"\nChunk types:")
    for chunk_type, count in type_counts.items():
        print(f"  - {chunk_type}: {count}")
    
    print(f"\nHierarchy levels: {document_structure.hierarchy_tree['max_depth'] + 1}")
    
    print(f"\nSample chunks:")
    for i, chunk in enumerate(document_structure.chunks[:5]):
        print(f"  {i+1}. [{chunk.chunk_type}] {chunk.content[:80]}...")
    
    if len(document_structure.chunks) > 5:
        print(f"  ... and {len(document_structure.chunks) - 5} more chunks")


def main():
    """Main function to run the PDF chunker with run management"""
    parser = argparse.ArgumentParser(description='Process PDF templates into meaningful chunks')
    parser.add_argument('pdf_path', help='Path to the PDF file to process')
    parser.add_argument('--output', '-o', help='Output JSON file path (ignored when using run manager)', default=None)
    parser.add_argument('--summary', '-s', action='store_true', help='Print chunk summary')
    parser.add_argument('--description', '-d', help='Description for this run', default='')
    parser.add_argument('--list-runs', '-l', action='store_true', help='List all available runs')
    parser.add_argument('--run-id', '-r', help='Process using existing run ID')
    parser.add_argument('--merge', '-m', help='Merge edited stripped chunks with original chunks')
    parser.add_argument('--edited-file', '-e', help='Path to edited stripped chunks file (for merge)')
    
    args = parser.parse_args()
    
    # Initialize run manager
    run_manager = RunManager()
    
    # List runs if requested
    if args.list_runs:
        runs = run_manager.list_runs()
        from run_manager import print_run_summary
        print_run_summary(runs)
        return
    
    # Handle merge operation
    if args.merge:
        if not args.edited_file:
            print("Error: --edited-file is required when using --merge")
            return
        
        if not os.path.exists(args.merge):
            print(f"Error: Original chunks file not found: {args.merge}")
            return
        
        if not os.path.exists(args.edited_file):
            print(f"Error: Edited file not found: {args.edited_file}")
            return
        
        print(f"Merging edited chunks...")
        print(f"Original: {args.merge}")
        print(f"Edited: {args.edited_file}")
        
        merged_file = merge_edited_chunks(args.merge, args.edited_file)
        print(f"✅ Merge complete! Merged chunks saved to: {merged_file}")
        return
    
    # Check if using existing run
    if args.run_id:
        run_info = run_manager.get_run_info(args.run_id)
        if not run_info:
            print(f"Error: Run ID not found: {args.run_id}")
            return
        
        input_pdf_path = Path(run_info['input_pdf'])
        if not input_pdf_path.exists():
            print(f"Error: Input PDF not found for run {args.run_id}: {input_pdf_path}")
            return
        
        print(f"Using existing run: {args.run_id}")
        args.pdf_path = str(input_pdf_path)
    
    # Validate PDF file
    if not os.path.exists(args.pdf_path):
        print(f"Error: PDF file not found: {args.pdf_path}")
        return
    
    # Create new run if not using existing one
    if not args.run_id:
        run_id = run_manager.create_new_run(args.pdf_path, args.description)
        print(f"Processing with run: {run_id}")
    
    # Update run status
    run_manager.update_run_status("processing")
    
    # Start timing
    start_time = time.time()
    
    try:
        # Process PDF
        chunker = PDFChunker()
        document_structure = chunker.process_pdf(args.pdf_path)
    
        # Convert document structure to dictionary
        chunks_data = {
            'document_id': document_structure.document_id,
            'total_pages': document_structure.total_pages,
            'chunks': [asdict(chunk) for chunk in document_structure.chunks],
            'hierarchy_tree': document_structure.hierarchy_tree,
            'metadata': document_structure.metadata
        }
        
        # Save chunks using run manager
        chunks_file = run_manager.save_chunks(chunks_data)
        
        # Also create stripped version for LLM editing
        chunks_dir = run_manager.get_chunks_dir()
        stripped_file = chunks_dir / "chunks_stripped.json"
        stripped_data = create_stripped_chunks(chunks_data)
        
        with open(stripped_file, 'w', encoding='utf-8') as f:
            json.dump(stripped_data, f, indent=2, ensure_ascii=False)
        
        print(f"Stripped chunks saved to: {stripped_file}")
        
        # Calculate processing time
        processing_time = time.time() - start_time
        run_manager.update_run_status("completed", processing_time)
        
        # Print summary if requested
        if args.summary:
            print_chunk_summary(document_structure)
        
        print(f"\n✅ Processing complete!")
        print(f"Run ID: {run_manager.current_run_id}")
        print(f"Processing time: {processing_time:.2f} seconds")
        print(f"Chunks saved to: {chunks_file}")
        print(f"Total chunks: {len(document_structure.chunks)}")
        
        print(f"\n📁 Run directory: {run_manager.get_current_run_path()}")
        print("📂 Directory structure:")
        print("  ├── input/          # Original PDF file")
        print("  ├── chunks/         # Chunked JSON data")
        print("  ├── logs/           # Processing logs (future)")
        print("  └── run_metadata.json  # Run information")
        
    except Exception as e:
        # Update run status on error
        processing_time = time.time() - start_time
        run_manager.update_run_status("failed", processing_time)
        print(f"❌ Processing failed: {str(e)}")
        raise
    
    print(f"\n🚀 Next steps:")
    print("1. Review the JSON chunks in the chunks/ directory")
    print("2. Integrate LLM for content editing")
    print("3. Implement PDF reconstruction with updated content")


if __name__ == "__main__":
    main()
