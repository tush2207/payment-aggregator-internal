import React from 'react';
import { Box, CircularProgress } from '@mui/material';

const LoadingIndicator = ({ size = 40, ...props }) => {
  return (
    <Box display="flex" justifyContent="center" alignItems="center" p={2} {...props}>
      <CircularProgress size={size} />
    </Box>
  );
};

export default LoadingIndicator;
