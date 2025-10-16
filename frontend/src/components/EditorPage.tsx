import React, { useState, useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import {
  Box,
  Typography,
  Button,
  Container,
  Paper,
  Stepper,
  Step,
  StepLabel,
  StepContent,
  Chip,
  Alert,
  CircularProgress,
  Fade,
  useTheme,
  alpha,
} from '@mui/material';
import {
  GetApp,
  ArrowBack,
  CheckCircle,
  Description,
} from '@mui/icons-material';
import { apiService } from '../services/api';
import EnhancedLiveEditor from './EnhancedLiveEditor';
import RunsSidebar from './RunsSidebar';
import { DocumentData } from '../types/Document';

interface EditorPageProps {}

const steps = [
  {
    label: 'Edit Content',
    description: 'Use AI to modify document content',
  },
  {
    label: 'Generate & Export',
    description: 'Create final document and download',
  },
];

const EditorPage: React.FC<EditorPageProps> = () => {
  const theme = useTheme();
  const location = useLocation();
  const navigate = useNavigate();
  const documentType = location.state?.documentType || 'document';
  const initialRunId = location.state?.runId;
  const autoStart = location.state?.autoStart;

  const [activeStep, setActiveStep] = useState(0);
  const [isGenerating, setIsGenerating] = useState(false);
  const [document, setDocument] = useState<DocumentData | null>(null);
  const [isPreparing, setIsPreparing] = useState(false);
  const [prepareError, setPrepareError] = useState<string | null>(null);
  const [currentRunId, setCurrentRunId] = useState<number | null>(initialRunId || null);


  // Initialize with the run from landing page or existing runs
  useEffect(() => {
    const init = async () => {
      try {
        setIsPreparing(true);
        setPrepareError(null);
        
        // Case A: Navigated from upload (run created, template uploaded)
        if (initialRunId && autoStart === false) {
          setCurrentRunId(initialRunId);
          try {
            const doc = await apiService.getUpdatedDocumentForRun(initialRunId);
            setDocument(doc);
            setActiveStep(1);
          } catch (err) {
            // Fallback to raw document if updated isn't ready yet
            try {
              const raw = await apiService.getRawDocumentForRun(initialRunId);
              setDocument(raw);
              setActiveStep(1);
            } catch (e) {
              setPrepareError('Failed to load uploaded document');
              setActiveStep(0);
            }
          }
        } else if (initialRunId && autoStart) {
          // Use the run created from landing page
          setCurrentRunId(initialRunId);
          try {
            // Prepare the template for this run (per-run endpoint)
            await apiService.prepareTemplateForRun(initialRunId, documentType);
            
            // Small delay to ensure files are written
            await new Promise(resolve => setTimeout(resolve, 100));
            
            const doc = await apiService.getUpdatedDocumentForRun(initialRunId);
            setDocument(doc);
            setActiveStep(1); // Go directly to edit step
          } catch (err) {
            console.error('Template preparation failed:', err);
            setPrepareError('Failed to prepare template');
            setActiveStep(0);
          }
        } else if (documentType === 'loan-agreement') {
          // Check for existing runs first
          const { runs, latest } = await apiService.listRuns();
          
          if (latest) {
            // Use the latest run if it exists
            setCurrentRunId(latest);
            try {
              const doc = await apiService.getUpdatedDocumentForRun(latest);
              setDocument(doc);
              setActiveStep(1); // Go directly to edit step
            } catch {
              // If document doesn't exist in run, create new one
              // Fallback: nothing to prepare on backend; let user upload or use latest
              const newId = latest || runs[0];
              setCurrentRunId(newId);
              
              // Small delay to ensure files are written
              await new Promise(resolve => setTimeout(resolve, 100));
              
              const doc = await apiService.getUpdatedDocumentForRun(newId);
              setDocument(doc);
              setActiveStep(1);
            }
          } else {
            // Create a new run for loan agreement
            const newRun = await apiService.createRunWithType(documentType);
            setCurrentRunId(newRun.run_id);
            
            // Prepare the template in the new run
            await apiService.prepareTemplateForRun(newRun.run_id, documentType);
            
            // Small delay to ensure files are written
            await new Promise(resolve => setTimeout(resolve, 100));
            
            const doc = await apiService.getUpdatedDocumentForRun(newRun.run_id);
            setDocument(doc);
            setActiveStep(1); // Go directly to edit step
          }
        }
      } catch (err) {
        console.error('Initialization failed:', err);
        setPrepareError(err instanceof Error ? err.message : 'Failed to initialize');
        setActiveStep(0);
      } finally {
        setIsPreparing(false);
      }
    };
    init();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialRunId, autoStart, documentType]);


  const handleGenerate = async () => {
    if (!currentRunId) return;
    setIsGenerating(true);
    try {
      await apiService.generateFinalForRun(currentRunId);
      setActiveStep(2); // Go to Generate & Export step
    } catch (error) {
      console.error('Generation failed:', error);
    } finally {
      setIsGenerating(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!currentRunId) return;
    try {
      const blob = await apiService.downloadPdfForRun(currentRunId);
      const url = URL.createObjectURL(blob);
      const a = window.document.createElement('a');
      a.href = url;
      a.download = `${documentType}-agreement.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Download failed:', error);
    }
  };

  const handleRunChange = async (runId: number) => {
    setCurrentRunId(runId);
    try {
      const doc = await apiService.getUpdatedDocumentForRun(runId);
      setDocument(doc);
      setActiveStep(1); // Go directly to edit step
    } catch {
      // No document in this run yet, prepare template
      try {
        await apiService.prepareTemplateForRun(runId, documentType);
        
        // Small delay to ensure files are written
        await new Promise(resolve => setTimeout(resolve, 100));
        
        const doc = await apiService.getUpdatedDocumentForRun(runId);
        setDocument(doc);
        setActiveStep(1);
      } catch (err) {
        console.error('Failed to prepare template for run:', err);
        setDocument(null);
        setActiveStep(0);
      }
    }
  };

  const getDocumentTypeInfo = (type: string) => {
    const types: Record<string, { title: string; color: string; description: string }> = {
      'loan-agreement': {
        title: 'Loan Agreement',
        color: '#1976d2',
        description: 'Create comprehensive loan agreements with customizable terms',
      },
      'insurance': {
        title: 'Insurance Policy',
        color: '#388e3c',
        description: 'Generate detailed insurance policies with coverage specifications',
      },
      'onboarding': {
        title: 'Onboarding Documents',
        color: '#f57c00',
        description: 'Streamline customer onboarding with automated documents',
      },
    };
    return types[type] || { title: 'Document', color: '#666', description: 'Document editing' };
  };

  const docTypeInfo = getDocumentTypeInfo(documentType);

  // Simple placeholder for non-implemented types
  if (documentType !== 'loan-agreement') {
    return (
      <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
        <Paper elevation={0} sx={{ borderBottom: 1, borderColor: 'divider' }}>
          <Container maxWidth="lg">
            <Box sx={{ py: 3, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Button startIcon={<ArrowBack />} onClick={() => navigate('/')} variant="outlined" size="small">Back</Button>
                <Typography variant="h4" sx={{ fontWeight: 600 }}>{docTypeInfo.title}</Typography>
              </Box>
            </Box>
          </Container>
        </Paper>
        <Container maxWidth="sm" sx={{ py: 8 }}>
          <Paper sx={{ p: 4, textAlign: 'center' }}>
            <Typography variant="h5" sx={{ fontWeight: 600, mb: 1 }}>Coming Soon</Typography>
            <Typography variant="body1" color="text.secondary">
              This document type is not implemented for the demo. Please choose Loan Agreement.
            </Typography>
            <Box sx={{ mt: 3 }}>
              <Button variant="contained" onClick={() => navigate('/')}>Go to Home</Button>
            </Box>
          </Paper>
        </Container>
      </Box>
    );
  }

  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default', display: 'flex' }}>
      {/* Sidebar */}
      <RunsSidebar
        currentRunId={currentRunId}
        onRunSelect={handleRunChange}
      />

      {/* Main Content */}
      <Box sx={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        {/* Header */}
        <Paper
          elevation={0}
          sx={{
            borderBottom: 1,
            borderColor: 'divider',
            background: `linear-gradient(135deg, ${alpha(docTypeInfo.color, 0.1)} 0%, ${alpha(
              docTypeInfo.color,
              0.05
            )} 100%)`,
          }}
        >
          <Container maxWidth="lg">
            <Box sx={{ py: 3, display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <Button
                  startIcon={<ArrowBack />}
                  onClick={() => navigate('/')}
                  variant="outlined"
                  size="small"
                >
                  Back
                </Button>
                <Box>
                  <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, mb: 0.5 }}>
                    <Typography variant="h4" sx={{ fontWeight: 600 }}>
                      {docTypeInfo.title}
                    </Typography>
                    <Chip
                      label={documentType}
                      size="small"
                      sx={{
                        backgroundColor: alpha(docTypeInfo.color, 0.1),
                        color: docTypeInfo.color,
                        fontWeight: 500,
                      }}
                    />
                  </Box>
                  <Typography variant="body2" color="text.secondary">
                    {docTypeInfo.description}
                  </Typography>
                </Box>
              </Box>
            </Box>
          </Container>
        </Paper>

        <Container maxWidth="lg" sx={{ py: 4, flex: 1 }}>
        {/* Progress Stepper */}
        <Paper sx={{ p: 3, mb: 4 }}>
          <Stepper activeStep={activeStep} orientation="horizontal">
            {steps.map((step, index) => (
              <Step key={step.label}>
                <StepLabel>{step.label}</StepLabel>
              </Step>
            ))}
          </Stepper>
        </Paper>

        {/* Step Content */}
        <Fade in timeout={500}>
          <Box>
            {/* Loading State */}
            {isPreparing && (
              <Paper sx={{ p: 4, textAlign: 'center' }}>
                <CircularProgress sx={{ mb: 2 }} />
                <Typography variant="h6" sx={{ mb: 1, fontWeight: 600 }}>
                  Preparing loan agreement template…
                </Typography>
                <Typography variant="body2" color="text.secondary">
                  Please wait while we load the template.
                </Typography>
              </Paper>
            )}

            {/* Error State */}
            {prepareError && !isPreparing && (
              <Paper sx={{ p: 4, textAlign: 'center' }}>
                <Alert severity="error" sx={{ mb: 2 }}>{prepareError}</Alert>
                <Button variant="contained" onClick={() => window.location.reload()}>
                  Retry
                </Button>
              </Paper>
            )}

            {/* Step 1: Edit */}
            {activeStep === 1 && document && !isPreparing && (
              <Box>
                <EnhancedLiveEditor
                  document={document}
                  onDocumentUpdate={setDocument}
                  onNextStep={handleGenerate}
                  isGenerating={isGenerating}
                  runId={currentRunId || undefined}
                />
              </Box>
            )}

            {/* Step 2: Generate & Export */}
            {activeStep === 2 && (
              <Paper sx={{ p: 4, textAlign: 'center' }}>
                <CheckCircle
                  sx={{
                    fontSize: 64,
                    color: 'success.main',
                    mb: 2,
                  }}
                />
                <Typography variant="h4" sx={{ mb: 2, fontWeight: 600 }}>
                  Document Ready!
                </Typography>
                <Typography variant="body1" color="text.secondary" sx={{ mb: 4 }}>
                  Your document has been processed and is ready for download.
                </Typography>

                <Box sx={{ display: 'flex', gap: 2, justifyContent: 'center' }}>
                  <Button
                    variant="contained"
                    size="large"
                    startIcon={<GetApp />}
                    onClick={handleDownloadPdf}
                    sx={{
                      backgroundColor: docTypeInfo.color,
                      '&:hover': {
                        backgroundColor: alpha(docTypeInfo.color, 0.8),
                      },
                      px: 4,
                      py: 1.5,
                    }}
                  >
                    Download PDF
                  </Button>
                  <Button
                    variant="outlined"
                    size="large"
                    onClick={() => setActiveStep(1)}
                  >
                    Make More Changes
                  </Button>
                </Box>
              </Paper>
            )}
          </Box>
        </Fade>
        </Container>
      </Box>
    </Box>
  );
};

export default EditorPage;
