import React, { useState, useRef, useEffect } from 'react';
import {
  Box,
  Paper,
  Typography,
  TextField,
  IconButton,
  Button,
  CircularProgress,
  Chip,
  Card,
  CardContent,
  Divider,
  Fade,
  Zoom,
  useTheme,
  alpha,
  Avatar,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
} from '@mui/material';
import {
  Send,
  Check,
  Close,
  SmartToy,
  Person,
  Edit,
  AutoAwesome,
  Visibility,
  CheckCircle,
  Cancel,
  Pending,
  Add,
} from '@mui/icons-material';
import { DocumentData, Section, EditableContent } from '../types/Document';
import { apiService } from '../services/api';

interface EnhancedLiveEditorProps {
  document: DocumentData;
  onDocumentUpdate: (doc: DocumentData) => void;
  onNextStep: () => void;
  isGenerating: boolean;
  runId?: number;
}

interface ChatMessage {
  id: string;
  type: 'user' | 'assistant';
  content: string;
  timestamp: Date;
  status?: 'processing' | 'completed' | 'error';
}

const HighlightedContent: React.FC<{
  content: string | EditableContent | undefined | null;
  onAccept: (oldC: string, newC: string, chunkId?: string) => void;
  onReject: (oldC: string, newC: string, chunkId?: string) => void;
  autoFocus?: boolean;
}> = ({ content, onAccept, onReject, autoFocus }) => {
  const theme = useTheme();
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
      <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap', lineHeight: 1.8, color: 'text.primary' }}>
        {text}
      </Typography>
    );
  }

  const editable = content as EditableContent;
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'accepted': return theme.palette.success.main;
      case 'rejected': return theme.palette.error.main;
      default: return theme.palette.warning.main;
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'accepted': return <CheckCircle sx={{ fontSize: 16 }} />;
      case 'rejected': return <Cancel sx={{ fontSize: 16 }} />;
      default: return <Pending sx={{ fontSize: 16 }} />;
    }
  };

  return (
    <Zoom in timeout={300}>
      <Card
        ref={ref}
        sx={{
          border: `2px solid ${alpha(getStatusColor(editable.status), 0.3)}`,
          backgroundColor: alpha(getStatusColor(editable.status), 0.05),
          transition: 'all 0.3s ease',
          '&:hover': {
            boxShadow: theme.shadows[4],
          },
        }}
      >
        <CardContent sx={{ p: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', mb: 2 }}>
            <Chip
              icon={getStatusIcon(editable.status)}
              label={editable.status.toUpperCase()}
              size="small"
              sx={{
                backgroundColor: alpha(getStatusColor(editable.status), 0.1),
                color: getStatusColor(editable.status),
                fontWeight: 600,
                textTransform: 'capitalize',
              }}
            />
          </Box>

          <Box sx={{ mb: 2 }}>
            <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, mb: 1, display: 'block' }}>
              ORIGINAL
            </Typography>
            <Paper
              sx={{
                p: 2,
                backgroundColor: alpha(theme.palette.error.main, 0.05),
                border: `1px solid ${alpha(theme.palette.error.main, 0.2)}`,
              }}
            >
              <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap', color: theme.palette.error.dark }}>
                {editable.old_content}
              </Typography>
            </Paper>
          </Box>

          <Box sx={{ mb: 3 }}>
            <Typography variant="caption" color="text.secondary" sx={{ fontWeight: 600, mb: 1, display: 'block' }}>
              PROPOSED CHANGE
            </Typography>
            <Paper
              sx={{
                p: 2,
                backgroundColor: alpha(theme.palette.success.main, 0.05),
                border: `1px solid ${alpha(theme.palette.success.main, 0.2)}`,
              }}
            >
              <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap', color: theme.palette.success.dark }}>
                {editable.new_content}
              </Typography>
            </Paper>
          </Box>

          {editable.status === 'pending' && (
            <Box sx={{ display: 'flex', gap: 2 }}>
              <Button
                variant="contained"
                color="success"
                startIcon={<Check />}
                onClick={() => onAccept(editable.old_content, editable.new_content, editable.chunk_id)}
                sx={{ flex: 1, fontWeight: 600 }}
              >
                Accept Change
              </Button>
              <Button
                variant="contained"
                color="error"
                startIcon={<Close />}
                onClick={() => onReject(editable.old_content, editable.new_content, editable.chunk_id)}
                sx={{ flex: 1, fontWeight: 600 }}
              >
                Reject Change
              </Button>
            </Box>
          )}
        </CardContent>
      </Card>
    </Zoom>
  );
};

