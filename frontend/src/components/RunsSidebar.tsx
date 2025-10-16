import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Button,
  Paper,
  List,
  ListItem,
  ListItemButton,
  ListItemText,
  ListItemIcon,
  IconButton,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Chip,
  CircularProgress,
  Alert,
  Divider,
  useTheme,
  alpha,
  Fade,
  Tooltip,
  Collapse,
} from '@mui/material';
import {
  Add,
  PlayArrow,
  History,
  CheckCircle,
  Warning,
  Error as ErrorIcon,
  Info,
  Refresh,
  ExpandMore,
  ExpandLess,
  Folder,
  FolderOpen,
} from '@mui/icons-material';
import { apiService } from '../services/api';

interface Run {
  id: number;
  label: string;
  created: number;
  status?: {
    uploaded_files: string[];
    stages: {
      upload: { exists: boolean; size?: number; modified?: number };
      parsed: { exists: boolean; size?: number; modified?: number };
      edited: { exists: boolean; size?: number; modified?: number };
      finalized: { exists: boolean; size?: number; modified?: number };
      pdf: { exists: boolean; size?: number; modified?: number };
    };
    edit_stats: {
      total: number;
      pending: number;
      accepted: number;
      rejected: number;
    };
  };
}

interface RunsSidebarProps {
  currentRunId?: number | null;
  onRunSelect: (runId: number) => void;
  width?: number;
}

