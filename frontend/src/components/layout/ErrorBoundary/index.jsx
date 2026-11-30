import palette from '&src/theme/palette';
import { ErrorOutline } from '@mui/icons-material';
import { Container, Paper, Stack, Typography, Button, Box } from '@mui/material';
import React, { Component } from 'react';

class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      error,
    };
  }

  componentDidCatch(error, errorInfo) {
    console.error('Error caught by ErrorBoundary:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <Stack display="flex" alignItems="center" justifyContent="center" sx={{ minHeight: '100vh', p: 2 }}>
          <Container
            maxWidth="sm"
            component={Paper}
            elevation={3}
            sx={{
              p: 4,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              textAlign: 'center',
              borderRadius: '16px',
              border: `1px solid ${palette?.error?.main || '#d32f2f'}`,
            }}
          >
            <ErrorOutline sx={{ fontSize: 48, color: 'error.main', mb: 1.5 }} />
            <Typography variant="h5" color="error" fontWeight={700}>
              Something went wrong.
            </Typography>
            {this.state.error?.message && (
              <Typography
                variant="body2"
                sx={{
                  mt: 1.5,
                  p: 1.5,
                  borderRadius: '8px',
                  bgcolor: '#fff0f1',
                  color: '#900',
                  fontFamily: 'monospace',
                  fontSize: '0.8rem',
                  maxWidth: '100%',
                  wordBreak: 'break-word',
                }}
              >
                {this.state.error.message}
              </Typography>
            )}
            <Box sx={{ display: 'flex', gap: 2, mt: 3 }}>
              <Button
                variant="outlined"
                onClick={() => {
                  this.setState({ hasError: false, error: null });
                  window.location.reload();
                }}
              >
                Reload Page
              </Button>
              <Button
                variant="contained"
                onClick={() => {
                  this.setState({ hasError: false, error: null });
                  window.location.href = '/dashboard';
                }}
              >
                Return to Dashboard
              </Button>
            </Box>
          </Container>
        </Stack>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;
