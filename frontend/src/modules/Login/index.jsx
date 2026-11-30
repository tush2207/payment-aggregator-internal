import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { getCookie } from '&src/utils/cookies';
import { APPLICATION_ROUTES_URLS } from '&src/routes/routesConfig';
import {
  Box,
  Button,
  IconButton,
  InputAdornment,
  Typography,
  Paper,
} from '@mui/material';
import {
  Visibility,
  VisibilityOff,
  PersonOutline as PersonOutlineIcon,
  LockOutlined as LockOutlinedIcon,
} from '@mui/icons-material';

import { papgLogo, loginLeftside } from '&src/assets';
import { FormField } from '&src/components/form/FormFields';
import FullScreenLoader from '&src/components/feedback/FullScreenLoader';
import { useLogin, DEV_ROLES } from '&src/modules/Login/useLogin';

const FIELD_SX = {
  '& .MuiOutlinedInput-root': {
    borderRadius: '10px',
    fontSize: '0.86rem',
    background: '#f4f7fb',
    transition: 'all 0.2s ease',
    '& fieldset': {
      borderColor: '#d5deea',
      transition: 'border-color 0.2s ease',
    },
    '&:hover fieldset': {
      borderColor: '#004990',
    },
    '&.Mui-focused': {
      background: '#ffffff',
      '& fieldset': {
        borderColor: '#004990',
        borderWidth: '2px',
      },
    },
  },
};

const LABEL_SX = {
  color: '#334155',
  fontWeight: 700,
  mb: 0.4,
  display: 'block',
  fontSize: '0.68rem',
  letterSpacing: '0.5px',
  textTransform: 'uppercase',
};

