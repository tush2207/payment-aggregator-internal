import React from 'react';
import {
  TextField,
  Button,
  Typography,
} from '@mui/material';
import { CancelOutlined } from '@mui/icons-material';
import DialogWithHeader from '&src/components/Dialog/DialogWithHeader';

/**
 * Rejection reason modal for application workflow.
 */
export const ApplicationFlowRejectDialog = ({
  open,
  onClose,
  selectedApp,
  reason,
  onChangeReason,
  onConfirm,
  loading = false,
}) => {
  return (
    <DialogWithHeader
      open={open}
      onClose={onClose}
      maxWidth="xs"
      headerText="Reject Application"
      icon={CancelOutlined}
      closeDisabled={loading}
      contentSx={{ p: 2.5, pt: 2 }}
      actionsSx={{ p: 2 }}
      actions={
        <>
          <Button onClick={onClose} color="inherit" disabled={loading} sx={{ textTransform: 'none' }}>
            Cancel
          </Button>
          <Button
            variant="contained"
            color="error"
            onClick={onConfirm}
            disabled={loading || !reason.trim()}
            sx={{ textTransform: 'none', fontWeight: 700, borderRadius: '6px' }}
          >
            {loading ? 'Rejecting...' : 'Confirm Rejection'}
          </Button>
        </>
      }
    >
      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Are you sure you want to reject application{' '}
        <b>{selectedApp?.applicationId}</b> ({selectedApp?.customerName || 'Merchant'})? Please specify the reason below.
      </Typography>

      <TextField
        id="flow-reject-reason"
        name="rejectReason"
        label="Reason for Rejection"
        placeholder="e.g. Incomplete KYC documentation or high risk merchant profile..."
        fullWidth
        multiline
        rows={3}
        value={reason}
        onChange={(e) => onChangeReason(e.target.value)}
        required
        autoFocus
      />
    </DialogWithHeader>
  );
};

export default ApplicationFlowRejectDialog;