const renderSection = (
  section: Section,
  idx: number,
  onAccept: (oldC: string, newC: string, chunkId?: string) => void,
  onReject: (oldC: string, newC: string, chunkId?: string) => void,
  focusAnchor?: { old: string; newer: string },
  depth = 0
) => {
  const c = section.content as any;
  const isEditable = typeof c !== 'string' && c && typeof c === 'object' && 'old_content' in c && 'new_content' in c;
  const autoFocus = Boolean(isEditable && focusAnchor && c.old_content === focusAnchor.old && c.new_content === focusAnchor.newer);

  return (
    <Box key={`${depth}-${idx}`} sx={{ mb: 4 }}>
      {(section.title || section.section_number) && (
        <Typography
          variant="body1"
          sx={{
            mb: 2,
            fontWeight: 400,
            color: 'text.primary',
            pl: depth * 2,
            fontSize: depth === 0 ? '1.1rem' : '1rem',
          }}
        >
          {section.section_number ? `${section.section_number} ` : ''}{section.title}
        </Typography>
      )}
      
      <Box sx={{ pl: depth * 2 }}>
        <HighlightedContent 
          content={section.content as any} 
          onAccept={onAccept} 
          onReject={onReject} 
          autoFocus={autoFocus} 
        />
      </Box>
      
      {section.subsections && section.subsections.map((sub, i) => 
        renderSection(sub, i, onAccept, onReject, focusAnchor, depth + 1)
      )}
    </Box>
  );
};

