import React, { useState, useEffect } from 'react';
import {
  Box,
  Typography,
  Button,
  Paper,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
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
  Card,
  CardContent,
  CardActions,
  useTheme,
  alpha,
  Fade,
  Tooltip,
} from '@mui/material';
import {
  Add,
  PlayArrow,
  History,
  CheckCircle,
  Warning,
  Error,
  Info,
  Refresh,
  Delete,
  Edit,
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

interface RunManagerProps {
  onRunSelect: (runId: number) => void;
  currentRunId?: number | null;
  onClose: () => void;
}

const RunManager: React.FC<RunManagerProps> = ({ onRunSelect, currentRunId, onClose }) => {
  const theme = useTheme();
  const [runs, setRuns] = useState<Run[]>([]);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [newRunLabel, setNewRunLabel] = useState('');
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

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
              label: `Run ${id}`,
              created: status.meta?.created || Date.now(),
              status,
            };
          } catch (err) {
            console.warn(`Failed to load status for run ${id}:`, err);
            return {
              id,
              label: `Run ${id}`,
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

  const getStageStatus = (stage: any) => {
    if (!stage || !stage.exists) {
      return { color: 'default' as const, label: 'Not Started', icon: <Info /> };
    }
    return { color: 'success' as const, label: 'Completed', icon: <CheckCircle /> };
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

  const formatDate = (timestamp: number) => {
    return new Date(timestamp * 1000).toLocaleDateString() + ' ' + 
           new Date(timestamp * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  return (
    <Box sx={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      {/* Header */}
      <Box sx={{ p: 3, borderBottom: 1, borderColor: 'divider' }}>
        <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 2 }}>
          <Typography variant="h5" sx={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 1 }}>
            <History color="primary" />
            Run Manager
          </Typography>
          <Box sx={{ display: 'flex', gap: 1 }}>
            <Tooltip title="Refresh runs">
              <IconButton onClick={loadRuns} disabled={loading}>
                <Refresh />
              </IconButton>
            </Tooltip>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => setCreateDialogOpen(true)}
              size="small"
            >
              New Run
            </Button>
          </Box>
        </Box>
        <Typography variant="body2" color="text.secondary">
          Manage your document processing runs. Each run maintains its own state and history.
        </Typography>
      </Box>

      {/* Error Alert */}
      {error && (
        <Alert severity="error" sx={{ m: 2 }} onClose={() => setError(null)}>
          {error}
        </Alert>
      )}

      {/* Runs List */}
      <Box sx={{ flex: 1, overflow: 'auto', p: 2 }}>
        {loading ? (
          <Box sx={{ display: 'flex', justifyContent: 'center', py: 4 }}>
            <CircularProgress />
          </Box>
        ) : runs.length === 0 ? (
          <Paper sx={{ p: 4, textAlign: 'center' }}>
            <Typography variant="h6" color="text.secondary" sx={{ mb: 1 }}>
              No runs found
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Create your first run to get started with document processing.
            </Typography>
            <Button
              variant="contained"
              startIcon={<Add />}
              onClick={() => setCreateDialogOpen(true)}
            >
              Create First Run
            </Button>
          </Paper>
        ) : (
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
            {runs.map((run) => {
              const progress = getRunProgress(run);
              const isActive = run.id === currentRunId;
              
              return (
                <Fade in key={run.id} timeout={300}>
                  <Card
                    sx={{
                      border: isActive ? `2px solid ${theme.palette.primary.main}` : '1px solid',
                      borderColor: isActive ? theme.palette.primary.main : 'divider',
                      backgroundColor: isActive ? alpha(theme.palette.primary.main, 0.05) : 'background.paper',
                      cursor: 'pointer',
                      transition: 'all 0.2s ease-in-out',
                      '&:hover': {
                        boxShadow: theme.shadows[4],
                        transform: 'translateY(-2px)',
                      },
                    }}
                    onClick={() => onRunSelect(run.id)}
                  >
                    <CardContent sx={{ pb: 1 }}>
                      <Box sx={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', mb: 1 }}>
                        <Box sx={{ flex: 1 }}>
                          <Typography variant="h6" sx={{ fontWeight: 600, display: 'flex', alignItems: 'center', gap: 1 }}>
                            Run {run.id}
                            {isActive && (
                              <Chip
                                label="Active"
                                size="small"
                                color="primary"
                                variant="outlined"
                              />
                            )}
                          </Typography>
                          <Typography variant="body2" color="text.secondary">
                            Run #{run.id} • Created {formatDate(run.created)}
                          </Typography>
                        </Box>
                        <Typography variant="body2" color="text.secondary" sx={{ fontWeight: 500 }}>
                          {Math.round(progress)}% Complete
                        </Typography>
                      </Box>

                      {/* Progress Bar */}
                      <Box sx={{ width: '100%', bgcolor: 'grey.200', borderRadius: 1, height: 6, mb: 2 }}>
                        <Box
                          sx={{
                            width: `${progress}%`,
                            bgcolor: progress === 100 ? 'success.main' : 'primary.main',
                            height: '100%',
                            borderRadius: 1,
                            transition: 'width 0.3s ease-in-out',
                          }}
                        />
                      </Box>

                      {/* Stage Status */}
                      {run.status && (
                        <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1, mb: 1 }}>
                          {Object.entries(run.status.stages).map(([stageName, stage]) => {
                            const status = getStageStatus(stage);
                            return (
                              <Chip
                                key={stageName}
                                label={stageName}
                                size="small"
                                color={status.color}
                                variant={stage?.exists ? 'filled' : 'outlined'}
                                icon={status.icon}
                              />
                            );
                          })}
                        </Box>
                      )}

                      {/* Edit Stats */}
                      {run.status?.edit_stats && run.status.edit_stats.total > 0 && (
                        <Box sx={{ display: 'flex', gap: 1, mt: 1 }}>
                          <Chip
                            label={`${run.status.edit_stats.pending} pending`}
                            size="small"
                            color="warning"
                            variant="outlined"
                          />
                          <Chip
                            label={`${run.status.edit_stats.accepted} accepted`}
                            size="small"
                            color="success"
                            variant="outlined"
                          />
                          {run.status.edit_stats.rejected > 0 && (
                            <Chip
                              label={`${run.status.edit_stats.rejected} rejected`}
                              size="small"
                              color="error"
                              variant="outlined"
                            />
                          )}
                        </Box>
                      )}
                    </CardContent>

                    <CardActions sx={{ px: 2, pb: 2 }}>
                      <Button
                        size="small"
                        startIcon={<PlayArrow />}
                        onClick={(e) => {
                          e.stopPropagation();
                          onRunSelect(run.id);
                          onClose();
                        }}
                        variant={isActive ? 'contained' : 'outlined'}
                      >
                        {isActive ? 'Continue' : 'Open'}
                      </Button>
                      <Box sx={{ flex: 1 }} />
                      <Typography variant="caption" color="text.secondary">
                        {run.status?.uploaded_files?.length || 0} files
                      </Typography>
                    </CardActions>
                  </Card>
                </Fade>
              );
            })}
          </Box>
        )}
      </Box>

      {/* Create Run Dialog */}
      <Dialog open={createDialogOpen} onClose={() => setCreateDialogOpen(false)} maxWidth="sm" fullWidth>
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
    </Box>
  );
};

export default RunManager;
