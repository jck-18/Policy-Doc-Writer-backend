# Policy Doc Writer - Frontend

A modern React TypeScript application for editing policy documents using natural language processing.

## Features

- 🎯 **Drag & Drop Upload**: Upload PDF/DOCX templates with visual feedback
- 🤖 **Natural Language Editor**: Edit documents using plain English commands
- 👀 **Real-time Preview**: See changes with diff highlighting (red/green)
- ✅ **Accept/Reject Edits**: Review and approve changes individually
- 📄 **Multiple Export Formats**: Download as PDF, Markdown, or JSON
- 🎨 **Modern UI**: Clean Material-UI design with responsive layout

## Technology Stack

- **React 19** with TypeScript
- **Material-UI (MUI)** for components and theming
- **React Markdown** for document rendering
- **Axios** for API communication
- **React Dropzone** for file uploads

## Getting Started

### Prerequisites

- Node.js 16+ 
- npm or yarn
- Backend API running on `http://localhost:8000`

### Installation

1. Install dependencies:
```bash
npm install
```

2. Start the development server:
```bash
npm start
```

3. Open [http://localhost:3000](http://localhost:3000) in your browser.

## Usage

### 1. Upload Template
- Drag & drop or click to upload PDF/DOCX files
- AI processes and structures your document
- View parsing results and section count

### 2. Edit Document
- Use natural language to describe changes:
  - "Set the loan amount to $500,000"
  - "Change the interest rate to 5.5%"
  - "Update the borrower name to John Smith"
- Click suggested edits or type custom queries
- View edit history and document statistics

### 3. Preview Changes
- Review all edits with diff highlighting
- Accept or reject changes individually
- View full content previews in modal dialogs
- Generate final document when ready

### 4. Download Results
- **PDF**: Professional formatted document
- **Markdown**: Human-readable text format
- **JSON**: Structured data format
- Toggle between formatted view and source code

## API Integration

The frontend communicates with the backend via these endpoints:

- `POST /upload_template` - Upload document
- `GET /document/updated` - Get current document state
- `POST /edit/query` - Apply natural language edits
- `POST /edits/resolve` - Accept/reject specific edits
- `POST /generate` - Generate final document
- `GET /agreement.pdf` - Download PDF

## Component Architecture

```
src/
├── components/
│   ├── TemplateUploader.tsx    # File upload with drag & drop
│   ├── DocumentEditor.tsx      # Natural language editor
│   ├── DocumentPreview.tsx     # Diff preview and edit resolution
│   └── FinalizedOutput.tsx     # Final document display and download
├── services/
│   └── api.ts                  # API service layer
├── types/
│   └── Document.ts             # TypeScript interfaces
└── App.tsx                     # Main application with routing
```

## Styling & Theme

The app uses a custom Material-UI theme with:
- **Primary Color**: Blue (#1976d2)
- **Background**: Light gray (#f5f5f5)
- **Border Radius**: 12px for modern look
- **Shadows**: Subtle depth with custom shadow system
- **Typography**: Clean, readable font hierarchy

## Key Features Detail

### Natural Language Processing
- Interprets queries like "change X to Y"
- Automatically identifies placeholders in document
- Shows replacement count and affected sections

### Diff Visualization
- Red text for removed content
- Green text for added content
- Truncated previews with full-text modals
- Status indicators (pending, accepted, rejected)

### Document Structure
- Hierarchical section display with accordions
- Expandable/collapsible content areas
- Section numbering and titles preserved
- Subsection support with proper indentation

### Export Options
- **PDF Download**: Direct download of generated PDF
- **Markdown Export**: Clean, formatted text file
- **JSON Export**: Structured data for further processing
- **Copy to Clipboard**: Quick markdown copying

## Development

### Available Scripts

- `npm start` - Run development server
- `npm build` - Build for production
- `npm test` - Run test suite
- `npm eject` - Eject from Create React App

### Environment Variables

Create a `.env` file for custom configuration:

```env
REACT_APP_API_URL=http://localhost:8000
```

### Proxy Configuration

The app uses a proxy to the backend API (configured in `package.json`):

```json
"proxy": "http://localhost:8000"
```

## Browser Support

- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## Contributing

1. Follow TypeScript best practices
2. Use Material-UI components consistently  
3. Maintain responsive design principles
4. Add proper error handling
5. Include loading states for async operations

## License

This project is part of the Policy Doc Writer system.