# PDF Assembler - Reconstruct PDFs from Chunked Data

The PDF Assembler reconstructs PDF documents from chunked data with precise positioning, font handling, and formatting preservation.

## 🚀 Features

- **Precise Positioning**: Uses chunk metadata to position content accurately
- **Font Handling**: Preserves font sizes, families, and styles
- **Version Support**: Assemble from any version (latest, specific version, or original)
- **Formatting Preservation**: Maintains document structure and layout
- **Placeholder Highlighting**: Makes placeholders stand out in red
- **Multi-page Support**: Handles documents with multiple pages

## 📁 File Structure

```
runs/
└── run_X/
    ├── input/           # Original PDF
    ├── chunks/          # Original chunked data
    ├── versions/        # Versioned edits
    │   ├── v1/
    │   │   ├── chunks.json
    │   │   ├── chunks_stripped.json
    │   │   └── version_metadata.json
    │   └── v2/
    │       ├── chunks.json
    │       ├── chunks_stripped.json
    │       └── version_metadata.json
    └── output/          # Generated PDFs
        ├── assembled_run_X_20241008_010445.pdf
        ├── assembled_run_X_v1_20241008_010454.pdf
        └── assembled_run_X_v2_20241008_010500.pdf
```

## 🎯 Usage

### Command Line

```bash
# Assemble latest version
python pdf_assembler.py run_1

# Assemble specific version
python pdf_assembler.py run_1 --version v2

# List available versions
python pdf_assembler.py run_1 --list-versions

# Specify output path
python pdf_assembler.py run_1 --output my_document.pdf
```

### Python API

```python
from pdf_assembler import PDFAssembler

# Initialize assembler
assembler = PDFAssembler()

# Assemble latest version
pdf_path = assembler.assemble_pdf("run_1")

# Assemble specific version
pdf_path = assembler.assemble_pdf("run_1", version="v2")

# List versions
versions = assembler.list_available_versions("run_1")
```

## 🔧 How It Works

### 1. Chunk Loading
- Loads chunks from specified run and version
- Falls back to latest version if not specified
- Handles both full and stripped chunk formats

### 2. Position Extraction
- Extracts positioning information from chunk metadata
- Handles font size, family, and style information
- Determines alignment and spacing

### 3. Content Processing
- Processes chunk content for PDF generation
- Handles line breaks and basic formatting
- Highlights placeholders in red

### 4. PDF Generation
- Uses ReportLab for precise PDF generation
- Applies custom styles based on chunk types
- Handles page breaks and multi-page documents

## 📊 Chunk Type Handling

| Chunk Type | Style | Font Size | Spacing |
|------------|-------|-----------|---------|
| `header` | Header1 | 16pt | 12pt after |
| `title` | Header1 | 16pt | 12pt after |
| `section_header` | Header2 | 14pt | 10pt after |
| `clause` | Clause | 11pt | 8pt after |
| `signature_block` | Signature | 10pt | 6pt after |
| `paragraph` | Normal | 11pt | 4pt after |

## 🎨 Styling Features

### Font Handling
- **Font Families**: Helvetica, Arial, Times, Courier
- **Font Styles**: Normal, Bold, Italic
- **Font Sizes**: Preserved from original chunks
- **Line Heights**: Configurable spacing

### Content Processing
- **Bold Text**: `**text**` → **text**
- **Italic Text**: `*text*` → *text*
- **Placeholders**: `[Amount]` → **[Amount]** (red)
- **Line Breaks**: `\n` → `<br/>`

### Positioning
- **Page Breaks**: Automatic based on chunk page numbers
- **Margins**: 1-inch margins on all sides
- **Alignment**: Left, Center, Right, Justify
- **Indentation**: Configurable for different chunk types

## 🔄 Version Management

### Latest Version
- Automatically detects latest version from `latest.txt`
- Falls back to highest version number if `latest.txt` missing

### Version Selection
- Specify exact version: `--version v2`
- List all versions: `--list-versions`
- Default to latest if no version specified

### Output Naming
- Latest: `assembled_run_X_YYYYMMDD_HHMMSS.pdf`
- Specific: `assembled_run_X_v2_YYYYMMDD_HHMMSS.pdf`
- Custom: Use `--output` parameter

## 🛠️ Dependencies

- **ReportLab**: PDF generation and formatting
- **Pathlib**: File path handling
- **JSON**: Data serialization
- **Datetime**: Timestamp generation

## 📝 Example Output

```
Assembling PDF for run: run_1
Using latest version
Found 46 chunks to process
  Processing chunk 1/46: chunk_0000
  Processing chunk 2/46: chunk_0001
  ...
Building PDF...
PDF assembled successfully!
Output: runs\run_1\output\assembled_run_1_20241008_010445.pdf
Pages: 3
Chunks processed: 46
```

## 🚀 Next Steps

1. **Review Generated PDFs**: Open and compare different versions
2. **Continue Editing**: Make additional changes to documents
3. **Custom Styling**: Modify styles for specific document types
4. **Advanced Features**: Add tables, images, and complex layouts
5. **Integration**: Use with document editor for complete workflow

## 🔧 Troubleshooting

### Common Issues

1. **Missing Chunks**: Ensure run directory exists and contains chunks
2. **Font Errors**: Install additional fonts or use system fonts
3. **Positioning Issues**: Check chunk metadata for positioning information
4. **Memory Issues**: Process large documents in smaller batches

### Error Messages

- `No chunks found to assemble`: Check run directory and version
- `Chunks file not found`: Verify file paths and permissions
- `Font registration warning`: Install additional fonts or ignore warning
