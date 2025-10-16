#!/usr/bin/env python3
"""
HTML-based PDF Assembler - Reconstruct PDFs using HTML/CSS and React Markdown
"""

import json
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import re
from datetime import datetime

# Try different PDF generation libraries (in order of preference)
XHTML2PDF_AVAILABLE = False
PDFKIT_AVAILABLE = False
WEASYPRINT_AVAILABLE = False

# Try xhtml2pdf first (most Windows-friendly)
try:
    from xhtml2pdf import pisa
    XHTML2PDF_AVAILABLE = True
except ImportError:
    XHTML2PDF_AVAILABLE = False

# Try pdfkit second
try:
    import pdfkit
    PDFKIT_AVAILABLE = True
except ImportError:
    PDFKIT_AVAILABLE = False

# Try weasyprint last (has Windows dependency issues)
try:
    from weasyprint import HTML, CSS
    from weasyprint.text.fonts import FontConfiguration
    WEASYPRINT_AVAILABLE = True
except (ImportError, OSError):
    WEASYPRINT_AVAILABLE = False

if not any([WEASYPRINT_AVAILABLE, PDFKIT_AVAILABLE, XHTML2PDF_AVAILABLE]):
    print("Warning: No PDF generation library available. Install one of them:")
    print("  pip install xhtml2pdf")
    print("  pip install pdfkit")
    print("  pip install weasyprint")

@dataclass
class ChunkPosition:
    """Represents positioning information for a chunk"""
    page_number: int
    x: float
    y: float
    width: float
    height: float
    font_size: float
    font_family: str
    font_style: str  # 'normal', 'bold', 'italic'
    alignment: str   # 'left', 'center', 'right', 'justify'
    line_height: float