const LoginModule = () => {
  const navigate = useNavigate();

  useEffect(() => {
    const token =
      getCookie('accessToken') ||
      sessionStorage.getItem('accessToken') ||
      localStorage.getItem('accessToken');
    if (token) {
      navigate(APPLICATION_ROUTES_URLS.DASHBOARD, { replace: true });
    }
  }, [navigate]);

  const {
    login,
    isLoading,
    formik,
    devRole,
    handleRoleSelect,
    isDevOrUat,
  } = useLogin();
  const [showPassword, setShowPassword] = useState(false);

  const { values, errors, touched, handleChange, handleBlur, handleSubmit } = formik;

  return (
    <>
      {isLoading && <FullScreenLoader message="Authenticating credentials with employee directory..." />}

      {/* Main Fullscreen Viewport — 100vh with Zero Scrollbars */}
      <Box
        sx={{
          height: '100vh',
          maxHeight: '100vh',
          width: '100vw',
          maxWidth: '100vw',
          overflow: 'hidden',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          background:
            'radial-gradient(circle at 15% 20%, rgba(0, 73, 144, 0.12) 0%, transparent 45%), ' +
            'radial-gradient(circle at 85% 80%, rgba(205, 32, 38, 0.08) 0%, transparent 45%), ' +
            'linear-gradient(135deg, #e9eff7 0%, #d8e4f2 50%, #c8d9ed 100%)',
          p: { xs: 1.5, sm: 2.5, md: 3 },
          boxSizing: 'border-box',
          position: 'relative',
        }}
      >
        {/* Soft Background Ambient Shapes */}
        <Box
          sx={{
            position: 'absolute',
            top: -60,
            left: -60,
            width: 340,
            height: 340,
            borderRadius: '50%',
            background: 'radial-gradient(circle, rgba(0, 73, 144, 0.09) 0%, rgba(0, 73, 144, 0) 70%)',
            pointerEvents: 'none',
          }}
        />
        <Box
          sx={{
            position: 'absolute',
            bottom: -60,
            right: -60,
            width: 340,
            height: 340,
            borderRadius: '50%',
            background: 'radial-gradient(circle, rgba(205, 32, 38, 0.07) 0%, rgba(205, 32, 38, 0) 70%)',
            pointerEvents: 'none',
          }}
        />

        {/* Unified Card Container */}
        <Paper
          elevation={0}
          sx={{
            width: '100%',
            maxWidth: { xs: 440, sm: 520, md: 1140, lg: 1200 },
            height: { xs: 'auto', md: '580px' },
            maxHeight: { xs: '96vh', md: '92vh' },
            borderRadius: '24px',
            overflow: 'hidden',
            display: 'flex',
            boxShadow: '0 25px 60px -12px rgba(0, 43, 85, 0.28), 0 8px 24px -8px rgba(0, 0, 0, 0.08)',
            border: '1px solid rgba(255, 255, 255, 0.85)',
            background: '#ffffff',
            position: 'relative',
            zIndex: 1,
          }}
        >
          {/* ════════════════════════════════════════════════════════════
              LEFT PANEL — Full Uncropped Infographic Poster (Steps 1–7)
          ════════════════════════════════════════════════════════════ */}
          <Box
            sx={{
              display: { xs: 'none', md: 'flex' },
              flex: { md: '1.45 1 0', lg: '1.5 1 0' },
              width: { md: '58%', lg: '60%' },
              height: '100%',
              position: 'relative',
              backgroundColor: '#010e24',
              alignItems: 'center',
              justifyContent: 'center',
              overflow: 'hidden',
            }}
          >
            <Box
              component="img"
              src={loginLeftside}
              alt="Central Bank of India - Payment Aggregator Portal Workflow"
              sx={{
                width: '100%',
                height: '100%',
                objectFit: 'contain',
                objectPosition: 'center',
                display: 'block',
                userSelect: 'none',
              }}
            />
          </Box>

          {/* ════════════════════════════════════════════════════════════
              RIGHT PANEL — Large PAPG Portal Emblem & Login Form
          ════════════════════════════════════════════════════════════ */}
          <Box
            sx={{
              flex: { xs: '1 1 100%', md: '1 1 0' },
              width: { xs: '100%', md: '42%', lg: '40%' },
              p: { xs: 2.5, sm: 3.5, md: 3, lg: 3.5 },
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
              alignItems: 'center',
              backgroundColor: '#ffffff',
              boxSizing: 'border-box',
              overflowY: 'auto',
            }}
          >
            <Box sx={{ maxWidth: 360, width: '100%', mx: 'auto', display: 'flex', flexDirection: 'column' }}>
              {/* 1. Large Official PAPG Portal Emblem */}
              <Box sx={{ textAlign: 'center', mb: 1.4, display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
                <Box
                  component="img"
                  src={papgLogo}
                  alt="Central Bank of India - Payment Aggregator Portal"
                  sx={{
                    height: { xs: 90, sm: 110, md: 120, lg: 130 },
                    maxHeight: 135,
                    width: 'auto',
                    objectFit: 'contain',
                    filter: 'drop-shadow(0 6px 18px rgba(0, 73, 144, 0.18))',
                    transition: 'transform 0.25s ease',
                    '&:hover': {
                      transform: 'scale(1.02)',
                    },
                  }}
                />
                <Box
                  sx={{
                    height: 3,
                    width: 44,
                    mx: 'auto',
                    mt: 1.0,
                    borderRadius: 2,
                    background: 'linear-gradient(90deg, #c0392b, #e74c3c)',
                  }}
                />
                <Typography variant="body2" sx={{ color: '#475569', fontSize: '0.78rem', mt: 0.6, fontWeight: 600 }}>
                  Sign in to access your PAPG operations console
                </Typography>
              </Box>

              {/* 2. UAT & DEV Quick Role Buttons (CO, ZO, RO, BO) */}
              {isDevOrUat && (
                <Box
                  sx={{
                    width: '100%',
                    mb: 1.4,
                    p: 1.0,
                    borderRadius: '12px',
                    background: 'rgba(0, 73, 144, 0.04)',
                    border: '1px solid rgba(0, 73, 144, 0.15)',
                  }}
                >
                  <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 0.6, px: 0.4 }}>
                    <Typography
                      variant="caption"
                      sx={{
                        fontWeight: 800,
                        color: '#004990',
                        fontSize: '0.67rem',
                        letterSpacing: '0.5px',
                        textTransform: 'uppercase',
                      }}
                    >
                      ⚡ UAT & DEV ROLE SELECTOR
                    </Typography>
                    <Typography variant="caption" sx={{ fontSize: '0.62rem', color: '#64748b', fontWeight: 700 }}>
                      ROLE: {devRole}
                    </Typography>
                  </Box>

                  <Box sx={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 0.8 }}>
                    {DEV_ROLES.map(({ role, label, pfId, color }) => {
                      const isSelected = devRole === role;
                      return (
                        <Button
                          key={role}
                          variant={isSelected ? 'contained' : 'outlined'}
                          size="small"
                          onClick={() => handleRoleSelect(role, pfId)}
                          sx={{
                            minWidth: 'unset',
                            height: 30,
                            fontSize: '0.74rem',
                            fontWeight: 800,
                            borderRadius: '8px',
                            textTransform: 'none',
                            borderColor: isSelected ? color : '#cbd5e1',
                            background: isSelected ? `${color} !important` : '#ffffff',
                            color: isSelected ? '#ffffff !important' : '#334155',
                            boxShadow: isSelected ? `0 4px 10px ${color}40` : 'none',
                            '&:hover': {
                              background: isSelected ? `${color} !important` : `${color}10`,
                              borderColor: color,
                            },
                          }}
                        >
                          {label}
                        </Button>
                      );
                    })}
                  </Box>
                </Box>
              )}

              {/* 3. Form Inputs */}
              <Box
                component="form"
                onSubmit={handleSubmit}
                sx={{ width: '100%', display: 'flex', flexDirection: 'column', gap: 1.3 }}
              >
                {/* Username Input */}
                <Box>
                  <Typography variant="caption" sx={LABEL_SX}>
                    PF ID / USERNAME
                  </Typography>
                  <FormField
                    name="username"
                    placeholder="Enter your Bank PF ID"
                    fullWidth
                    autoComplete="username"
                    value={values?.username ?? ''}
                    onChange={handleChange}
                    onBlur={handleBlur}
                    helperText={touched?.username && errors?.username}
                    sx={FIELD_SX}
                    InputProps={{
                      startAdornment: (
                        <InputAdornment position="start">
                          <PersonOutlineIcon sx={{ color: '#004990', fontSize: 19 }} />
                        </InputAdornment>
                      ),
                    }}
                  />
                </Box>

                {/* Password Input */}
                <Box>
                  <Typography variant="caption" sx={LABEL_SX}>
                    PORTAL PASSWORD
                  </Typography>
                  <FormField
                    name="password"
                    type={showPassword ? 'text' : 'password'}
                    placeholder="Enter your password"
                    fullWidth
                    autoComplete="current-password"
                    value={values?.password ?? ''}
                    onChange={handleChange}
                    onBlur={handleBlur}
                    helperText={touched?.password && errors?.password}
                    sx={FIELD_SX}
                    InputProps={{
                      startAdornment: (
                        <InputAdornment position="start">
                          <LockOutlinedIcon sx={{ color: '#004990', fontSize: 19 }} />
                        </InputAdornment>
                      ),
                      endAdornment: (
                        <InputAdornment position="end">
                          <IconButton
                            onClick={() => setShowPassword((p) => !p)}
                            edge="end"
                            size="small"
                            aria-label="toggle password visibility"
                            sx={{ color: '#64748b', '&:hover': { color: '#004990' } }}
                          >
                            {showPassword ? <VisibilityOff fontSize="small" /> : <Visibility fontSize="small" />}
                          </IconButton>
                        </InputAdornment>
                      ),
                    }}
                  />
                </Box>

                {/* Bank Brand SIGN IN Button */}
                <Button
                  type="submit"
                  variant="contained"
                  color="primary"
                  disabled={isLoading}
                  sx={{
                    mt: 0.4,
                    height: 44,
                    borderRadius: '10px',
                    fontWeight: 800,
                    fontSize: '0.88rem',
                    letterSpacing: '0.8px',
                    background: 'linear-gradient(90deg, #003366 0%, #004990 100%) !important',
                    boxShadow: '0 4px 14px rgba(0, 73, 144, 0.35)',
                    textTransform: 'uppercase',
                    transition: 'all 0.2s ease',
                    '&:hover': {
                      background: 'linear-gradient(90deg, #002244 0%, #003366 100%) !important',
                      boxShadow: '0 6px 20px rgba(0, 73, 144, 0.45)',
                      transform: 'translateY(-1px)',
                    },
                  }}
                >
                  {isLoading
                    ? 'SIGNING IN...'
                    : isDevOrUat
                    ? `SIGN IN AS ${devRole}`
                    : 'SIGN IN'}
                </Button>
              </Box>

              {/* 4. Security Footnote */}
              <Box
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  gap: 0.5,
                  mt: 1.4,
                }}
              >
                <Typography sx={{ fontSize: '0.66rem', color: '#64748b', fontWeight: 600 }}>
                  🔒 256-Bit SSL Encrypted Banking Gateway
                </Typography>
              </Box>

              {/* 5. Footer Copyright */}
              <Typography
                variant="caption"
                sx={{
                  color: '#94a3b8',
                  textAlign: 'center',
                  fontSize: '0.64rem',
                  lineHeight: 1.4,
                  mt: 1.0,
                  pt: 0.8,
                  borderTop: '1px solid #f1f5f9',
                  width: '100%',
                }}
              >
                © {new Date().getFullYear()} Central Bank of India.
                <br />
                All rights reserved. Authorised banking personnel only.
              </Typography>
            </Box>
          </Box>
        </Paper>
      </Box>
    </>
  );
};

export default LoginModule;
