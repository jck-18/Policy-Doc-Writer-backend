import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import {
  Box,
  Typography,
  Button,
  Container,
  Card,
  CardContent,
  CardActions,
  useTheme,
  alpha,
  Chip,
  Paper,
  LinearProgress,
} from '@mui/material';
import {
  Description,
  Security,
  PersonAdd,
  TrendingUp,
  AutoAwesome,
  Speed,
  CheckCircle,
} from '@mui/icons-material';

interface DocumentType {
  id: string;
  title: string;
  description: string;
  icon: React.ReactNode;
  color: string;
  features: string[];
}

const documentTypes: DocumentType[] = [
  {
    id: 'loan-agreement',
    title: 'Loan Agreement',
    description: 'Create comprehensive loan agreements with customizable terms and conditions',
    icon: <TrendingUp sx={{ fontSize: 40 }} />,
    color: '#1976d2',
    features: ['Interest Rate Configuration', 'Repayment Terms', 'Collateral Details', 'Legal Clauses'],
  },
  {
    id: 'insurance',
    title: 'Insurance Policy',
    description: 'Generate detailed insurance policies with coverage specifications',
    icon: <Security sx={{ fontSize: 40 }} />,
    color: '#388e3c',
    features: ['Coverage Details', 'Premium Calculations', 'Claim Procedures', 'Policy Terms'],
  },
  {
    id: 'onboarding',
    title: 'Onboarding Documents',
    description: 'Streamline customer onboarding with automated document generation',
    icon: <PersonAdd sx={{ fontSize: 40 }} />,
    color: '#f57c00',
    features: ['KYC Documents', 'Terms of Service', 'Privacy Policy', 'Account Setup'],
  },
];

