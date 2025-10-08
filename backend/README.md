# PDF Template Chunker

An intelligent PDF processing system that breaks agreement templates (loan/rental) into meaningful chunks while preserving formatting and creating hierarchical indexes. Designed as a foundation for LLM-based content editing.

## Features

- **Intelligent Chunking**: Automatically identifies different content types (headers, paragraphs, tables, lists, signature blocks, dates, amounts)
- **Formatting Preservation**: Maintains original fonts, sizes, positions, and styling information
- **Hierarchical Indexing**: Creates position-based and hierarchical indexes with parent-child relationships
- **Flexible Structure**: Adapts to varying PDF content without rigid rules
- **LLM-Ready**: Structured output perfect for LLM integration and content editing

## Installation

```bash
pip install -r requirements.txt
```

## Quick Start

### 1. Basic Usage

```bash
# Navigate to backend folder
cd backend

# Process a PDF file
python pdf_chunker.py your_agreement.pdf

# Process with summary output
python pdf_chunker.py your_agreement.pdf --summary

# Specify output file
python pdf_chunker.py your_agreement.pdf --output my_chunks.json
```

### 2. Programmatic Usage

```python
from pdf_chunker import PDFChunker, save_chunks_to_json

# Initialize chunker
chunker = PDFChunker()

# Process PDF
document_structure = chunker.process_pdf("agreement.pdf")

# Save chunks
save_chunks_to_json(document_structure, "output.json")

# Access chunks
for chunk in document_structure.chunks:
    print(f"Chunk: {chunk.content[:50]}...")
    print(f"Type: {chunk.chunk_type}")
    print(f"Position: {chunk.position}")
```

## Output Structure

The chunker creates a JSON file with the following structure:

```json
{
  "document_id": "agreement_name",
  "total_pages": 5,
  "chunks": [
    {
      "id": "chunk_0001",
      "content": "LOAN AGREEMENT",
      "chunk_type": "header",
      "page_number": 1,
      "position": {"x": 100, "y": 50, "width": 400, "height": 20},
      "formatting": {
        "avg_font_size": 18,
        "is_bold": true,
        "font_families": ["Arial-Bold"]
      },
      "hierarchy_level": 0,
      "parent_id": null,
      "children_ids": ["chunk_0002", "chunk_0003"],
      "metadata": {...}
    }
  ],
  "hierarchy_tree": {
    "roots": [...],
    "total_chunks": 45,
    "max_depth": 3
  }
}
```

## Chunk Types

The system automatically identifies these content types:

- **header**: Document titles and section headers
- **paragraph**: Regular text blocks
- **table**: Tabular data and aligned columns
- **list**: Bulleted or numbered lists
- **signature_block**: Signature and authorization sections
- **date**: Date information
- **amount**: Monetary amounts and financial figures

## Architecture

### Why Not Pure LLM Chunking?

This system uses a **hybrid approach** for optimal performance:

- **Structure-based extraction**: Fast, reliable content extraction
- **Intelligent classification**: Content-aware chunk type detection
- **Position preservation**: Maintains exact formatting coordinates
- **Cost-effective**: No LLM calls required for chunking
- **LLM-ready**: Perfect structure for future LLM integration

### Key Components

1. **PDFChunker**: Main processing class
2. **Chunk**: Individual content unit with metadata
3. **DocumentStructure**: Complete document representation
4. **PDFReconstructor**: Foundation for content editing (future enhancement)

## Next Steps

This system provides the foundation for:

1. **LLM Integration**: Edit chunk content based on user queries
2. **PDF Reconstruction**: Rebuild PDF with updated content
3. **Template Customization**: Modify agreements for specific use cases
4. **Batch Processing**: Handle multiple documents efficiently

## Example Workflow

```python
# 1. Process PDF
chunker = PDFChunker()
doc = chunker.process_pdf("loan_template.pdf")

# 2. Edit chunks (future LLM integration)
# for chunk in doc.chunks:
#     if chunk.chunk_type == "amount":
#         chunk.content = llm.edit_amount(chunk.content, new_amount)

# 3. Reconstruct PDF (future enhancement)
# reconstructor = PDFReconstructor()
# reconstructor.reconstruct_from_chunks(doc.chunks, "updated_agreement.pdf")
```

## Demo

Run the demo script to see the chunker in action:

```bash
cd backend
python demo.py
```

The demo uses the existing `juro-business-loan-agreement-template 1.pdf` file in the backend folder.

## Requirements

- Python 3.7+
- PyMuPDF (fitz)
- Pillow
- python-docx
- reportlab

## License

MIT License - Feel free to use and modify for your projects.
