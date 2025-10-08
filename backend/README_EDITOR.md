# Document Editor - LLM-Powered Chunk Editor

An intelligent document editor that uses LLM to edit PDF chunks based on natural language instructions. Perfect for modifying legal documents, contracts, and agreements.

## 🚀 Features

- **Natural Language Instructions**: Edit documents using plain English
- **Smart Chunk Operations**: Edit, delete, and add chunks intelligently
- **Logical Positioning**: New chunks get positioned correctly (chunk_0003a, chunk_0003b)
- **Preserves Structure**: Maintains document formatting and legal structure
- **LLM Reasoning**: Understands legal terminology and document context
- **Version Control**: Incremental editing with complete change history
- **Document Support**: Accept instructions from PDF, Word, Markdown, and text files

## 📁 File Structure

```
runs/
└── run_X/
    ├── input/           # Original PDF
    ├── chunks/          # Chunked data
    │   ├── chunks.json
    │   └── chunks_stripped.json
    ├── instructions/    # Instruction documents
    │   ├── instruction_20241007_143022_v1_text.md
    │   └── instruction_20241007_143045_v2_instructions.pdf
    ├── versions/        # Versioned edits
    │   ├── v1/
    │   │   ├── chunks.json
    │   │   ├── chunks_stripped.json
    │   │   └── version_metadata.json
    │   ├── v2/
    │   │   ├── chunks.json
    │   │   ├── chunks_stripped.json
    │   │   └── version_metadata.json
    │   └── v3/
    │       ├── chunks.json
    │       ├── chunks_stripped.json
    │       └── version_metadata.json
    └── latest.txt             # Text file containing latest version (v3)
```

## 🎯 Usage

### Command Line

```bash
# Edit with text instruction (auto-versioning)
python document_editor.py run_4 "Change interest rate from 5% to 7%"

# Edit with instruction document (auto-versioning)
python document_editor.py run_4 --file instructions.md
python document_editor.py run_4 --file instructions.pdf
python document_editor.py run_4 --file instructions.txt
python document_editor.py run_4 --file instructions.docx

# Continue editing (creates new version)
python document_editor.py run_4 "Add force majeure clause after liability section"

# List available runs
python document_editor.py --list-runs

# List all versions for a run
python document_editor.py run_4 --list-versions

# Edit specific version
python document_editor.py run_4 "Update terms" --version v2

# Remove section
python document_editor.py run_4 "Remove the disclaimer section"
```

## 🔄 Version Control

The editor supports incremental editing with complete version history:

### How Versioning Works

1. **First Edit**: Creates `v1` based on original chunks
2. **Second Edit**: Creates `v2` based on `v1` chunks
3. **Third Edit**: Creates `v3` based on `v2` chunks
4. And so on...

### Version Management

```bash
# List all versions
python document_editor.py run_4 --list-versions

# Output:
# Version: v1
#   Timestamp: 2024-10-07T14:30:22
#   Edits Applied: 3
# 
# Version: v2
#   Timestamp: 2024-10-07T14:35:15
#   Edits Applied: 2
#   Previous: v1
```

### Benefits

- **Incremental Changes**: Each edit builds on the previous version
- **Complete History**: Track all changes and their reasoning
- **Easy Rollback**: Access any previous version
- **Collaborative Editing**: Multiple people can work on different versions
- **Audit Trail**: Full record of who changed what and when

### Python API

```python
from document_editor import DocumentEditor

editor = DocumentEditor()

# Edit with text instruction
result = editor.edit_document("run_4", "Change interest rate to 8.5%")
print(f"Applied {result['edits_applied']} edits")

# Edit with instruction document
result = editor.edit_document_from_file("run_4", "instructions.md")
print(f"Applied {result['edits_applied']} edits")
print(f"Instruction MD: {result['instruction_md']}")
```

## 🎪 Demo

Run the interactive demos:

