import React from "react";
import { Box, Button, Typography } from "@mui/material";
import DialogWithHeader from '&src/components/Dialog/DialogWithHeader';
import { TextAreaField } from "&src/components/form/FormFields";
import FullScreenLoader from '&src/components/feedback/FullScreenLoader';

const ConfirmationDialogWithReason = ({
  open,
  onClose,
  onConfirm,
  title = "Reason of Rejection",
  placeholder = "Enter reason...",
  confirmText = "Send",
  cancelText = "Cancel",
  reason,
  setReason,
  isLoading,
  description,
  confirmTextColor = 'primary',
  showReasonSec = false
}) => {
  return (
    <>
      <DialogWithHeader
        maxWidth="xs"
        open={open}
        onClose={onClose}
        headerText={title}
      >
        {isLoading && <FullScreenLoader />}
        <Box>
          <Box mb={2} mt={2}>
            {description && <Typography variant="body1">{description}</Typography>}
            {showReasonSec && (
              <TextAreaField
                fullWidth
                name="confirmationReason"
                placeholder={placeholder}
                rows={2}
                value={reason}
                onChange={(e) => setReason(e.target.value)}
              />
            )}
          </Box>

          <Box display="flex" justifyContent="flex-end" gap={2}>
            <Button onClick={onClose} variant="outlined" className="w-1/3">
              {cancelText}
            </Button>
            <Button
              onClick={() => onConfirm(reason)}
              variant="contained"
              color={confirmTextColor}
              className="w-1/3"
              disabled={Boolean(reason && !reason?.trim())}
            >
              {confirmText}
            </Button>
          </Box>
        </Box>
      </DialogWithHeader>
    </>
  );
};

export default ConfirmationDialogWithReason;
