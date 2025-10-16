import React, { useEffect, useRef, useState } from 'react';
import { Box, Paper, Typography, TextField, IconButton, Button, CircularProgress } from '@mui/material';
import { Send, Check, Close } from '@mui/icons-material';
import { DocumentData, Section, EditableContent } from '../types/Document';
import { apiService } from '../services/api';

const HighlightedContent: React.FC<{
  content: string | EditableContent | undefined | null;
  onAccept: (oldC: string, newC: string) => void;
  onReject: (oldC: string, newC: string) => void;
  autoFocus?: boolean;
}> = ({ content, onAccept, onReject, autoFocus }) => {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (autoFocus && ref.current) {
      ref.current.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [autoFocus]);

  const isEditable = typeof content !== 'string' && content !== null && typeof content === 'object' &&
    'old_content' in (content as any) && 'new_content' in (content as any);

  if (!isEditable) {
    const text = typeof content === 'string' ? content : '';
    return (
      <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap', lineHeight: 1.7 }}>{text}</Typography>
    );
  }

  const editable = content as EditableContent;

  return (
    <Box ref={ref} sx={{ p: 1, border: '1px solid', borderColor: 'divider', borderRadius: 1, bgcolor: 'background.paper' }}>
      <Typography variant="caption" color="text.secondary">Changed</Typography>
      <Box sx={{ mt: 0.5 }}>
        <Typography variant="body2" sx={{ color: 'error.main', whiteSpace: 'pre-wrap' }}>
          - {editable.old_content}
        </Typography>
        <Typography variant="body2" sx={{ color: 'success.main', whiteSpace: 'pre-wrap' }}>
          + {editable.new_content}
        </Typography>
      </Box>
      <Box sx={{ mt: 1, display: 'flex', gap: 1 }}>
        <Button size="small" variant="contained" color="success" startIcon={<Check />} onClick={() => onAccept(editable.old_content, editable.new_content)}>Accept</Button>
        <Button size="small" variant="contained" color="error" startIcon={<Close />} onClick={() => onReject(editable.old_content, editable.new_content)}>Reject</Button>
      </Box>
    </Box>
  );
};

const renderSection = (
  section: Section,
  idx: number,
  onAccept: (oldC: string, newC: string) => void,
  onReject: (oldC: string, newC: string) => void,
  focusAnchor?: { old: string; newer: string }
) => {
  const c = section.content as any;
  const isEditable = typeof c !== 'string' && c && typeof c === 'object' && 'old_content' in c && 'new_content' in c;
  const autoFocus = Boolean(isEditable && focusAnchor && c.old_content === focusAnchor.old && c.new_content === focusAnchor.newer);

  return (
    <Box key={idx} sx={{ mb: 3 }}>
      {(section.title || section.section_number) && (
        <Typography variant="body1" sx={{ mb: 1, fontWeight: 400, fontSize: '1rem' }}>
          {section.section_number ? `${section.section_number} ` : ''}{section.title}
        </Typography>
      )}
      <HighlightedContent content={section.content as any} onAccept={onAccept} onReject={onReject} autoFocus={autoFocus} />
      {section.subsections && section.subsections.map((sub, i) => renderSection(sub, i, onAccept, onReject, focusAnchor))}
    </Box>
  );
};

const LiveEditorView: React.FC = () => {
  const [doc, setDoc] = useState<DocumentData | null>(null);
  const [query, setQuery] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [lastChange, setLastChange] = useState<{ old: string; newer: string } | undefined>();

  const load = async () => {
    try {
      const d = await apiService.getUpdatedDocument();
      setDoc(d);
    } catch {}
  };

  useEffect(() => { load(); }, []);

  const handleApply = async () => {
    if (!query.trim()) return;
    setIsLoading(true);
    try {
      await apiService.applyEdit({ query: query.trim(), backup: true });
      await load();
      setLastChange(undefined);
      setQuery('');
    } finally {
      setIsLoading(false);
    }
  };

  const handleResolve = async (status: 'accepted' | 'rejected', oldC: string, newC: string) => {
    try {
      await apiService.resolveEdit(oldC, newC, status);
      await load();
    } catch {}
  };

  return (
    <Box sx={{ display: 'flex', flexDirection: 'column', height: '100vh' }}>
      <Box sx={{ flex: 1, overflow: 'auto', p: 3, bgcolor: '#f7f7f7' }}>
        <Box sx={{ maxWidth: 900, mx: 'auto' }}>
          <Typography variant="h5" sx={{ mb: 2, fontWeight: 600 }}>Live Document</Typography>
          {doc?.sections?.map((s, i) => renderSection(s, i, (
            oldC, newC
          ) => handleResolve('accepted', oldC, newC), (
            oldC, newC
          ) => handleResolve('rejected', oldC, newC), lastChange))}
        </Box>
      </Box>

      <Paper sx={{ p: 2, borderTop: '1px solid', borderColor: 'divider' }}>
        <Box sx={{ maxWidth: 900, mx: 'auto', display: 'flex', gap: 1 }}>
          <TextField
            fullWidth
            placeholder="Type an instruction… e.g., set the loan amount to $500,000"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleApply(); } }}
          />
          <IconButton color="primary" onClick={handleApply} disabled={isLoading || !query.trim()}>
            {isLoading ? <CircularProgress size={20} /> : <Send />}
          </IconButton>
        </Box>
      </Paper>
    </Box>
  );
};

export default LiveEditorView;


