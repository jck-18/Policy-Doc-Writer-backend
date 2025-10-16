import axios from 'axios';
import {
  DocumentData,
  UploadResponse,
  EditResponse,
  ResolveEditRequest,
  GenerateResponse,
  EditRequest,
  EditStatus,
  Section
} from '../types/Document';

const BASE_URL = process.env.REACT_APP_API_URL || '';

const api = axios.create({
  baseURL: BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const apiService = {
  // ===== RUN MANAGEMENT =====
  
  // Shim: upload and process a PDF (creates a run internally)
  uploadAndProcess: async (
    file: File,
    description?: string
  ): Promise<{ run_id: number; label: string }> => {
    const form = new FormData();
    form.append('file', file);
    if (description) form.append('description', description);
    const response = await api.post('/process/pdf', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    // Backend returns RunInfo with run_id like "run_3"
    const runInfo = response.data as { run_id: string };
    const numericId = parseInt((runInfo.run_id || '').split('_').pop() || '0', 10);
    return { run_id: numericId, label: `Run ${numericId}` };
  },

  // Create a new run
  createRun: async (label?: string): Promise<{ run_id: number; label: string }> => {
    // Not supported by backend; emulate by returning next id from list
    const { runs } = await apiService.listRuns();
    const next = (runs?.[0] || 0) + 1;
    return { run_id: next, label: label || `Run ${next}` };
  },

  // Prepare a built-in template (no upload), returns new run
  prepareTemplate: async (documentType: string): Promise<{ message: string; run_id: number; sections: number; template: string; document_type: string }> => {
    const response = await api.post(`/templates/${documentType}/prepare`);
    return response.data;
  },

  // Prepare a built-in template inside a specific run
  prepareTemplateForRun: async (runId: number, documentType: string): Promise<{ message: string; run_id: number; sections: number; template: string; document_type: string }> => {
    const response = await api.post(`/runs/${runId}/templates/${documentType}/prepare`);
    return response.data;
  },

  // Create a new run with document type
  createRunWithType: async (documentType: string, label?: string): Promise<{ run_id: number; label: string }> => {
    const response = await api.post('/runs', { 
      label: label || `${documentType} - ${new Date().toLocaleDateString()}`,
      document_type: documentType 
    });
    return response.data;
  },

  // List all runs
  listRuns: async (): Promise<{ runs: number[]; latest: number | null }> => {
    const response = await api.get('/runs');
    const items = (response.data || []) as Array<{ run_id: string; created_at?: string }>;
    const runs = items
      .map(r => parseInt((r.run_id || '').split('_').pop() || '0', 10))
      .filter(n => !isNaN(n))
      .sort((a, b) => b - a);
    const latest = runs.length > 0 ? runs[0] : null;
    return { runs, latest };
  },

  // Get run status
  getRunStatus: async (runId: number): Promise<any> => {
    const runKey = `run_${runId}`;
    const response = await api.get(`/runs/${runKey}/status`);
    const data = response.data || {};
    // Build minimal structure expected by UI
    return {
      ...data,
      meta: { created: Math.floor(Date.now() / 1000) },
      stages: {
        upload: { exists: true },
        parsed: { exists: true },
        edited: { exists: true },
        finalized: { exists: true },
        pdf: { exists: false },
      },
      edit_stats: { total: 0, pending: 0, accepted: 0, rejected: 0 },
    };
  },

  // ===== RUN-SPECIFIC ENDPOINTS =====

  // Upload template file to specific run
  uploadTemplateForRun: async (runId: number, file: File): Promise<UploadResponse> => {
    // Backend does not support run-scoped upload; use unified /process/pdf
    await apiService.uploadAndProcess(file, `Upload for run ${runId}`);
    return { message: 'Uploaded and processing started', sections: 0 };
  },

  // Get raw document for specific run
  getRawDocumentForRun: async (runId: number): Promise<DocumentData> => {
    const runKey = `run_${runId}`;
    const response = await api.get(`/runs/${runKey}/document`);
    const data = response.data || {};
    const sections: Section[] = data.sections || [];
    return { sections };
  },

  // Get updated document for specific run
  getUpdatedDocumentForRun: async (runId: number): Promise<DocumentData> => {
    const runKey = `run_${runId}`;
    const response = await api.get(`/runs/${runKey}/document?show_pending=true`);
    const data = response.data || {};
    const sections: Section[] = data.sections || [];
    return { sections };
  },

  // Apply natural language edit to specific run
  applyEditForRun: async (runId: number, request: EditRequest): Promise<EditResponse> => {
    const runKey = `run_${runId}`;
    const response = await api.post('/edit/text', {
      run_id: runKey,
      instruction: request.query,
    });
    const result = response.data as any;
    return {
      message: 'Edit applied',
      field: 'text',
      value: request.query,
      replacements: (result?.edit_suggestions?.edits || []).length,
      output: result?.final_path || '',
    };
  },

  // Apply multiple natural language edits to specific run
  applyEditBatchForRun: async (
    runId: number,
    queries: string[],
    backup?: boolean
  ): Promise<{ message: string; items: any[]; total_replacements: number; output: string }> => {
    const response = await api.post(`/runs/${runId}/edit/batch`, { queries, backup: Boolean(backup) });
    return response.data;
  },

  // Resolve edit for specific run
  resolveEditForRun: async (runId: number, oldContent: string, newContent: string, status: EditStatus, chunkId?: string): Promise<{ message: string; status: string }> => {
    const request: ResolveEditRequest = {
      old_content: oldContent,
      new_content: newContent,
      status,
      chunk_id: chunkId
    };
    const runKey = `run_${runId}`;
    const response = await api.post(`/runs/${runKey}/edits/resolve`, request);
    return response.data;
  },

  // Generate final document for specific run
  generateFinalForRun: async (runId: number): Promise<GenerateResponse> => {
    const runKey = `run_${runId}`;
    // Try to get latest version; fallback to assembling original chunks
    let latest: string | undefined = undefined;
    try {
      const latestResp = await api.get(`/runs/${runKey}/latest-version`);
      latest = latestResp.data?.latest_version;
    } catch {
      latest = undefined;
    }
    const assembleResp = await api.post('/assemble/pdf', {
      run_id: runKey,
      version: latest,
    });
    const payload = assembleResp.data || {};
    return {
      message: payload.message || 'Assembled',
      final_json: '',
      pdf_rendered: true,
      pdf_path: payload.download_url,
    };
  },

  // Download PDF for specific run
  downloadPdfForRun: async (runId: number): Promise<Blob> => {
    const runKey = `run_${runId}`;
    const list = await api.get(`/runs/${runKey}/output`);
    const files: Array<{ filename: string; download_url: string }> = list.data?.files || [];
    const pdf = files.find(f => f.filename.toLowerCase().endsWith('.pdf')) || files[0];
    if (!pdf) throw new Error('No output files found');
    const resp = await api.get(pdf.download_url, { responseType: 'blob' });
    return resp.data;
  },

  // Download JSON for specific run
  downloadJsonForRun: async (runId: number): Promise<Blob> => {
    const response = await api.get(`/runs/${runId}/finalized.json`, {
      responseType: 'blob',
    });
    return response.data;
  },

  // Upload data document for auto-mapping (PDF/DOCX/TXT/JSON)
  uploadDataAndMapForRun: async (
    runId: number,
    file: File
  ): Promise<{ message: string; items: any[]; total_replacements: number; output: string }> => {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post(`/runs/${runId}/data_upload/map`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  },

  // ===== LEGACY ENDPOINTS (use latest run) =====

  // Upload template file
  uploadTemplate: async (file: File, documentType?: string): Promise<UploadResponse> => {
    const formData = new FormData();
    formData.append('file', file);
    if (documentType) {
      formData.append('document_type', documentType);
    }

    const response = await api.post('/upload_template', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  // Get raw document (original parsed JSON)
  getRawDocument: async (): Promise<DocumentData> => {
    const response = await api.get('/document/raw');
    return response.data;
  },

  // Get updated document (with pending edits)
  getUpdatedDocument: async (): Promise<DocumentData> => {
    const response = await api.get('/document/updated');
    return response.data;
  },

  // Apply natural language edit
  applyEdit: async (request: EditRequest): Promise<EditResponse> => {
    const response = await api.post('/edit/query', request);
    return response.data;
  },

  // Resolve edit (accept/reject)
  resolveEdit: async (oldContent: string, newContent: string, status: EditStatus): Promise<{ message: string; status: string }> => {
    const request: ResolveEditRequest = {
      old_content: oldContent,
      new_content: newContent,
      status,
    };
    const response = await api.post('/edits/resolve', request);
    return response.data;
  },

  // Generate final document and PDF
  generateFinal: async (): Promise<GenerateResponse> => {
    const response = await api.post('/generate');
    return response.data;
  },

  // Download generated PDF
  downloadPdf: async (): Promise<Blob> => {
    const response = await api.get('/agreement.pdf', {
      responseType: 'blob',
    });
    return response.data;
  },

  // Download finalized JSON
  downloadJson: async (): Promise<Blob> => {
    const response = await api.get('/finalized_output.json', {
      responseType: 'blob',
    });
    return response.data;
  },
};

// Add request/response interceptors for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 404) {
      throw new Error('Resource not available yet. Please try again.');
    }
    if (error.response?.status === 500) {
      throw new Error(error.response?.data?.detail || 'Internal server error occurred.');
    }
    if (error.response?.status === 400) {
      throw new Error(error.response?.data?.detail || 'Invalid request.');
    }
    throw new Error(error.message || 'An unexpected error occurred.');
  }
);