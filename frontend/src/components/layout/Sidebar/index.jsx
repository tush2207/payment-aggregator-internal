import React, { useState, useEffect, useMemo } from 'react';
import { useSelector } from 'react-redux';
import { selectUserRole } from '&src/store/applicationFlowSlice';
import {
  Box,
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Typography,
  Tooltip,
  Fade,
  useTheme,
  Divider,
} from '@mui/material';
import {
  DashboardRounded,
  Groups2,
  HelpCenterRounded,
  DescriptionRounded,
  BusinessRounded,
  StoreRounded,
  HomeWorkRounded,
  AccountBalanceRounded,
  BugReportRounded,
} from '@mui/icons-material';
import { useLocation, useNavigate } from 'react-router-dom';
import { ROLE_NAV_ACCESS } from '&src/constants/PaymentAggregratorConstant';
import { APPLICATION_ROUTES_URLS } from '&src/routes/routesConfig';

export const SIDEBAR_WIDTH = 260;
export const COLLAPSED_WIDTH = 76;

const Sidebar = ({ open }) => {
  const theme = useTheme();
  const RED = theme.palette.secondary?.main || '#CE0F3E';
  const BLUE = theme.palette.primary?.main || '#176FC1';
  const location = useLocation();
  const navigate = useNavigate();

  // 1. Reactive role tracking from Redux store & browser session
  const reduxRole = useSelector(selectUserRole);

  const [sessionRole, setSessionRole] = useState(() => {
    return sessionStorage.getItem('role') || localStorage.getItem('role') || 'CO';
  });

  const [userDetails, setUserDetails] = useState(() => {
    try {
      const stored = sessionStorage.getItem('userDetails') || localStorage.getItem('userDetails');
      return stored ? JSON.parse(stored) : {};
    } catch {
      return {};
    }
  });

  // Re-sync instantly when session, token, or role changes (login, logout, switcher)
  useEffect(() => {
    const handleSessionChange = () => {
      try {
        const stored = sessionStorage.getItem('userDetails') || localStorage.getItem('userDetails');
        if (stored) {
          setUserDetails(JSON.parse(stored));
        } else {
          setUserDetails({});
        }
      } catch (e) {
        console.debug('Sidebar session parse error:', e);
      }
      const newRole = sessionStorage.getItem('role') || localStorage.getItem('role') || 'CO';
      setSessionRole(newRole);
    };

    window.addEventListener('user-session-changed', handleSessionChange);
    window.addEventListener('storage', handleSessionChange);
    return () => {
      window.removeEventListener('user-session-changed', handleSessionChange);
      window.removeEventListener('storage', handleSessionChange);
    };
  }, []);

  const role = (reduxRole || sessionRole || userDetails?.role || 'CO').toUpperCase();
  const isExpanded = open;

  // Robust location field resolution supporting all API/DB key formats
  const zoneName =
    userDetails?.zoneName ||
    userDetails?.Zone_Name ||
    userDetails?.zone ||
    (userDetails?.zoneId && userDetails.zoneId !== 0 && userDetails.zoneId !== '00000'
      ? `Zone ${userDetails.zoneId}`
      : '');

  const regionName =
    userDetails?.regionName ||
    userDetails?.Region_Name ||
    userDetails?.region ||
    (userDetails?.regionId && userDetails.regionId !== 0
      ? `Region ${userDetails.regionId}`
      : '');

  const branchName =
    userDetails?.branchName ||
    userDetails?.Branch_Name ||
    userDetails?.branch ||
    (userDetails?.branchId && userDetails.branchId !== 0
      ? `Branch ${userDetails.branchId}`
      : '');

  // Check if running in development mode
  const IS_DEV =
    import.meta.env.VITE_DEV_MODE === 'true' ||
    (import.meta.env.DEV && import.meta.env.VITE_DEV_MODE !== 'false');

  // Retrieve navigation items based on current active role from constants
  const baseItems =
    ROLE_NAV_ACCESS[role] ||
    ROLE_NAV_ACCESS.CO || [
      { label: 'Dashboard', icon: <DashboardRounded />, path: APPLICATION_ROUTES_URLS.DASHBOARD },
      { label: 'Help Desk', icon: <HelpCenterRounded />, path: APPLICATION_ROUTES_URLS.HELP_DESK },
      { label: 'Annexures', icon: <DescriptionRounded />, path: APPLICATION_ROUTES_URLS.ANNEXURES },
    ];

  // Dynamically attach QA Lab in development mode only
  const visibleItems = [
    ...baseItems,
    ...(IS_DEV
      ? [
        {
          label: 'QA & TDD Lab',
          icon: <BugReportRounded />,
          path: APPLICATION_ROUTES_URLS.QA_DASHBOARD,
        },
      ]
      : []),
  ];

  return (
    <Drawer
      variant="permanent"
      sx={{
        width: open ? SIDEBAR_WIDTH : COLLAPSED_WIDTH,
        flexShrink: 0,
        whiteSpace: 'nowrap',
        transition: 'width 0.3s cubic-bezier(0.4, 0, 0.2, 1)',
        '& .MuiDrawer-paper': {
          width: isExpanded ? SIDEBAR_WIDTH : COLLAPSED_WIDTH,
          boxSizing: 'border-box',
          background: theme.palette.background.paper,
          borderRight: '1px solid',
          borderColor: 'divider',
          boxShadow: 'none',
          color: 'text.primary',
          overflowX: 'hidden',
          transition: 'width 0.3s cubic-bezier(0.4, 0, 0.2, 1), box-shadow 0.3s ease',
          pt: { xs: '76px', md: '84px' }, // Push down below fixed Appbar
          zIndex: (t) => t.zIndex.drawer + 1,
        },
      }}
    >
      <List
        sx={{
          px: isExpanded ? 1.5 : 1,
          pt: 1.5,
          gap: 0.8,
          display: 'flex',
          flexDirection: 'column',
          transition: 'padding 0.3s',
        }}
      >
        {visibleItems.map((item) => {
          const isActive = location.pathname === item.path;
          return (
            <ListItem key={item.label} disablePadding sx={{ mb: 0.5 }}>
              <Tooltip
                title={item.label}
                placement="right"
                disableHoverListener={isExpanded}
                TransitionComponent={Fade}
                arrow
                componentsProps={{
                  tooltip: {
                    sx: {
                      bgcolor: RED,
                      color: 'common.white',
                      fontWeight: 600,
                      fontSize: '0.75rem',
                      boxShadow: (t) => `0 4px 12px ${t.palette.secondary.main}55`,
                      borderRadius: '6px',
                      px: 1.5,
                      py: 0.8,
                    },
                  },
                  arrow: { sx: { color: RED } },
                }}
              >
                <ListItemButton
                  onClick={() => {
                    navigate(item.path);
                  }}
                  sx={{
                    borderRadius: '10px',
                    py: 1.2,
                    px: isExpanded ? 2 : 0,
                    justifyContent: 'center',
                    transition: 'all 0.2s ease',
                    position: 'relative',
                    overflow: 'hidden',
                    backgroundColor: isActive ? 'action.selected' : 'transparent',
                    '&:hover': {
                      backgroundColor: isActive ? 'action.selected' : 'action.hover',
                      '& .MuiListItemIcon-root': {
                        color: isActive ? RED : BLUE,
                      },
                      '& .MuiSvgIcon-root': {
                        transform: 'scale(1.15) rotate(-3deg)',
                      },
                    },
                    // Left accent bar when active
                    '&::before': isActive
                      ? {
                        content: '""',
                        position: 'absolute',
                        left: 0,
                        top: '12%',
                        bottom: '12%',
                        width: '4px',
                        background: RED,
                        borderRadius: '0 4px 4px 0',
                      }
                      : {},
                  }}
                >
                  <ListItemIcon
                    sx={{
                      color: isActive ? RED : 'text.secondary',
                      minWidth: isExpanded ? 38 : '100%',
                      justifyContent: 'center',
                      transition: 'all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1)',
                      '& .MuiSvgIcon-root': {
                        fontSize: 22,
                        transition: 'all 0.3s cubic-bezier(0.34, 1.56, 0.64, 1)',
                      },
                    }}
                  >
                    {item.icon}
                  </ListItemIcon>
                  <ListItemText
                    primary={item.label}
                    sx={{
                      opacity: isExpanded ? 1 : 0,
                      width: isExpanded ? 'auto' : 0,
                      transition: 'opacity 0.2s ease',
                      m: 0,
                    }}
                    primaryTypographyProps={{
                      fontSize: '0.86rem',
                      fontWeight: isActive ? 700 : 500,
                      color: isActive ? RED : 'text.primary',
                      letterSpacing: '0.01em',
                    }}
                  />
                </ListItemButton>
              </Tooltip>
            </ListItem>
          );
        })}
      </List>

      <Box sx={{ flexGrow: 1 }} />

      {/* Organization branch / zone info when expanded */}
      {(zoneName || regionName || branchName) && (
        <Box
          sx={{
            p: 2,
            mx: 1.5,
            mb: 2,
            borderRadius: '12px',
            border: '1px solid',
            borderColor: 'divider',
            opacity: isExpanded ? 1 : 0,
            transition: 'opacity 0.2s ease',
            display: isExpanded ? 'block' : 'none',
            bgcolor: 'action.hover',
          }}
        >
          <Typography
            sx={{
              color: 'primary.main',
              fontSize: '0.68rem',
              fontWeight: 800,
              textTransform: 'uppercase',
              letterSpacing: '0.5px',
              mb: 0.8,
              display: 'flex',
              alignItems: 'center',
              gap: 0.6,
            }}
          >
            <BusinessRounded sx={{ fontSize: 14, color: RED }} /> Assigned Location
          </Typography>
          <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.4 }}>
            {zoneName && (
              <Typography sx={{ color: 'text.secondary', fontSize: '0.74rem', fontWeight: 600 }}>
                <b>Zone:</b> {zoneName}
              </Typography>
            )}
            {regionName && (
              <Typography sx={{ color: 'text.secondary', fontSize: '0.74rem', fontWeight: 600 }}>
                <b>Region:</b> {regionName}
              </Typography>
            )}
            {branchName && (
              <Typography sx={{ color: 'text.secondary', fontSize: '0.74rem', fontWeight: 600 }}>
                <b>Branch:</b> {branchName}
              </Typography>
            )}
          </Box>
        </Box>
      )}
    </Drawer>
  );
};

export default Sidebar;