```bash
# Text instruction demo
python demo_editor.py

# Document instruction demo
python demo_document_instructions.py
```

## 🧪 Testing

Run automated tests:

```bash
python test_editor.py
```

## 📝 Supported Actions

### 1. **Edit** - Modify existing content
```json
{
  "action": "edit",
  "chunk_id": "chunk_0004",
  "old_content": "Interest rate is 5%",
  "new_content": "Interest rate is 7%",
  "chunk_type": "clause",
  "reasoning": "User requested rate change"
}
```

### 2. **Delete** - Remove entire chunk
```json
{
  "action": "delete",
  "chunk_id": "chunk_0001",
  "old_content": "Disclaimer: Our templates...",
  "new_content": null,
  "chunk_type": "clause",
  "reasoning": "User requested removal of disclaimer"
}
```

### 3. **Add** - Create new chunk
```json
{
  "action": "add",
  "chunk_id": "chunk_0003a",
  "old_content": null,
  "new_content": "12. Force Majeure: In case of natural disasters...",
  "chunk_type": "clause",
  "reasoning": "User requested addition of force majeure clause"
}
```

## 🎯 Smart Positioning

New chunks are positioned logically using alphabetical suffixes:
- `chunk_0003a` - Inserted after `chunk_0003`
- `chunk_0003b` - Inserted after `chunk_0003a`
- `chunk_0003c` - Inserted after `chunk_0003b`

This ensures proper document flow when sorted alphabetically.

## 📄 Document-Based Instructions

The editor supports instruction documents in multiple formats:

### Supported Formats
- **PDF**: Extract text from PDF instruction documents
- **Word (.docx)**: Extract text from Word instruction documents
- **Markdown (.md)**: Structured instruction documents
- **Text (.txt)**: Plain text instruction files

### Instruction Document Structure
```markdown
# Document Editing Instructions

## Required Changes

### 1. Interest Rate Modification
- Change the interest rate from any placeholder to 6.5%
- Update all references to interest rates

### 2. Company Information
- Replace [Company Name] with "ABC Financial Services Inc."
- Replace [Address] with "123 Business Street, Suite 100"

### 3. Additional Clauses
- Add a late payment penalty clause
- Include a force majeure clause
```

### File Organization
```
runs/
└── run_X/
    ├── input/           # Original PDF
    ├── chunks/          # Chunked data
    ├── instructions/    # Instruction documents (NEW)
    │   └── instruction_20241007_143022_instructions.md
    └── final/           # Edited documents
```

## 📊 Example Workflow

1. **Chunk Document**:
   ```bash
   python pdf_chunker.py agreement.pdf --summary
   ```

2. **Edit Document**:
   ```bash
   python document_editor.py run_1 "Change interest rate to 6.5%"
   python document_editor.py run_1 "Add late payment penalty clause"
   ```

3. **Review Results**:
   ```bash
   # Check final folder
   ls runs/run_1/final/
   
   # View edit log
   cat runs/run_1/final/edit_log.json
   ```

## 🔧 Configuration

The editor uses the OpenAI API key from `config.py`:

```python
OPENAI_API_KEY = "your-api-key-here"
```

## 📋 Requirements

- Python 3.7+
- OpenAI API key
- Existing chunked documents (from PDF chunker)

## 🎉 Benefits

- **Intelligent Understanding**: LLM understands legal document structure
- **Context Preservation**: Maintains relationships between clauses
- **Flexible Editing**: Natural language instructions
- **Audit Trail**: Complete edit log with reasoning
- **Safe Operations**: Preserves original documents

## 🚀 Next Steps

1. **Review Edits**: Check the edit log for all changes made
2. **Validate Content**: Ensure legal accuracy of modifications
3. **Generate PDF**: Use the final chunks to reconstruct the PDF
4. **Version Control**: Keep track of different edit versions

Perfect for legal professionals, contract managers, and anyone who needs to modify legal documents intelligently! 🎯
