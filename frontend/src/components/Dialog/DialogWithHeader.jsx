/**
 * ============================================================================
 * Central Bank of India (CBI) - Payment Aggregator Portal
 * Component: DialogWithHeader
 * Purpose: Standardized modal dialog with CenEODS brand gradient header
 *          and bank-compliant structure.
 * ============================================================================
 */

import React, { forwardRef } from 'react';
import { Close } from '@mui/icons-material';
import {
  Dialog,
  DialogContent,
  DialogTitle,
  IconButton,
  Box,
  Typography,
  Slide,
  DialogActions,
} from '@mui/material';

const Transition = forwardRef(function Transition(props, ref) {
  return <Slide direction="down" ref={ref} {...props} />;
});

const DialogWithHeader = ({
  open,
  onClose,
  headerText,
  title,
  subHeaderText,
  subtitle,
  icon: HeaderIcon,
  appId,
  applicationId,
  headerRight,
  maxWidth = 'sm',
  fullWidth = true,
  fullScreen = false,
  headerBg,
  headerColor,
  headerBorderBottom,
  headerSx,
  dividers = false,
  showCloseButton = true,
  closeDisabled = false,
  actions,
  actionsSx,
  children,
  PaperProps,
  contentSx,
  keepMounted = false,
  TransitionComponent = Transition,
  ...props
}) => {
  const displayTitle = headerText || title;
  const displaySubtitle = subHeaderText || subtitle;
  const currentAppId = appId || applicationId;
  const resolvedHeaderColor = headerColor || '#ffffff';
  const isCustomHeaderColor = Boolean(headerColor);

  const renderHeaderIcon = () => {
    if (!HeaderIcon) return null;
    if (React.isValidElement(HeaderIcon)) {
      return HeaderIcon;
    }
    return <HeaderIcon sx={{ fontSize: 26, color: resolvedHeaderColor, flexShrink: 0 }} />;
  };

  return (
    <Dialog
      fullWidth={fullWidth}
      fullScreen={fullScreen}
      maxWidth={maxWidth}
      open={open}
      onClose={onClose}
      TransitionComponent={TransitionComponent}
      keepMounted={keepMounted}
      PaperProps={{
        ...PaperProps,
        sx: {
          borderRadius: fullScreen ? 0 : '16px',
          overflow: 'hidden',
          boxShadow: (theme) => theme.shadows[8] || '0 25px 50px -12px rgba(10, 35, 66, 0.25)',
          border: fullScreen ? 'none' : '1px solid #cbd5e1',
          display: fullScreen ? 'flex' : undefined,
          flexDirection: fullScreen ? 'column' : undefined,
          ...(PaperProps?.sx || {}),
        },
      }}
      {...props}
    >
      {/* ================= HEADER ================= */}
      <DialogTitle
        sx={{
          py: 1.8,
          px: 3,
          background: headerBg || 'linear-gradient(90deg, #176FC1 0%, #135FA6 40%, #9B0A2E 80%, #CE0F3E 100%)',
          backgroundColor: headerBg ? undefined : '#176FC1',
          color: resolvedHeaderColor,
          position: 'relative',
          boxShadow: isCustomHeaderColor ? 'none' : '0 4px 20px rgba(0, 0, 0, 0.25)',
          flexShrink: 0,
          ...(headerSx || {}),
        }}
      >
        <Box
          display="flex"
          alignItems="center"
          justifyContent="space-between"
          gap={2}
          flexWrap={fullScreen ? 'wrap' : 'nowrap'}
        >
          <Box display="flex" alignItems="center" gap={1.5} sx={{ minWidth: 0, flex: 1 }}>
            {renderHeaderIcon()}
            <Box sx={{ minWidth: 0 }}>
              <Typography
                variant="h6"
                component="div"
                sx={{
                  fontWeight: 700,
                  fontSize: '1.05rem',
                  letterSpacing: '0.3px',
                  color: resolvedHeaderColor,
                  lineHeight: 1.3,
                  whiteSpace: fullScreen ? 'normal' : 'nowrap',
                  overflow: 'hidden',
                  textOverflow: 'ellipsis',
                }}
              >
                {displayTitle}
              </Typography>
              {displaySubtitle && (
                <Typography
                  variant="caption"
                  sx={{
                    color: isCustomHeaderColor ? resolvedHeaderColor : 'rgba(255, 255, 255, 0.9)',
                    fontSize: '0.75rem',
                    display: 'block',
                    mt: 0.2,
                  }}
                >
                  {displaySubtitle}
                </Typography>
              )}
            </Box>
          </Box>

          <Box
            display="flex"
            alignItems="center"
            gap={1.5}
            flexWrap={fullScreen ? 'wrap' : 'nowrap'}
            sx={{ flexShrink: 0 }}
          >
            {headerRight}

            {currentAppId && (
              <Typography
                variant="subtitle2"
                sx={{
                  backgroundColor: isCustomHeaderColor ? 'rgba(0,0,0,0.06)' : 'rgba(255,255,255,0.15)',
                  px: 1.5,
                  py: 0.5,
                  borderRadius: '6px',
                  fontWeight: 600,
                  fontSize: '12px',
                  color: resolvedHeaderColor,
                  whiteSpace: 'nowrap',
                }}
              >
                App ID: {currentAppId}
              </Typography>
            )}

            {onClose && showCloseButton && (
              <IconButton
                aria-label="close"
                onClick={onClose}
                disabled={closeDisabled}
                size="small"
                sx={{
                  color: resolvedHeaderColor,
                  bgcolor: isCustomHeaderColor ? 'rgba(0, 0, 0, 0.06)' : 'rgba(255, 255, 255, 0.15)',
                  backdropFilter: 'blur(4px)',
                  borderRadius: '8px',
                  transition: 'all 0.2s ease-in-out',
                  '&:hover': {
                    bgcolor: isCustomHeaderColor ? 'rgba(0, 0, 0, 0.12)' : 'rgba(255, 255, 255, 0.3)',
                    transform: 'scale(1.05)',
                  },
                }}
              >
                <Close fontSize="small" />
              </IconButton>
            )}
          </Box>
        </Box>
      </DialogTitle>

      {/* Content */}
      <DialogContent
        dividers={dividers}
        sx={{
          mt: 1,
          p: { xs: 2, sm: 3 },
          bgcolor: 'background.paper',
          maxHeight: fullScreen ? 'none' : 'calc(85vh - 100px)',
          flex: fullScreen ? 1 : undefined,
          overflowY: 'auto',
          '&::-webkit-scrollbar': { width: '6px', height: '6px' },
          '&::-webkit-scrollbar-track': { background: '#f1f5f9', borderRadius: '4px' },
          '&::-webkit-scrollbar-thumb': { background: '#cbd5e1', borderRadius: '4px', '&:hover': { background: '#94a3b8' } },
          ...(contentSx || {}),
        }}
      >
        {children}
      </DialogContent>

      {/* Optional Footer Actions */}
      {actions && (
        <DialogActions
          sx={{
            px: 3,
            py: 2,
            bgcolor: '#f8fafc',
            borderTop: '1px solid #e2e8f0',
            flexShrink: 0,
            ...(actionsSx || {}),
          }}
        >
          {actions}
        </DialogActions>
      )}
    </Dialog>
  );
};

export default DialogWithHeader;
