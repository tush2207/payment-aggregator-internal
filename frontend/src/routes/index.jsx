import React, { Suspense, useState, useEffect } from 'react';
import FullScreenLoader from '&src/components/feedback/FullScreenLoader';
import { user_role } from '&src/constants/PaymentAggregratorConstant';
import ProtectedLayout from '&src/components/layout/ProtectedLayout';
import PageErrorBoundary from '&src/components/layout/PageErrorBoundary';
import NetworkStatusBanner from '&src/components/common/NetworkStatusBanner';
import { getCookie } from '&src/utils/cookies';
import { Navigate, Route, Routes } from 'react-router-dom';
import {
  APPLICATION_ROUTES_URLS,
  DEFAULT_ROUTES,
  PROTECTED_ROUTES,
  PUBLIC_ERROR_ROUTES,
} from '&src/routes/routesConfig';

const RouteTitle = ({ title, children }) => {
  useEffect(() => {
    document.title = title || 'Payment Aggregator Portal';
  }, [title]);
  return children;
};

const ProtectedRoute = ({ element, allowedRoles, userRole, redirectTo }) => {
  const role = userRole || sessionStorage.getItem('role') || localStorage.getItem('role') || 'CO';
  if (allowedRoles && role !== 'ADMIN' && !allowedRoles.includes(role)) {
    return <Navigate to={redirectTo || APPLICATION_ROUTES_URLS.ACCESS_DENIED} replace />;
  }
  return element || <Navigate to={redirectTo || APPLICATION_ROUTES_URLS.DASHBOARD} replace />;
};

const renderRoutes = (routes, userRole) => {
  return routes.map((route) => {
    return (
      <Route
        key={route.path}
        path={route.path}
        element={
          <PageErrorBoundary pageName={route.path}>
            <RouteTitle title={route.pageTitle}>
              <Suspense fallback={<FullScreenLoader />}>
                <ProtectedRoute
                  element={route.element}
                  allowedRoles={route.allowedRoles}
                  userRole={userRole}
                  redirectTo={APPLICATION_ROUTES_URLS.ACCESS_DENIED}
                />
              </Suspense>
            </RouteTitle>
          </PageErrorBoundary>
        }
      />
    );
  });
};

const PublicRoutes = () => (
  <Routes>
    {renderRoutes(DEFAULT_ROUTES)}
    {renderRoutes(PUBLIC_ERROR_ROUTES)}
    <Route
      path="/"
      element={<Navigate to={APPLICATION_ROUTES_URLS.LOGIN} replace />}
    />
    <Route
      path="*"
      element={<Navigate to={APPLICATION_ROUTES_URLS.LOGIN} replace />}
    />
  </Routes>
);

const ProtectedRoutes = ({ userRole }) => {
  return (
    <Routes>
      <Route element={<ProtectedLayout />}>
        {renderRoutes(PROTECTED_ROUTES, userRole)}
      </Route>
      {renderRoutes(PUBLIC_ERROR_ROUTES)}
      {/* If authenticated user visits /login, redirect straight to /dashboard */}
      <Route
        path="/login"
        element={<Navigate to={APPLICATION_ROUTES_URLS.DASHBOARD} replace />}
      />
      <Route
        path="/"
        element={<Navigate to={APPLICATION_ROUTES_URLS.DASHBOARD} replace />}
      />
      <Route
        path="*"
        element={<Navigate to={APPLICATION_ROUTES_URLS.NOT_FOUND} replace />}
      />
    </Routes>
  );
};

const checkIsAuthenticated = () => {
  if (typeof window === 'undefined') return false;
  return Boolean(
    getCookie('accessToken') ||
    sessionStorage.getItem('accessToken') ||
    localStorage.getItem('accessToken')
  );
};

const getEffectiveUserRole = () => {
  if (typeof window === 'undefined') return 'CO';
  return (
    sessionStorage.getItem('role') ||
    localStorage.getItem('role') ||
    getCookie('role') ||
    user_role ||
    'CO'
  );
};

const RoutingProvider = () => {
  const [isAuthenticated, setIsAuthenticated] = useState(checkIsAuthenticated);
  const [activeRole, setActiveRole] = useState(getEffectiveUserRole);

  useEffect(() => {
    const handleSessionChange = () => {
      const auth = checkIsAuthenticated();
      const role = getEffectiveUserRole();
      setIsAuthenticated(auth);
      setActiveRole(role);
    };

    window.addEventListener('user-session-changed', handleSessionChange);
    window.addEventListener('storage', handleSessionChange);

    return () => {
      window.removeEventListener('user-session-changed', handleSessionChange);
      window.removeEventListener('storage', handleSessionChange);
    };
  }, []);

  return (
    <>
      <NetworkStatusBanner />
      <Suspense fallback={<FullScreenLoader />}>
        {isAuthenticated ? <ProtectedRoutes userRole={activeRole} /> : <PublicRoutes />}
      </Suspense>
    </>
  );
};

export default RoutingProvider;
