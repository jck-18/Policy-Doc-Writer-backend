export interface Section {
  section_number?: string;
  title?: string;
  type?: string;
  content: string | EditableContent;
  subsections?: Section[];
}

export interface EditableContent {
  old_content: string;
  new_content: string;
  status: EditStatus;
  chunk_id?: string;
}

export type EditStatus = 'pending' | 'accepted' | 'rejected';

export interface DocumentData {
  sections: Section[];
  edit_metadata?: {
    queries: Array<{
      query: string;
      field: string;
      value: string;
      timestamp: string;
      replacements: number;
    }>;
  };
}

export interface UploadResponse {
  message: string;
  sections: number;
}

export interface EditResponse {
  message: string;
  field: string;
  value: string;
  replacements: number;
  output: string;
  clarification?: {
    message: string;
    candidates: Array<{
      section_number?: string;
      title?: string;
      sentence: string;
      placeholders: string[];
    }>;
  };
}

export interface ResolveEditRequest {
  old_content: string;
  new_content: string;
  status: EditStatus;
  chunk_id?: string;
}

export interface GenerateResponse {
  message: string;
  final_json: string;
  pdf_rendered: boolean;
  pdf_path?: string;
}

export interface EditRequest {
  query: string;
  backup?: boolean;
}