const LandingPage: React.FC = () => {
  const theme = useTheme();
  const navigate = useNavigate();
  const [isUploading, setIsUploading] = useState(false);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [selectedDocType, setSelectedDocType] = useState<string>('loan-agreement');

  const handleFileSelected = async (file: File) => {
    setUploadError(null);
    setIsUploading(true);
    try {
      // Directly upload and process via backend; returns the created run id
      const { run_id } = await apiService.uploadAndProcess(file, `Upload: ${selectedDocType}`);
      navigate('/editor', { state: { documentType: selectedDocType, runId: run_id, autoStart: false } });
    } catch (err: any) {
      setUploadError(err?.message || 'Upload failed');
    } finally {
      setIsUploading(false);
    }
  };

  const handleDocumentTypeSelect = async (documentType: string) => {
    if (documentType === 'loan-agreement') {
      try {
        // Create a new run for the loan agreement
        const newRun = await apiService.createRunWithType(documentType);
        navigate('/editor', { 
          state: { 
            documentType, 
            runId: newRun.run_id,
            autoStart: true 
          } 
        });
      } catch (error) {
        console.error('Failed to create run:', error);
        // Fallback to the old behavior
        navigate('/editor', { state: { documentType } });
      }
    } else {
      navigate('/editor', { state: { documentType } });
    }
  };

  return (
    <Box
      sx={{
        minHeight: '100vh',
        background: `linear-gradient(135deg, ${alpha(theme.palette.primary.main, 0.1)} 0%, ${alpha(
          theme.palette.secondary.main,
          0.1
        )} 100%)`,
        py: 4,
      }}
    >
      <Container maxWidth="lg">
        {/* Hero Section */}
        <Box sx={{ textAlign: 'center', mb: 8 }}>
          <Box sx={{ display: 'flex', justifyContent: 'center', mb: 3 }}>
            <Box
              sx={{
                p: 2,
                borderRadius: '50%',
                background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.primary.dark})`,
                color: 'white',
              }}
            >
              <AutoAwesome sx={{ fontSize: 48 }} />
            </Box>
          </Box>
          
          <Typography
            variant="h2"
            component="h1"
            sx={{
              fontWeight: 700,
              mb: 2,
              background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.primary.dark})`,
              backgroundClip: 'text',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
            }}
          >
            Policy Doc Writer
          </Typography>
          
          <Typography
            variant="h5"
            color="text.secondary"
            sx={{ mb: 4, maxWidth: 600, mx: 'auto', lineHeight: 1.6 }}
          >
            Transform your document creation process with AI-powered intelligent editing.
            Choose your document type and let our smart system guide you through personalized customization.
          </Typography>

          {/* Feature Pills */}
          <Box sx={{ display: 'flex', justifyContent: 'center', flexWrap: 'wrap', gap: 1, mb: 6 }}>
            {[
              { icon: <Speed sx={{ fontSize: 16 }} />, text: 'Lightning Fast' },
              { icon: <AutoAwesome sx={{ fontSize: 16 }} />, text: 'AI-Powered' },
              { icon: <CheckCircle sx={{ fontSize: 16 }} />, text: 'Professional Quality' },
            ].map((feature, index) => (
              <Chip
                key={index}
                icon={feature.icon}
                label={feature.text}
                variant="outlined"
                sx={{
                  borderColor: alpha(theme.palette.primary.main, 0.3),
                  color: theme.palette.primary.main,
                  '&:hover': {
                    backgroundColor: alpha(theme.palette.primary.main, 0.1),
                  },
                }}
              />
            ))}
          </Box>
        </Box>

        {/* Split: Left tiles, Right upload */}
        <Box sx={{ mb: 6 }}>
          <Typography
            variant="h4"
            component="h2"
            sx={{
              textAlign: 'center',
              mb: 2,
              fontWeight: 600,
              color: theme.palette.text.primary,
            }}
          >
            Get Started
          </Typography>
          <Typography
            variant="body1"
            color="text.secondary"
            sx={{ textAlign: 'center', mb: 4, maxWidth: 700, mx: 'auto' }}
          >
            Choose a document type on the left, or upload your own template on the right.
          </Typography>

          <Box sx={{ display: 'grid', gridTemplateColumns: { xs: '1fr', md: '2fr 1fr' }, gap: 4 }}>
            {/* Left: Rows of tiles */}
            <Box>
              <Box sx={{ display: 'grid', gridTemplateColumns: '1fr', gap: 2 }}>
                {documentTypes.map((docType) => (
                  <Card
                    key={docType.id}
                    sx={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: 2,
                      p: 2,
                      cursor: 'pointer',
                      border: `2px solid transparent`,
                      transition: 'all 0.2s ease-in-out',
                      '&:hover': {
                        boxShadow: theme.shadows[6],
                        borderColor: alpha(docType.color, 0.3),
                      },
                    }}
                    onClick={() => {
                      setSelectedDocType(docType.id);
                      handleDocumentTypeSelect(docType.id);
                    }}
                  >
                    <Box
                      sx={{
                        display: 'inline-flex',
                        p: 1.25,
                        borderRadius: '10px',
                        backgroundColor: alpha(docType.color, 0.1),
                        color: docType.color,
                      }}
                    >
                      {docType.icon}
                    </Box>
                    <Box sx={{ flex: 1 }}>
                      <Typography variant="h6" sx={{ fontWeight: 600 }}>{docType.title}</Typography>
                      <Typography variant="body2" color="text.secondary">{docType.description}</Typography>
                      <Box sx={{ mt: 1, display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                        {docType.features.slice(0, 3).map((feature, i) => (
                          <Chip key={i} label={feature} size="small" sx={{ borderRadius: 1 }} />
                        ))}
                      </Box>
                    </Box>
                    <Button
                      variant="contained"
                      onClick={(e) => {
                        e.stopPropagation();
                        setSelectedDocType(docType.id);
                        handleDocumentTypeSelect(docType.id);
                      }}
                    >
                      Use Template
                    </Button>
                  </Card>
                ))}
              </Box>
            </Box>

            {/* Right: Upload box */}
            <Paper sx={{ p: 3 }}>
              <Typography variant="h6" sx={{ fontWeight: 600, mb: 1 }}>Upload Your Template</Typography>
              <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
                Supported: PDF, DOCX. We will create a run and take you to the editor.
              </Typography>

              <Box sx={{ display: 'flex', gap: 1, mb: 1 }}>
                <Chip
                  label={`Type: ${selectedDocType}`}
                  size="small"
                  sx={{ backgroundColor: alpha(theme.palette.primary.main, 0.08) }}
                />
              </Box>

              <Button
                variant="outlined"
                component="label"
                disabled={isUploading}
                sx={{ width: '100%', py: 6 }}
              >
                {isUploading ? 'Uploading…' : 'Click to choose a file'}
                <input
                  type="file"
                  accept=".pdf,.doc,.docx,application/pdf,application/vnd.openxmlformats-officedocument.wordprocessingml.document,application/msword"
                  hidden
                  onChange={(e) => {
                    const file = e.target.files?.[0];
                    if (file) handleFileSelected(file);
                  }}
                />
              </Button>

              {isUploading && (
                <Box sx={{ mt: 2 }}>
                  <LinearProgress />
                </Box>
              )}

              {uploadError && (
                <Typography variant="body2" color="error" sx={{ mt: 2 }}>
                  {uploadError}
                </Typography>
              )}

              <Box sx={{ mt: 2 }}>
                <Typography variant="caption" color="text.secondary">
                  Tip: Pick a document type on the left to tag your upload.
                </Typography>
              </Box>
            </Paper>
          </Box>
        </Box>

        {/* Demo Features */}
        <Box
          sx={{
            textAlign: 'center',
            py: 6,
            px: 3,
            backgroundColor: alpha(theme.palette.background.paper, 0.8),
            borderRadius: 3,
            backdropFilter: 'blur(10px)',
          }}
        >
          <Typography variant="h4" component="h2" sx={{ fontWeight: 600, mb: 3 }}>
            How It Works
          </Typography>
          
          <Box
            sx={{
              display: 'grid',
              gridTemplateColumns: { xs: '1fr', md: 'repeat(3, 1fr)' },
              gap: 4,
              mt: 2,
            }}
          >
            {[
              {
                step: '1',
                title: 'Upload Template',
                description: 'Start with your base document template in PDF or DOCX format',
                icon: <Description sx={{ fontSize: 32 }} />,
              },
              {
                step: '2',
                title: 'AI-Powered Editing',
                description: 'Use natural language to describe changes - our AI understands and applies them',
                icon: <AutoAwesome sx={{ fontSize: 32 }} />,
              },
              {
                step: '3',
                title: 'Review & Export',
                description: 'Review changes with visual diffs, accept or reject, then export your final document',
                icon: <CheckCircle sx={{ fontSize: 32 }} />,
              },
            ].map((step) => (
              <Box key={step.step}>
                <Box sx={{ mb: 2 }}>
                  <Box
                    sx={{
                      display: 'inline-flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      width: 60,
                      height: 60,
                      borderRadius: '50%',
                      backgroundColor: theme.palette.primary.main,
                      color: 'white',
                      mb: 2,
                    }}
                  >
                    {step.icon}
                  </Box>
                  <Typography variant="h6" sx={{ fontWeight: 600, mb: 1 }}>
                    {step.title}
                  </Typography>
                  <Typography variant="body2" color="text.secondary">
                    {step.description}
                  </Typography>
                </Box>
              </Box>
            ))}
          </Box>
        </Box>
      </Container>
    </Box>
  );
};

export default LandingPage;
