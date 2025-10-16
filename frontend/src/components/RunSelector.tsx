import React, { useState, useEffect } from 'react';
import {
  Box,
  Button,
  Menu,
  MenuItem,
  Typography,
  Chip,
  ListItemText,
  ListItemIcon,
  Divider,
  CircularProgress,
  alpha,
  useTheme,
} from '@mui/material';
import {
  ExpandMore,
  PlayArrow,
  Add,
  History,
  CheckCircle,
  Schedule,
} from '@mui/icons-material';
import { apiService } from '../services/api';

interface RunInfo {
  id: number;
  label: string;
  created: number;
  progress?: number;
}

interface RunSelectorProps {
  currentRunId: number | null;
  onRunChange: (runId: number) => void;
  onOpenRunManager: () => void;
}

const RunSelector: React.FC<RunSelectorProps> = ({ currentRunId, onRunChange, onOpenRunManager }) => {
  const theme = useTheme();
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [runs, setRuns] = useState<RunInfo[]>([]);
  const [loading, setLoading] = useState(false);
  const open = Boolean(anchorEl);

  const currentRun = runs.find(run => run.id === currentRunId);

  useEffect(() => {
    if (open && runs.length === 0) {
      loadRuns();
    }
  }, [open]);

  const loadRuns = async () => {
    try {
      setLoading(true);
      const { runs: runIds } = await apiService.listRuns();
      
      // Load basic info for each run (limited for performance)
      const runDetails = await Promise.all(
        runIds.slice(0, 10).map(async (id: number) => { // Limit to last 10 runs
          try {
            const status = await apiService.getRunStatus(id);
            const stages = status.stages || {};
            let completed = 0;
            const total = 5;
            
            if (stages.upload?.exists) completed++;
            if (stages.parsed?.exists) completed++;
            if (stages.edited?.exists) completed++;
            if (stages.finalized?.exists) completed++;
            if (stages.pdf?.exists) completed++;
            
            return {
              id,
              label: status.meta?.label || `run-${id}`,
              created: status.meta?.created || Date.now(),
              progress: (completed / total) * 100,
            };
          } catch {
            return {
              id,
              label: `run-${id}`,
              created: Date.now(),
              progress: 0,
            };
          }
        })
      );

      runDetails.sort((a, b) => b.created - a.created);
      setRuns(runDetails);
    } catch (err: unknown) {
      console.error('Failed to load runs:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleClick = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleClose = () => {
    setAnchorEl(null);
  };

  const handleRunSelect = (runId: number) => {
    onRunChange(runId);
    handleClose();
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
    <Box>
      <Button
        onClick={handleClick}
        endIcon={<ExpandMore />}
        variant="outlined"
        sx={{
          borderColor: currentRun ? theme.palette.primary.main : 'divider',
          backgroundColor: currentRun ? alpha(theme.palette.primary.main, 0.05) : 'transparent',
          minWidth: 200,
          justifyContent: 'space-between',
        }}
      >
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          <PlayArrow sx={{ fontSize: 16 }} />
          <Typography variant="body2" sx={{ fontWeight: 500 }}>
            {currentRun ? currentRun.label : 'No Run Selected'}
          </Typography>
        </Box>
      </Button>

      <Menu
        anchorEl={anchorEl}
        open={open}
        onClose={handleClose}
        PaperProps={{
          sx: {
            minWidth: 320,
            maxHeight: 400,
          },
        }}
        transformOrigin={{ horizontal: 'left', vertical: 'top' }}
        anchorOrigin={{ horizontal: 'left', vertical: 'bottom' }}
      >
        {/* Header */}
        <Box sx={{ px: 2, py: 1, borderBottom: 1, borderColor: 'divider' }}>
          <Typography variant="subtitle2" sx={{ fontWeight: 600, color: 'text.secondary' }}>
            Recent Runs
          </Typography>
        </Box>

        {/* Loading */}
        {loading && (
          <MenuItem disabled>
            <ListItemIcon>
              <CircularProgress size={20} />
            </ListItemIcon>
            <ListItemText primary="Loading runs..." />
          </MenuItem>
        )}

        {/* No runs */}
        {!loading && runs.length === 0 && (
          <MenuItem disabled>
            <ListItemText 
              primary="No runs found" 
              secondary="Create your first run to get started"
            />
          </MenuItem>
        )}

        {/* Run list */}
        {!loading && runs.map((run) => (
          <MenuItem
            key={run.id}
            onClick={() => handleRunSelect(run.id)}
            selected={run.id === currentRunId}
            sx={{
              py: 1.5,
              borderLeft: run.id === currentRunId ? `3px solid ${theme.palette.primary.main}` : '3px solid transparent',
            }}
          >
            <ListItemIcon>
              {run.progress === 100 ? (
                <CheckCircle color="success" sx={{ fontSize: 20 }} />
              ) : (
                <Schedule color="action" sx={{ fontSize: 20 }} />
              )}
            </ListItemIcon>
            <ListItemText
              primary={
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <Typography variant="body2" sx={{ fontWeight: 500 }}>
                    {run.label}
                  </Typography>
                  {run.id === currentRunId && (
                    <Chip label="Active" size="small" color="primary" variant="outlined" />
                  )}
                </Box>
              }
              secondary={
                <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mt: 0.5 }}>
                  <Typography variant="caption" color="text.secondary">
                    Run #{run.id} • {formatDate(run.created)}
                  </Typography>
                  <Typography variant="caption" color="text.secondary">
                    {Math.round(run.progress || 0)}%
                  </Typography>
                </Box>
              }
            />
          </MenuItem>
        ))}

        <Divider />

        {/* Actions */}
        <MenuItem onClick={() => { onOpenRunManager(); handleClose(); }}>
          <ListItemIcon>
            <History />
          </ListItemIcon>
          <ListItemText primary="Manage All Runs" />
        </MenuItem>

        <MenuItem onClick={() => { 
          // Create new run and select it
          apiService.createRun().then(result => {
            onRunChange(result.run_id);
            handleClose();
          });
        }}>
          <ListItemIcon>
            <Add />
          </ListItemIcon>
          <ListItemText primary="Create New Run" />
        </MenuItem>
      </Menu>
    </Box>
  );
};

export default RunSelector;
