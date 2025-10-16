# Policy Doc Writer - Frontend UI

## Overview

The Policy Doc Writer frontend provides a modern, professional interface for creating and editing policy documents using AI-powered natural language processing.

## User Journey

### 1. Landing Page
- **Beautiful welcome screen** with gradient backgrounds and modern design
- **Document type selection** with three main categories:
  - **Loan Agreement** (Blue theme) - For financial loan documents
  - **Insurance Policy** (Green theme) - For insurance coverage documents  
  - **Onboarding Documents** (Orange theme) - For customer onboarding flows
- **Feature highlights** showing the AI-powered capabilities
- **How it works** section explaining the 3-step process

### 2. Editor Page
The editor follows a guided 3-step workflow:

#### Step 1: Upload Document
- **Drag & drop interface** for PDF/DOCX files
- **Visual feedback** during upload process
- **Error handling** with clear error messages
- **File type validation** (PDF, DOCX only)

#### Step 2: Edit Content
- **Split-screen layout**:
  - **Left side**: Document preview with highlighted changes
  - **Right side**: AI chat interface
- **Modern chat interface** with:
  - User and AI message bubbles
  - Typing indicators and status messages
  - Message timestamps
  - Natural language input with suggestions
- **Enhanced document preview** with:
  - Visual diff highlighting (red for old, green for new)
  - Accept/Reject buttons for each change
  - Pending changes counter
  - Section-based organization
- **Real-time updates** as changes are applied

#### Step 3: Generate & Export
- **Success confirmation** with checkmark animation
- **PDF download** with proper filename based on document type
- **Option to go back** and make additional changes

## Key Features

### Modern Design System
- **Material-UI v5** with custom theme
- **Gradient backgrounds** and modern color palette
- **Smooth animations** and transitions
- **Responsive design** for all screen sizes
- **Professional typography** with Inter font family

### Enhanced UX
- **Progress stepper** showing current step
- **Visual feedback** for all user actions
- **Loading states** with spinners and progress indicators
- **Error handling** with user-friendly messages
- **Keyboard shortcuts** (Enter to send, Shift+Enter for new line)

### AI-Powered Editing
- **Natural language processing** for document changes
- **Visual diff rendering** showing before/after content
- **Granular accept/reject** for individual changes
- **Chat-based interaction** with the AI assistant
- **Context-aware suggestions** and help text

### Document Management
- **Multi-format support** (PDF, DOCX)
- **Document type awareness** with themed UI
- **Version tracking** with backup capabilities
- **Final PDF generation** and download

## Technical Implementation

### Components Structure
```
src/
├── components/
│   ├── LandingPage.tsx          # Main landing page
│   ├── EditorPage.tsx           # Main editor workflow
│   ├── EnhancedLiveEditor.tsx   # Split-screen editor
│   └── LiveEditorView.tsx       # Legacy component (kept for reference)
├── services/
│   └── api.ts                   # Enhanced API service
├── types/
│   └── Document.ts              # TypeScript definitions
└── App.tsx                      # Main app with routing
```

### Routing
- `/` - Landing page with document type selection
- `/editor` - Main editing workflow (receives document type via state)

### API Integration
- Enhanced API service with document type support
- Error handling and retry logic
- File upload with progress tracking
- Real-time document updates

## Development

### Prerequisites
- Node.js 16+
- React 18+
- Material-UI v5
- React Router v6

### Running the Application
```bash
cd frontend
npm install
npm start
```

The application will be available at `http://localhost:3000`

### Backend Requirements
The frontend expects the backend API to be running on `http://localhost:8000` (configurable via `REACT_APP_API_URL`).

## Future Enhancements

- **Document templates** for each document type
- **Collaborative editing** with multiple users
- **Document history** and version control
- **Advanced AI suggestions** and auto-completion
- **Custom branding** and white-label options
- **Mobile app** version
- **Offline editing** capabilities