class HTMLPDFAssembler:
    """Assembles PDF from chunked data using HTML/CSS"""
    
    def __init__(self):
        self.page_width = 8.5  # inches
        self.page_height = 11  # inches
        self.margin = 1  # inch
        self.content_width = self.page_width - (2 * self.margin)
        
        # Font configuration
        self.font_config = FontConfiguration() if WEASYPRINT_AVAILABLE else None
        
        # CSS styles
        self.css_styles = self._get_css_styles()
    
    def _get_css_styles(self) -> str:
        """Get CSS styles for PDF generation"""
        return """
        @page {
            size: 8.5in 11in;
            margin: 1in;
            @top-center {
                content: "";
            }
            @bottom-center {
                content: counter(page);
                font-size: 10pt;
                color: #666;
            }
        }
        
        body {
            font-family: 'Times New Roman', serif;
            font-size: 11pt;
            line-height: 1.4;
            color: #000;
            margin: 0;
            padding: 0;
        }
        
        .document {
            max-width: 6.5in;
            margin: 0 auto;
        }
        
        .chunk {
            margin-bottom: 8pt;
            page-break-inside: avoid;
        }
        
        .chunk-header {
            font-size: 16pt;
            font-weight: bold;
            text-align: center;
            margin-bottom: 12pt;
            page-break-after: avoid;
        }
        
        .chunk-title {
            font-size: 14pt;
            font-weight: bold;
            margin-bottom: 10pt;
            page-break-after: avoid;
        }
        
        .chunk-section-header {
            font-size: 12pt;
            font-weight: bold;
            margin-bottom: 8pt;
            page-break-after: avoid;
        }
        
        .chunk-clause {
            font-size: 11pt;
            margin-bottom: 8pt;
            text-indent: 20pt;
            line-height: 1.3;
        }
        
        .chunk-paragraph {
            font-size: 11pt;
            margin-bottom: 6pt;
            line-height: 1.4;
        }
        
        .chunk-signature {
            font-size: 10pt;
            margin-bottom: 6pt;
            margin-top: 12pt;
        }
        
        .chunk-amount {
            font-size: 11pt;
            font-weight: bold;
            margin-bottom: 6pt;
        }
        
        .chunk-date {
            font-size: 11pt;
            margin-bottom: 6pt;
        }
        
        .placeholder {
            color: #d32f2f;
            font-weight: bold;
            background-color: #ffebee;
            padding: 2pt 4pt;
            border-radius: 3pt;
        }
        
        .bold {
            font-weight: bold;
        }
        
        .italic {
            font-style: italic;
        }
        
        .underline {
            text-decoration: underline;
        }
        
        .text-left {
            text-align: left;
        }
        
        .text-center {
            text-align: center;
        }
        
        .text-right {
            text-align: right;
        }
        
        .text-justify {
            text-align: justify;
        }
        
        .page-break {
            page-break-before: always;
        }
        
        .no-break {
            page-break-inside: avoid;
        }
        
        .signature-section {
            margin-top: 24pt;
            border-top: 1pt solid #ccc;
            padding-top: 12pt;
        }
        
        .signature-line {
            border-bottom: 1pt solid #000;
            width: 200pt;
            margin: 12pt 0 6pt 0;
        }
        
        .signature-label {
            font-size: 9pt;
            color: #666;
        }
        """
    
    def load_chunks(self, run_id: str, version: str = None) -> Dict[str, Any]:
        """Load chunks from a specific run and version"""
        runs_dir = Path("runs")
        run_path = runs_dir / run_id
        
        if version:
            chunks_file = run_path / "versions" / version / "chunks.json"
        else:
            # Try to get latest version
            latest_file = run_path / "latest.txt"
            if latest_file.exists():
                with open(latest_file, 'r', encoding='utf-8') as f:
                    version = f.read().strip()
                chunks_file = run_path / "versions" / version / "chunks.json"
            else:
                # Fallback to original chunks
                chunks_file = run_path / "chunks" / "chunks.json"
        
        if not chunks_file.exists():
            raise FileNotFoundError(f"Chunks file not found: {chunks_file}")
        
        with open(chunks_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def _extract_position_info(self, chunk: Dict[str, Any]) -> ChunkPosition:
        """Extract positioning information from chunk metadata"""
        # Default values
        position = ChunkPosition(
            page_number=1,
            x=0,
            y=0,
            width=self.content_width,
            height=50,
            font_size=11,
            font_family='Times New Roman',
            font_style='normal',
            alignment='left',
            line_height=1.4
        )
        
        # Extract from chunk metadata if available
        if 'page_number' in chunk:
            position.page_number = chunk['page_number']
        
        if 'position' in chunk:
            pos = chunk['position']
            position.x = pos.get('x', position.x)
            position.y = pos.get('y', position.y)
            position.width = pos.get('width', position.width)
            position.height = pos.get('height', position.height)
        
        if 'font' in chunk:
            font = chunk['font']
            position.font_size = font.get('size', position.font_size)
            position.font_family = font.get('family', position.font_family)
            position.font_style = font.get('style', position.font_style)
        
        if 'alignment' in chunk:
            position.alignment = chunk['alignment']
        
        if 'line_height' in chunk:
            position.line_height = chunk['line_height']
        
        return position
    
    def _get_chunk_css_class(self, chunk: Dict[str, Any]) -> str:
        """Get CSS class for chunk type"""
        chunk_type = chunk.get('chunk_type', 'paragraph')
        
        class_map = {
            'header': 'chunk-header',
            'title': 'chunk-header',
            'section_header': 'chunk-section-header',
            'clause': 'chunk-clause',
            'signature_block': 'chunk-signature',
            'paragraph': 'chunk-paragraph',
            'amount': 'chunk-amount',
            'date': 'chunk-date'
        }
        
        return class_map.get(chunk_type, 'chunk-paragraph')
    
    def _process_chunk_content(self, content: str) -> str:
        """Process chunk content for HTML generation"""
        # Clean up content
        content = content.strip()
        
        # Handle line breaks
        content = content.replace('\n', '<br/>')
        
        # Handle bold text (markdown syntax)
        content = re.sub(r'\*\*(.*?)\*\*', r'<span class="bold">\1</span>', content)
        
        # Handle italic text
        content = re.sub(r'\*(.*?)\*', r'<span class="italic">\1</span>', content)
        
        # Handle underlined text
        content = re.sub(r'__(.*?)__', r'<span class="underline">\1</span>', content)
        
        # Handle placeholders - make them stand out
        content = re.sub(r'\[([^\]]+)\]', r'<span class="placeholder">[\1]</span>', content)
        
        # Handle numbered lists
        content = re.sub(r'^(\d+\.\s)', r'<span class="list-number">\1</span>', content, flags=re.MULTILINE)
        
        # Handle bullet points
        content = re.sub(r'^(\s*[-*]\s)', r'<span class="list-bullet">\1</span>', content, flags=re.MULTILINE)
        
        return content
    
    def _get_alignment_class(self, alignment: str) -> str:
        """Get CSS class for text alignment"""
        alignment_map = {
            'left': 'text-left',
            'center': 'text-center',
            'right': 'text-right',
            'justify': 'text-justify'
        }
        return alignment_map.get(alignment, 'text-left')
    
    def _generate_html(self, chunks: List[Dict[str, Any]]) -> str:
        """Generate HTML from chunks"""
        html_parts = [
            '<!DOCTYPE html>',
            '<html>',
            '<head>',
            '<meta charset="UTF-8">',
            '<title>Document Assembly</title>',
            '<style>',
            self.css_styles,
            '</style>',
            '</head>',
            '<body>',
            '<div class="document">'
        ]
        
        current_page = 1
        
        for i, chunk in enumerate(chunks):
            # Check if we need a page break
            position = self._extract_position_info(chunk)
            if position.page_number > current_page:
                html_parts.append('<div class="page-break"></div>')
                current_page = position.page_number
            
            # Get chunk content
            content = chunk.get('content', '').strip()
            if not content:
                continue
            
            # Process content
            processed_content = self._process_chunk_content(content)
            
            # Get CSS classes
            chunk_class = self._get_chunk_css_class(chunk)
            alignment_class = self._get_alignment_class(position.alignment)
            
            # Create chunk HTML
            chunk_html = f'''
            <div class="chunk {chunk_class} {alignment_class}">
                {processed_content}
            </div>
            '''
            
            html_parts.append(chunk_html)
        
        # Close HTML
        html_parts.extend([
            '</div>',
            '</body>',
            '</html>'
        ])
        
        return '\n'.join(html_parts)
    
    def assemble_pdf(self, run_id: str, version: str = None, output_path: str = None) -> str:
        """Assemble PDF from chunks using HTML/CSS"""
        print(f"Assembling HTML-based PDF for run: {run_id}")
        if version:
            print(f"Using version: {version}")
        else:
            print(f"Using latest version")
        
        # Load chunks
        chunks_data = self.load_chunks(run_id, version)
        chunks = chunks_data.get('chunks', [])
        
        if not chunks:
            raise ValueError("No chunks found to assemble")
        
        print(f"Found {len(chunks)} chunks to process")
        
        # Determine output path
        if not output_path:
            runs_dir = Path("runs")
            run_path = runs_dir / run_id
            output_dir = run_path / "output"
            output_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            version_suffix = f"_{version}" if version else ""
            output_path = output_dir / f"html_assembled_{run_id}{version_suffix}_{timestamp}.pdf"
        
        # Generate HTML
        print("Generating HTML...")
        html_content = self._generate_html(chunks)
        
        # Save HTML for debugging
        html_file = Path(output_path).with_suffix('.html')
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        print(f"HTML saved to: {html_file}")
        
        # Generate PDF
        print("Generating PDF...")
        
        if XHTML2PDF_AVAILABLE:
            try:
                self._generate_with_xhtml2pdf(html_content, str(output_path))
                print("PDF generated using xhtml2pdf")
            except Exception as e:
                print(f"xhtml2pdf error: {e}")
                if PDFKIT_AVAILABLE:
                    self._generate_with_pdfkit(html_content, str(output_path))
                elif WEASYPRINT_AVAILABLE:
                    self._generate_with_weasyprint(html_content, str(output_path))
                else:
                    raise
        elif PDFKIT_AVAILABLE:
            self._generate_with_pdfkit(html_content, str(output_path))
        elif WEASYPRINT_AVAILABLE:
            self._generate_with_weasyprint(html_content, str(output_path))
        else:
            raise RuntimeError("No PDF generation library available")
        
        print(f"PDF assembled successfully!")
        print(f"Output: {output_path}")
        print(f"HTML: {html_file}")
        
        return str(output_path)
    
    def _generate_with_xhtml2pdf(self, html_content: str, output_path: str):
        """Generate PDF using xhtml2pdf"""
        try:
            with open(output_path, 'wb') as pdf_file:
                pisa_status = pisa.CreatePDF(html_content, dest=pdf_file)
                if pisa_status.err:
                    raise Exception(f"xhtml2pdf error: {pisa_status.err}")
            print("PDF generated using xhtml2pdf")
        except Exception as e:
            print(f"xhtml2pdf failed: {e}")
            # Fallback to simple HTML to text conversion
            self._generate_simple_pdf(html_content, output_path)
    
    def _generate_with_pdfkit(self, html_content: str, output_path: str):
        """Generate PDF using pdfkit"""
        options = {
            'page-size': 'Letter',
            'margin-top': '1in',
            'margin-right': '1in',
            'margin-bottom': '1in',
            'margin-left': '1in',
            'encoding': "UTF-8",
            'no-outline': None
        }
        
        pdfkit.from_string(html_content, output_path, options=options)
        print("PDF generated using pdfkit")
    
    def _generate_with_weasyprint(self, html_content: str, output_path: str):
        """Generate PDF using WeasyPrint"""
        HTML(string=html_content).write_pdf(
            output_path,
            font_config=self.font_config
        )
        print("PDF generated using WeasyPrint")
    
    def _generate_simple_pdf(self, html_content: str, output_path: str):
        """Generate PDF using ReportLab with clean HTML parsing"""
        from reportlab.lib.pagesizes import letter
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        import re
        
        # Parse HTML content
        doc = SimpleDocTemplate(output_path, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Create custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=16,
            spaceAfter=12,
            alignment=1  # Center
        )
        
        header_style = ParagraphStyle(
            'CustomHeader',
            parent=styles['Heading2'],
            fontSize=14,
            spaceAfter=10
        )
        
        normal_style = ParagraphStyle(
            'CustomNormal',
            parent=styles['Normal'],
            fontSize=11,
            spaceAfter=6
        )
        
        # Extract only the body content, skip all HTML/CSS
        body_start = html_content.find('<body>')
        body_end = html_content.find('</body>')
        
        if body_start != -1 and body_end != -1:
            body_content = html_content[body_start + 6:body_end]
        else:
            body_content = html_content
        
        # Remove all HTML tags and CSS classes
        clean_content = re.sub(r'<[^>]+>', '', body_content)
        clean_content = clean_content.replace('&nbsp;', ' ')
        clean_content = clean_content.replace('&amp;', '&')
        clean_content = clean_content.replace('&lt;', '<')
        clean_content = clean_content.replace('&gt;', '>')
        
        # Split into lines and process
        lines = clean_content.split('\n')
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Determine style based on content
            if 'BUSINESS LOAN AGREEMENT' in line.upper() or 'LOAN AGREEMENT' in line.upper():
                story.append(Paragraph(line, title_style))
            elif line.isupper() and len(line) < 50:
                story.append(Paragraph(line, header_style))
            else:
                story.append(Paragraph(line, normal_style))
            
            story.append(Spacer(1, 6))
        
        doc.build(story)
        print("PDF generated using ReportLab fallback")
    
    def list_available_versions(self, run_id: str) -> List[str]:
        """List available versions for a run"""
        runs_dir = Path("runs")
        run_path = runs_dir / run_id
        versions_dir = run_path / "versions"
        
        if not versions_dir.exists():
            return []
        
        versions = []
        for version_dir in versions_dir.iterdir():
            if version_dir.is_dir() and version_dir.name.startswith('v'):
                versions.append(version_dir.name)
        
        return sorted(versions, key=lambda x: int(x[1:]) if x[1:].isdigit() else 0)


def main():
    """Main function for command-line usage"""
    parser = argparse.ArgumentParser(description='Assemble PDF from chunked data using HTML/CSS')
    parser.add_argument('run_id', help='Run ID containing the chunks to assemble')
    parser.add_argument('--version', '-v', help='Specific version to assemble (default: latest)')
    parser.add_argument('--output', '-o', help='Output PDF path (default: auto-generated)')
    parser.add_argument('--list-versions', '-l', action='store_true', help='List available versions')
    
    args = parser.parse_args()
    
    assembler = HTMLPDFAssembler()
    
    # Handle list versions command
    if args.list_versions:
        versions = assembler.list_available_versions(args.run_id)
        if not versions:
            print(f"No versions found for run: {args.run_id}")
            return
        
        print(f"Available versions for run: {args.run_id}")
        for version in versions:
            print(f"  - {version}")
        return
    
    try:
        # Assemble PDF
        output_path = assembler.assemble_pdf(
            run_id=args.run_id,
            version=args.version,
            output_path=args.output
        )
        
        print(f"\nHTML-based PDF assembly completed!")
        print(f"Output file: {output_path}")
        
    except Exception as e:
        print(f"Error: {str(e)}")
        return 1
    
    return 0


if __name__ == "__main__":
    main()