const RunsSidebar: React.FC<RunsSidebarProps> = ({ currentRunId, onRunSelect, width = 300 }) => {
  const theme = useTheme();
  const [runs, setRuns] = useState<Run[]>([]);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [newRunLabel, setNewRunLabel] = useState('');
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expanded, setExpanded] = useState(true);
  const collapsedWidth = 64;

  useEffect(() => {
    loadRuns();
  }, []);

  const loadRuns = async () => {
    try {
      setLoading(true);
      setError(null);
      const { runs: runIds } = await apiService.listRuns();
      
      // Load detailed status for each run
      const runDetails = await Promise.all(
        runIds.map(async (id: number) => {
          try {
            const status = await apiService.getRunStatus(id);
            return {
              id,
              label: status.meta?.label || `run-${id}`,
              created: status.meta?.created || Date.now(),
              status,
            };
          } catch (err: unknown) {
            console.warn(`Failed to load status for run ${id}:`, err);
            return {
              id,
              label: `run-${id}`,
              created: Date.now(),
            };
          }
        })
      );

      // Sort by creation time (newest first)
      runDetails.sort((a, b) => b.created - a.created);
      setRuns(runDetails);
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? (err as Error).message : 'Failed to load runs';
      setError(errorMessage);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateRun = async () => {
    if (!newRunLabel.trim()) return;
    
    try {
      setCreating(true);
      const result = await apiService.createRun(newRunLabel.trim());
      await loadRuns(); // Refresh the list
      setCreateDialogOpen(false);
      setNewRunLabel('');
      onRunSelect(result.run_id);
    } catch (err: unknown) {
      const errorMessage = err instanceof Error ? (err as Error).message : 'Failed to create run';
      setError(errorMessage);
    } finally {
      setCreating(false);
    }
  };

  const getRunProgress = (run: Run) => {
    if (!run.status) return 0;
    const stages = run.status.stages;
    let completed = 0;
    const total = 5; // upload, parsed, edited, finalized, pdf
    
    if (stages.upload?.exists) completed++;
    if (stages.parsed?.exists) completed++;
    if (stages.edited?.exists) completed++;
    if (stages.finalized?.exists) completed++;
    if (stages.pdf?.exists) completed++;
    
    return (completed / total) * 100;
  };

  const getRunStatusColor = (run: Run) => {
    const progress = getRunProgress(run);
    if (progress === 100) return theme.palette.success.main;
    if (progress > 0) return theme.palette.warning.main;
    return theme.palette.grey[400];
  };

  const formatDate = (timestamp: number) => {
    const now = Date.now();
    const diff = now - (timestamp * 1000);
    const minutes = Math.floor(diff / 60000);
    const hours = Math.floor(diff / 3600000);
    const days = Math.floor(diff / 86400000);

    if (minutes < 60) return `${minutes}m ago`;
    if (hours < 24) return `${hours}h ago`;
    return `${days}d ago`;
  };

  return (
    <Paper
      sx={{
        width: expanded ? width : collapsedWidth,
        height: '100vh',
        borderRadius: 0,
        borderRight: 1,
        borderColor: 'divider',
        display: 'flex',
        flexDirection: 'column',
        backgroundColor: alpha(theme.palette.background.paper, 0.8),
        backdropFilter: 'blur(10px)',
      }}
    >
      {/* Header */}
      <Box sx={{ p: 2, borderBottom: 1, borderColor: 'divider' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <IconButton
              size="small"
              onClick={() => setExpanded(!expanded)}
              sx={{ color: 'text.secondary' }}
            >
              {expanded ? <ExpandLess /> : <ExpandMore />}
            </IconButton>
            <Typography variant="h6" sx={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 1 }}>
              {expanded ? <FolderOpen sx={{ fontSize: 20 }} /> : <Folder sx={{ fontSize: 20 }} />}
              {expanded && 'Runs'}
            </Typography>
          </Box>
          {expanded && (
            <Box sx={{ display: 'flex', gap: 0.5 }}>
              <Tooltip title="Refresh runs">
                <IconButton onClick={loadRuns} disabled={loading} size="small">
                  <Refresh sx={{ fontSize: 18 }} />
                </IconButton>
              </Tooltip>
              <Tooltip title="Create new run">
                <IconButton onClick={() => setCreateDialogOpen(true)} size="small">
                  <Add sx={{ fontSize: 18 }} />
                </IconButton>
              </Tooltip>
            </Box>
          )}
        </Box>
        {expanded && (
          <Typography variant="caption" color="text.secondary">
            {runs.length} run{runs.length !== 1 ? 's' : ''} available
          </Typography>
        )}
      </Box>

      {/* Content */}
      <Collapse in={expanded} timeout={200}>
        <Box sx={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>
          {/* Error Alert */}
          {error && (
            <Alert severity="error" sx={{ m: 1, mb: 0 }} onClose={() => setError(null)}>
              <Typography variant="caption">{error}</Typography>
            </Alert>
          )}

          {/* Runs List */}
          <Box sx={{ flex: 1, overflow: 'auto' }}>
            {loading ? (
              <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
                <CircularProgress size={24} />
              </Box>
            ) : runs.length === 0 ? (
              <Box sx={{ p: 2, textAlign: 'center' }}>
                <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
                  No runs found
                </Typography>
                <Button
                  variant="outlined"
                  size="small"
                  startIcon={<Add />}
                  onClick={() => setCreateDialogOpen(true)}
                  fullWidth
                >
                  Create First Run
                </Button>
              </Box>
            ) : (
              <List dense sx={{ py: 0 }}>
                {runs.map((run, index) => {
                  const progress = getRunProgress(run);
                  const isActive = run.id === currentRunId;
                  const statusColor = getRunStatusColor(run);
                  
                  return (
                    <React.Fragment key={run.id}>
                      <Fade in timeout={300 + index * 50}>
                        <ListItem disablePadding>
                          <ListItemButton
                            onClick={() => onRunSelect(run.id)}
                            selected={isActive}
                            sx={{
                              py: 1,
                              borderLeft: isActive ? `3px solid ${theme.palette.primary.main}` : '3px solid transparent',
                              '&.Mui-selected': {
                                backgroundColor: alpha(theme.palette.primary.main, 0.08),
                                '&:hover': {
                                  backgroundColor: alpha(theme.palette.primary.main, 0.12),
                                },
                              },
                            }}
                          >
                            <ListItemIcon sx={{ minWidth: 32 }}>
                              <Box
                                sx={{
                                  width: 8,
                                  height: 8,
                                  borderRadius: '50%',
                                  backgroundColor: statusColor,
                                }}
                              />
                            </ListItemIcon>
                            <ListItemText
                              primary={
                                <Typography variant="body2" sx={{ fontWeight: isActive ? 600 : 400 }}>
                                  Run {run.id}
                                </Typography>
                              }
                              secondary={
                                <Box sx={{ mt: 0.5 }}>
                                  <Typography variant="caption" color="text.secondary">
                                    #{run.id} • {formatDate(run.created)}
                                  </Typography>
                                  {/* Progress bar */}
                                  <Box sx={{ width: '100%', bgcolor: 'grey.200', borderRadius: 0.5, height: 3, mt: 0.5 }}>
                                    <Box
                                      sx={{
                                        width: `${progress}%`,
                                        bgcolor: statusColor,
                                        height: '100%',
                                        borderRadius: 0.5,
                                        transition: 'width 0.3s ease-in-out',
                                      }}
                                    />
                                  </Box>
                                  {/* Edit stats */}
                                  {run.status?.edit_stats && run.status.edit_stats.total > 0 && (
                                    <Box sx={{ display: 'flex', gap: 0.5, mt: 0.5 }}>
                                      {run.status.edit_stats.pending > 0 && (
                                        <Chip
                                          label={run.status.edit_stats.pending}
                                          size="small"
                                          color="warning"
                                          variant="outlined"
                                          sx={{ height: 16, fontSize: '0.6rem', '& .MuiChip-label': { px: 0.5 } }}
                                        />
                                      )}
                                      {run.status.edit_stats.accepted > 0 && (
                                        <Chip
                                          label={run.status.edit_stats.accepted}
                                          size="small"
                                          color="success"
                                          variant="outlined"
                                          sx={{ height: 16, fontSize: '0.6rem', '& .MuiChip-label': { px: 0.5 } }}
                                        />
                                      )}
                                    </Box>
                                  )}
                                </Box>
                              }
                            />
                          </ListItemButton>
                        </ListItem>
                      </Fade>
                      {index < runs.length - 1 && <Divider />}
                    </React.Fragment>
                  );
                })}
              </List>
            )}
          </Box>

          {/* Footer */}
          <Box sx={{ p: 1, borderTop: 1, borderColor: 'divider' }}>
            <Button
              variant="contained"
              size="small"
              startIcon={<Add />}
              onClick={() => setCreateDialogOpen(true)}
              fullWidth
              sx={{ textTransform: 'none' }}
            >
              New Run
            </Button>
          </Box>
        </Box>
      </Collapse>

      {/* Create Run Dialog */}
      <Dialog open={createDialogOpen} onClose={() => setCreateDialogOpen(false)} maxWidth="xs" fullWidth>
        <DialogTitle>Create New Run</DialogTitle>
        <DialogContent>
          <TextField
            autoFocus
            fullWidth
            label="Run Label"
            placeholder="e.g., Loan Agreement - Client ABC"
            value={newRunLabel}
            onChange={(e) => setNewRunLabel(e.target.value)}
            sx={{ mt: 1 }}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && newRunLabel.trim()) {
                handleCreateRun();
              }
            }}
          />
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            Give your run a descriptive name to help identify it later.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setCreateDialogOpen(false)}>Cancel</Button>
          <Button
            onClick={handleCreateRun}
            variant="contained"
            disabled={!newRunLabel.trim() || creating}
            startIcon={creating ? <CircularProgress size={16} /> : <Add />}
          >
            Create Run
          </Button>
        </DialogActions>
      </Dialog>
    </Paper>
  );
};

export default RunsSidebar;