const EnhancedLiveEditor: React.FC<EnhancedLiveEditorProps> = ({
  document,
  onDocumentUpdate,
  onNextStep,
  isGenerating,
  runId,
}) => {
  const theme = useTheme();
  const [query, setQuery] = useState('');
  const dataFileRef = useRef<HTMLInputElement | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [lastChange, setLastChange] = useState<{ old: string; newer: string } | undefined>();
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [showPreview, setShowPreview] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [chatMessages]);

  const addMessage = (message: Omit<ChatMessage, 'id' | 'timestamp'>) => {
    const newMessage: ChatMessage = {
      ...message,
      id: Date.now().toString(),
      timestamp: new Date(),
    };
    setChatMessages(prev => [...prev, newMessage]);
    return newMessage.id;
  };

  const updateMessage = (id: string, updates: Partial<ChatMessage>) => {
    setChatMessages(prev => prev.map(msg => msg.id === id ? { ...msg, ...updates } : msg));
  };

  const handleApply = async () => {
    if (!query.trim()) return;
    const userMessageId = addMessage({
      type: 'user',
      content: query.trim(),
    });

    const assistantMessageId = addMessage({
      type: 'assistant',
      content: 'Processing your request...',
      status: 'processing',
    });

    setIsLoading(true);
    
    try {
      const result = runId 
        ? await apiService.applyEditForRun(runId, { query: query.trim(), backup: true })
        : await apiService.applyEdit({ query: query.trim(), backup: true });
      const updatedDoc = runId
        ? await apiService.getUpdatedDocumentForRun(runId)
        : await apiService.getUpdatedDocument();
    
      if (result.clarification && result.replacements === 0) {
        const lines = [result.clarification.message]
          .concat(
            (result.clarification.candidates || []).map((c, i) => {
              const prefix = c.section_number ? `${c.section_number} ` : '';
              const title = c.title ? `(${c.title})` : '';
              return `${i + 1}. ${prefix}${title} — ${c.sentence}`;
            })
          );
        updateMessage(assistantMessageId, { content: lines.join('\n'), status: 'completed' });
      } else {
        updateMessage(assistantMessageId, { content: `Applied ${result.replacements} change(s) to "${result.field}" with value "${result.value}"`, status: 'completed' });
      }
      
      onDocumentUpdate(updatedDoc);
      setLastChange(undefined);
      setQuery('');
    } catch (error) {
      updateMessage(assistantMessageId, {
        content: `Error: ${error instanceof Error ? error.message : 'Failed to apply changes'}`,
        status: 'error',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleResolve = async (status: 'accepted' | 'rejected', oldC: string, newC: string, chunkId?: string) => {
    try {
      if (runId) {
        await apiService.resolveEditForRun(runId, oldC, newC, status, chunkId);
      } else {
        await apiService.resolveEdit(oldC, newC, status);
      }
      const updatedDoc = runId
        ? await apiService.getUpdatedDocumentForRun(runId)
        : await apiService.getUpdatedDocument();
      onDocumentUpdate(updatedDoc);
      
      addMessage({
        type: 'assistant',
        content: `Change ${status} successfully.`,
        status: 'completed',
      });
    } catch (error) {
      addMessage({
        type: 'assistant',
        content: `Error: Failed to ${status} change`,
        status: 'error',
      });
    }
  };

  const getPendingChangesCount = () => {
    let count = 0;
    const countInSection = (section: Section) => {
      const content = section.content as any;
      if (content && typeof content === 'object' && content.status === 'pending') {
        count++;
      }
      section.subsections?.forEach(countInSection);
    };
    document.sections?.forEach(countInSection);
    return count;
  };

  const pendingCount = getPendingChangesCount();

  return (
    <Box sx={{ display: 'flex', height: '80vh', gap: 3 }}>
      {/* Document Preview */}
      <Box sx={{ flex: 2, display: 'flex', flexDirection: 'column' }}>
        <Paper sx={{ p: 3, mb: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
            <Typography variant="h5" sx={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 1 }}>
              <Edit color="primary" />
              Document Preview
            </Typography>
            <Box sx={{ display: 'flex', gap: 1 }}>
              {pendingCount > 0 && (
                <Chip
                  label={`${pendingCount} pending`}
                  color="warning"
                  size="small"
                  icon={<Pending />}
                />
              )}
              <Button
                variant="outlined"
                size="small"
                startIcon={<Visibility />}
                onClick={() => setShowPreview(!showPreview)}
              >
                {showPreview ? 'Hide' : 'Show'} Preview
              </Button>
            </Box>
          </Box>
          <Divider />
        </Paper>

        <Paper sx={{ flex: 1, overflow: 'auto', p: 3 }}>
          {document?.sections?.map((s, i) => renderSection(
            s, 
            i, 
            (oldC, newC, chunkId) => handleResolve('accepted', oldC, newC, chunkId), 
            (oldC, newC, chunkId) => handleResolve('rejected', oldC, newC, chunkId), 
            lastChange
          ))}
        </Paper>

        {/* Generate Button */}
        <Paper sx={{ p: 2, mt: 2 }}>
          <Box sx={{ display: 'flex', justifyContent: 'center' }}>
            <Button
              variant="contained"
              size="large"
              startIcon={isGenerating ? <CircularProgress size={20} /> : <AutoAwesome />}
              onClick={onNextStep}
              disabled={isGenerating || pendingCount > 0}
              sx={{
                px: 4,
                py: 1.5,
                fontWeight: 600,
                fontSize: '1.1rem',
              }}
            >
              {isGenerating ? 'Generating Document...' : 'Generate Final Document'}
            </Button>
          </Box>
          {pendingCount > 0 && (
            <Typography variant="caption" color="text.secondary" sx={{ display: 'block', textAlign: 'center', mt: 1 }}>
              Please review and accept/reject all pending changes before generating
            </Typography>
          )}
        </Paper>
      </Box>

      {/* Chat Interface */}
      <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        <Paper sx={{ p: 3, mb: 2 }}>
          <Typography variant="h6" sx={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 1 }}>
            <SmartToy color="primary" />
            AI Assistant
          </Typography>
          <Typography variant="body2" color="text.secondary">
            Describe the changes you want to make using natural language
          </Typography>
        </Paper>

        {/* Chat Messages */}
        <Paper sx={{ flex: 1, overflow: 'auto', mb: 2 }}>
          <List sx={{ p: 2 }}>
            {chatMessages.length === 0 ? (
              <Box sx={{ textAlign: 'center', py: 4, color: 'text.secondary' }}>
                <SmartToy sx={{ fontSize: 48, mb: 2, opacity: 0.5 }} />
                <Typography variant="body2">
                  Start a conversation! Try something like:
                </Typography>
                <Typography variant="body2" sx={{ fontStyle: 'italic', mt: 1 }}>
                  "Set the loan amount to $500,000"
                </Typography>
              </Box>
            ) : (
              chatMessages.map((message) => (
                <Fade in key={message.id} timeout={300}>
                  <ListItem
                    sx={{
                      flexDirection: 'column',
                      alignItems: message.type === 'user' ? 'flex-end' : 'flex-start',
                      mb: 2,
                    }}
                  >
                    <Box
                      sx={{
                        display: 'flex',
                        alignItems: 'flex-start',
                        gap: 1,
                        maxWidth: '85%',
                        flexDirection: message.type === 'user' ? 'row-reverse' : 'row',
                      }}
                    >
                      <Avatar
                        sx={{
                          bgcolor: message.type === 'user' ? theme.palette.primary.main : theme.palette.secondary.main,
                          width: 32,
                          height: 32,
                        }}
                      >
                        {message.type === 'user' ? <Person sx={{ fontSize: 18 }} /> : <SmartToy sx={{ fontSize: 18 }} />}
                      </Avatar>
                      
                      <Paper
                        sx={{
                          p: 2,
                          backgroundColor: message.type === 'user' 
                            ? theme.palette.primary.main 
                            : alpha(theme.palette.background.paper, 0.8),
                          color: message.type === 'user' ? 'white' : 'text.primary',
                          borderRadius: 2,
                          ...(message.status === 'error' && {
                            backgroundColor: alpha(theme.palette.error.main, 0.1),
                            borderLeft: `4px solid ${theme.palette.error.main}`,
                          }),
                        }}
                      >
                        <Typography variant="body2" sx={{ whiteSpace: 'pre-wrap' }}>
                          {message.content}
                        </Typography>
                        {message.status === 'processing' && (
                          <CircularProgress size={16} sx={{ ml: 1 }} />
                        )}
                      </Paper>
                    </Box>
                    
                    <Typography variant="caption" color="text.secondary" sx={{ mt: 0.5, px: 1 }}>
                      {message.timestamp.toLocaleTimeString()}
                    </Typography>
                  </ListItem>
                </Fade>
              ))
            )}
            <div ref={chatEndRef} />
          </List>
        </Paper>

        {/* Chat Input */}
        <Paper sx={{ p: 2 }}>
          <Box sx={{ display: 'flex', gap: 1, alignItems: 'center' }}>
            <TextField
              fullWidth
              multiline
              maxRows={3}
              placeholder="Type your instruction here... e.g., 'set the loan amount to $500,000'"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && !e.shiftKey) {
                  e.preventDefault();
                  handleApply();
                }
              }}
              variant="outlined"
              size="small"
              sx={{
                '& .MuiOutlinedInput-root': {
                  borderRadius: 2,
                },
              }}
            />
            {/* Hidden input for data file upload */}
            <input
              type="file"
              ref={dataFileRef}
              accept=".pdf,.doc,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/msword,text/plain,application/json"
              style={{ display: 'none' }}
              onChange={async (e) => {
                const file = e.target.files?.[0];
                if (!file || !runId) return;
                const id = addMessage({ type: 'assistant', content: 'Mapping data to placeholders...', status: 'processing' });
                try {
                  const result = await apiService.uploadDataAndMapForRun(runId, file);
                  const summary = [
                    `Mapped ${result.items.length} item(s), total replacements: ${result.total_replacements}`,
                    ...result.items.map((it, i) => `${i + 1}. ${it.query || ''} — ${it.replacements ?? 0} change(s)`).filter(Boolean),
                  ].join('\n');
                  updateMessage(id, { content: summary, status: 'completed' });
                  const updatedDoc = await apiService.getUpdatedDocumentForRun(runId);
                  onDocumentUpdate(updatedDoc);
                } catch (err: any) {
                  updateMessage(id, { content: `Error: ${err?.message || 'Failed to map data'}`, status: 'error' });
                } finally {
                  if (dataFileRef.current) dataFileRef.current.value = '' as any;
                }
              }}
            />
            <IconButton
              color="primary"
              aria-label="upload data file"
              onClick={() => dataFileRef.current?.click()}
              sx={{
                border: '1px solid',
                borderColor: 'divider',
                borderRadius: 2,
              }}
              title="Upload data file"
            >
              <Add />
            </IconButton>
            <IconButton
              color="primary"
              onClick={handleApply}
              disabled={isLoading || !query.trim()}
              sx={{
                bgcolor: theme.palette.primary.main,
                color: 'white',
                '&:hover': {
                  bgcolor: theme.palette.primary.dark,
                },
                '&.Mui-disabled': {
                  bgcolor: theme.palette.action.disabled,
                  color: theme.palette.action.disabledBackground,
                },
              }}
            >
              {isLoading ? <CircularProgress size={20} color="inherit" /> : <Send />}
            </IconButton>
          </Box>
          <Typography variant="caption" color="text.secondary" sx={{ mt: 1, display: 'block' }}>
            Press Enter to send, Shift+Enter for new line
          </Typography>
        </Paper>
      </Box>
    </Box>
  );
};

export default EnhancedLiveEditor;
