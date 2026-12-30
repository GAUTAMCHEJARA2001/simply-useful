import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { AuthProvider, useAuth } from "@/contexts/AuthContext";
import { WarehouseProvider } from "@/contexts/WarehouseContext";
import { DataProvider } from "@/contexts/DataContext";
import { getRoleDashboard } from "@/contexts/AuthContext";
import React from "react";

import Login from "./features/auth/Login";
import AppLayout from "./components/AppLayout";
import ErrorBoundary from "./components/ErrorBoundary";

import { Suspense, lazy } from "react";

// Safe wrapper for React.lazy to handle chunk load errors gracefully by reloading the page ONCE
const safeLazy = (importFn: () => Promise<{ default: React.ComponentType<any> }>, name: string) => {
  return lazy(async () => {
    try {
      const result = await importFn();
      sessionStorage.removeItem(`reloaded_${name}`);
      return result;
    } catch (error) {
      const hasReloaded = sessionStorage.getItem(`reloaded_${name}`);
      if (!hasReloaded) {
        console.warn(`Dynamic import failed for ${name}, reloading page:`, error);
        sessionStorage.setItem(`reloaded_${name}`, 'true');
        window.location.reload();
        return { default: () => null };
      } else {
        console.error(`Dynamic import failed again for ${name} after reload. Giving up.`, error);
        return { 
          default: () => (
            <div className="p-8 text-center bg-red-50 border border-red-200 rounded-lg m-4">
              <h3 className="text-lg font-semibold text-red-700 mb-2">Failed to load page component</h3>
              <p className="text-red-600 mb-4">Please clear your browser cache and refresh the page.</p>
              <button onClick={() => window.location.reload()} className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700">Force Refresh</button>
            </div>
          ) 
        };
      }
    }
  });
};

const SalesDashboard = safeLazy(() => import("./pages/SalesDashboard"), "SalesDashboard");
const OrderPage = safeLazy(() => import("./pages/OrderPage"), "OrderPage");
const EstimateGenerator = safeLazy(() => import("./pages/EstimateGenerator"), "EstimateGenerator");
const EstimateList = safeLazy(() => import("./pages/EstimateList"), "EstimateList");
const MyOrders = safeLazy(() => import("./pages/MyOrders"), "MyOrders");
const AdminDashboard = safeLazy(() => import("./pages/AdminDashboard"), "AdminDashboard");
const DealerManagement = safeLazy(() => import("./pages/DealerManagement"), "DealerManagement");
const DistributorManagement = safeLazy(() => import("./pages/DistributorManagement"), "DistributorManagement");
const UserManagement = safeLazy(() => import("./pages/UserManagement"), "UserManagement");
const HRDashboard = safeLazy(() => import("./pages/HRDashboard"), "HRDashboard");
const InventoryDashboard = safeLazy(() => import("./pages/InventoryDashboard"), "InventoryDashboard");
const InventoryManagement = safeLazy(() => import('@/pages/InventoryManagement'), "InventoryManagement");
const HRManagement = safeLazy(() => import('@/pages/HRManagement'), "HRManagement");
const DeletedLedgerEntriesPage = safeLazy(() => import('@/pages/HRManagement/DeletedLedgerEntriesPage'), "DeletedLedgerEntriesPage");
const DispatchOrderPage = safeLazy(() => import('@/pages/DispatchOrderPage'), "DispatchOrderPage");
const WarehouseManagement = safeLazy(() => import("./pages/WarehouseManagement"), "WarehouseManagement");
const VisitTracking = safeLazy(() => import("./pages/VisitTracking"), "VisitTracking");
const ExpenseEntry = safeLazy(() => import("./pages/ExpenseEntry"), "ExpenseEntry");
const Reports = safeLazy(() => import("./pages/Reports"), "Reports");
const DailyPlannerPage = safeLazy(() => import("./pages/DailyPlannerPage"), "DailyPlannerPage");
const SettingsPage = safeLazy(() => import("./pages/SettingsPage"), "SettingsPage");
const NotFound = safeLazy(() => import("./pages/NotFound"), "NotFound");
const BOMManagement = safeLazy(() => import("./pages/BOMManagement"), "BOMManagement");
const ReturnedOrders = safeLazy(() => import("./pages/ReturnedOrders"), "ReturnedOrders");
const RejectedOrders = safeLazy(() => import("./pages/RejectedOrders"), "RejectedOrders");
const BankRtgsHubPage = safeLazy(() => import("./pages/BankRtgsHubPage"), "BankRtgsHubPage");
const SalesLedgerRequestsPage = safeLazy(() => import("./pages/SalesLedgerRequestsPage"), "SalesLedgerRequestsPage");
const NewLedgerRequest = safeLazy(() => import("./pages/NewLedgerRequest"), "NewLedgerRequest");
const SubmitPaymentPage = safeLazy(() => import("./pages/SubmitPaymentPage"), "SubmitPaymentPage");
const AdminPaymentsPage = safeLazy(() => import("./pages/AdminPaymentsPage"), "AdminPaymentsPage");
const AdminLedgerRequestsPage = safeLazy(() => import("./pages/AdminLedgerRequestsPage"), "AdminLedgerRequestsPage");
const CreatePurchaseOrder = safeLazy(() => import("./pages/CreatePurchaseOrder"), "CreatePurchaseOrder");
const GlobalInventory = safeLazy(() => import("./pages/GlobalInventory"), "GlobalInventory");
const LeadsPage = safeLazy(() => import("./pages/CRM/LeadsPage"), "LeadsPage");
const SOMapping = safeLazy(() => import("./pages/SOMapping"), "SOMapping");
const MyTerritory = safeLazy(() => import("./pages/MyTerritory"), "MyTerritory");
const AuditLogsPage = safeLazy(() => import("./pages/AuditLogsPage"), "AuditLogsPage");
const OnboardingRequestsPage = safeLazy(() => import("./pages/OnboardingRequestsPage"), "OnboardingRequestsPage");
const AdminOnboardingPage = safeLazy(() => import("./pages/AdminOnboardingPage"), "AdminOnboardingPage");
const PrintableOnboardingForm = safeLazy(() => import("./pages/PrintableOnboardingForm"), "PrintableOnboardingForm");
const DailyTravelPage = safeLazy(() => import("./pages/DailyTravelPage"), "DailyTravelPage");
const SalesTargetsPage = safeLazy(() => import("./pages/SalesTargetsPage"), "SalesTargetsPage");
const PublicLandingPage = safeLazy(() => import("./pages/PublicLandingPage"), "PublicLandingPage");
const PartyLedgerPage = safeLazy(() => import("./pages/PartyLedgerPage"), "PartyLedgerPage");
const RaiseCNDiscountPage = safeLazy(() => import("./pages/RaiseCNDiscountPage"), "RaiseCNDiscountPage");
const CNDiscountManagementPage = safeLazy(() => import("./pages/CNDiscountManagementPage"), "CNDiscountManagementPage");
const DirectorDashboardPage = safeLazy(() => import("./pages/DirectorDashboardPage"), "DirectorDashboardPage");



const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false, // Don't aggressive refetch on tab switch
      staleTime: 1000 * 60 * 5, // Consider data fresh for 5 minutes
      gcTime: 1000 * 60 * 15, // Keep unused data in cache for 15 minutes
    },
  },
});

import { useApiHealth } from './hooks/useApiHealth';

const ProtectedRoute: React.FC<{ children: React.ReactNode, allowedRoles?: string[] }> = ({ children, allowedRoles }) => {
  const { isAuthenticated, loading, user } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (allowedRoles && user && !allowedRoles.includes(user.role)) return <Navigate to="/dashboard" replace />;
  return <AppLayout>{children}</AppLayout>;
};

const HomeRedirect: React.FC = () => {
  const { user, isAuthenticated, loading } = useAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center bg-background"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div></div>;
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <Navigate to={getRoleDashboard(user!.role)} replace />;
};

const RootRoute: React.FC = () => {
  const { isAuthenticated, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div>
      </div>
    );
  }

  // Already authenticated -> go directly to role dashboard
  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  // If installed on mobile as PWA (standalone mode) -> bypass landing page and go straight to login
  const isInstalledPwa = typeof window !== 'undefined' && (
    window.matchMedia('(display-mode: standalone)').matches ||
    (window.navigator as any).standalone === true ||
    document.referrer.includes('android-app://') ||
    window.location.search.includes('source=pwa') ||
    localStorage.getItem('app_installed') === 'true'
  );

  if (isInstalledPwa) {
    return <Navigate to="/login" replace />;
  }

  return <PublicLandingPage />;
};

const App = () => {
  console.log('💎 KAMLA OTS Booting...');

  React.useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Enter') {
        const target = e.target as HTMLElement;
        if (!target) return;

        const tagName = target.tagName.toLowerCase();
        const inputType = tagName === 'input' ? (target as HTMLInputElement).type : '';

        // Only intercept text-like inputs and native selects
        // Explicitly exclude: buttons (Cancel/Save/Submit), checkboxes, radios
        const isTextInput = tagName === 'input' && !['button', 'submit', 'image', 'reset', 'checkbox', 'radio'].includes(inputType);
        const isSelect = tagName === 'select';
        const isTextArea = tagName === 'textarea';

        // Also handle Radix UI closed combobox triggers (shadcn Select)
        const isClosedCombobox = tagName === 'button' && target.getAttribute('role') === 'combobox' && target.getAttribute('aria-expanded') !== 'true';

        if (isTextInput || isSelect || isClosedCombobox) {
          const container = (
            target.closest('form') ||
            target.closest('[role="dialog"]') ||
            target.closest('.form-container') ||
            document.body
          ) as HTMLElement;

          // Only navigate to other text inputs, textareas, and closed combobox triggers — NEVER to buttons
          const selector = [
            'input:not([disabled]):not([type="hidden"]):not([readonly]):not([type="button"]):not([type="submit"]):not([type="reset"]):not([type="checkbox"]):not([type="radio"])',
            'select:not([disabled])',
            'textarea:not([disabled])',
            'button[role="combobox"]:not([disabled])',
          ].join(', ');

          const focusable = Array.from(container.querySelectorAll<HTMLElement>(selector));

          const visibleFocusable = focusable.filter(el => {
            const style = window.getComputedStyle(el);
            return style.display !== 'none' && style.visibility !== 'hidden' && el.offsetWidth > 0 && el.offsetHeight > 0;
          });

          const index = visibleFocusable.indexOf(target);
          if (index > -1 && index < visibleFocusable.length - 1) {
            e.preventDefault();
            visibleFocusable[index + 1].focus();
          }
          // If we're on the last input and press Enter, let the form submit naturally
        }

        // If Enter is pressed on a real Cancel/Close button, let it click (default behavior)
        // No interception needed — browser handles it correctly
      }
    };

    document.addEventListener('keydown', handleKeyDown);

    const handleAppInstalled = () => {
      try {
        localStorage.setItem('app_installed', 'true');
      } catch {}
    };
    window.addEventListener('appinstalled', handleAppInstalled);

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('appinstalled', handleAppInstalled);
    };
  }, []);

  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <TooltipProvider>
          <Toaster />
          <Sonner />
          <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
            <AuthProvider>
              <WarehouseProvider>
                <DataProvider>
                  <Suspense fallback={<div className="min-h-screen flex items-center justify-center bg-background"><div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary"></div></div>}>
                    <Routes>
                      <Route path="/login" element={<Login />} />
                      <Route path="/signup" element={<Navigate to="/login" replace />} />
                      <Route path="/register-company" element={<Navigate to="/" replace />} />
                      <Route path="/signup-company" element={<Navigate to="/" replace />} />
                      <Route path="/" element={<RootRoute />} />
                      <Route path="/landing" element={<RootRoute />} />
                      <Route path="/home" element={<RootRoute />} />
                      <Route path="/dashboard" element={<HomeRedirect />} />
                      <Route path="/portal" element={<HomeRedirect />} />
                      <Route path="/planner" element={<ProtectedRoute><DailyPlannerPage /></ProtectedRoute>} />

                      {/* Sales */}
                      <Route path="/sales" element={<ProtectedRoute><SalesDashboard /></ProtectedRoute>} />
                      <Route path="/sales/targets" element={<ProtectedRoute><SalesTargetsPage /></ProtectedRoute>} />
                      <Route path="/sales/order" element={<ProtectedRoute><OrderPage /></ProtectedRoute>} />
                      <Route path="/sales/order/:id" element={<ProtectedRoute><OrderPage /></ProtectedRoute>} />
                      <Route path="/sales/estimates" element={<ProtectedRoute><EstimateList /></ProtectedRoute>} />
                      <Route path="/sales/estimate" element={<ProtectedRoute><EstimateGenerator /></ProtectedRoute>} />
                      <Route path="/sales/estimate/:id" element={<ProtectedRoute><EstimateGenerator /></ProtectedRoute>} />
                      <Route path="/sales/orders" element={<ProtectedRoute><MyOrders /></ProtectedRoute>} />
                      <Route path="/sales/visits" element={<ProtectedRoute><VisitTracking /></ProtectedRoute>} />
                      <Route path="/sales/travel" element={<ProtectedRoute><DailyTravelPage /></ProtectedRoute>} />
                      <Route path="/travel" element={<Navigate to="/sales/travel" replace />} />
                      <Route path="/sales/expenses" element={<ProtectedRoute><ExpenseEntry /></ProtectedRoute>} />
                      <Route path="/sales/crm" element={<ProtectedRoute><LeadsPage /></ProtectedRoute>} />
                      <Route path="/sales/territory" element={<ProtectedRoute><MyTerritory /></ProtectedRoute>} />
                      <Route path="/sales/ledger-requests" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'SALES']}><SalesLedgerRequestsPage /></ProtectedRoute>} />
                      <Route path="/sales/new-ledger-request" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'SALES']}><NewLedgerRequest /></ProtectedRoute>} />
                      <Route path="/sales/payments/new" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'SALES']}><SubmitPaymentPage /></ProtectedRoute>} />
                      <Route path="/sales/onboarding" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'SALES']}><OnboardingRequestsPage /></ProtectedRoute>} />
                      <Route path="/sales/onboarding/:id/print" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'SALES']}><PrintableOnboardingForm /></ProtectedRoute>} />
                      <Route path="/finance/ledger" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'SALES']}><PartyLedgerPage /></ProtectedRoute>} />
                      <Route path="/finance/cn-requests" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'SALES']}><CNDiscountManagementPage /></ProtectedRoute>} />
                      <Route path="/finance/cn-discount" element={<Navigate to="/finance/cn-requests" replace />} />
                      <Route path="/finance/cn-requests/new" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'SALES']}><RaiseCNDiscountPage /></ProtectedRoute>} />
                      <Route path="/finance/cn-discount/new" element={<Navigate to="/finance/cn-requests/new" replace />} />
                      <Route path="/parties/ledger" element={<Navigate to="/finance/ledger" replace />} />

                      {/* Admin */}
                      <Route path="/admin" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><AdminDashboard /></ProtectedRoute>} />
                      <Route path="/admin/global-inventory" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><GlobalInventory /></ProtectedRoute>} />
                      <Route path="/admin/rejected" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><RejectedOrders /></ProtectedRoute>} />
                      <Route path="/admin/dealers" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><DealerManagement /></ProtectedRoute>} />
                      <Route path="/admin/distributors" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><DistributorManagement /></ProtectedRoute>} />
                      <Route path="/admin/users" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><UserManagement /></ProtectedRoute>} />
                      <Route path="/admin/warehouses" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><WarehouseManagement /></ProtectedRoute>} />
                      <Route path="/admin/bom" element={<ProtectedRoute allowedRoles={['SUPERADMIN']}><BOMManagement /></ProtectedRoute>} />
                      <Route path="/admin/so-mapping" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><SOMapping /></ProtectedRoute>} />
                      <Route path="/admin/activity-logs" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><AuditLogsPage /></ProtectedRoute>} />
                      <Route path="/admin/ledger-requests" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><AdminLedgerRequestsPage /></ProtectedRoute>} />
                      <Route path="/admin/payments" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><AdminPaymentsPage /></ProtectedRoute>} />
                      <Route path="/admin/onboarding" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><AdminOnboardingPage /></ProtectedRoute>} />
                      <Route path="/admin/settings" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN']}><SettingsPage /></ProtectedRoute>} />

                      {/* HR Module */}
                      <Route path="/hr" element={<Navigate to="/hr/manage" replace />} />
                      <Route path="/hr/manage" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'HR']}><HRManagement /></ProtectedRoute>} />
                      <Route path="/hr/deleted-ledger" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'HR']}><DeletedLedgerEntriesPage /></ProtectedRoute>} />
                      <Route path="/hr/rtgs-hub" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'HR', 'INVENTORY']}><BankRtgsHubPage /></ProtectedRoute>} />
                      <Route path="/finance/rtgs-hub" element={<ProtectedRoute allowedRoles={['SUPERADMIN', 'ADMIN', 'HR', 'INVENTORY']}><BankRtgsHubPage /></ProtectedRoute>} />

                      {/* Inventory */}
                      <Route path="/inventory" element={<ProtectedRoute><InventoryDashboard /></ProtectedRoute>} />
                      <Route path="/inventory/manage" element={<ProtectedRoute><InventoryManagement /></ProtectedRoute>} />
                      <Route path="/inventory/dispatch/:id" element={<ProtectedRoute><DispatchOrderPage /></ProtectedRoute>} />
                      <Route path="/inventory/purchase-orders/new" element={<ProtectedRoute><CreatePurchaseOrder /></ProtectedRoute>} />
                      <Route path="/inventory/purchase-orders/edit/:id" element={<ProtectedRoute><CreatePurchaseOrder /></ProtectedRoute>} />
                      <Route path="/inventory/returns" element={<ProtectedRoute><ReturnedOrders /></ProtectedRoute>} />

                      {/* Reports */}
                      <Route path="/reports" element={<ProtectedRoute><Reports /></ProtectedRoute>} />

                      {/* Director Command Center */}
                      <Route path="/director/dashboard" element={<ProtectedRoute allowedRoles={['SUPERADMIN']}><DirectorDashboardPage /></ProtectedRoute>} />

                    </Routes>
                  </Suspense>
                </DataProvider>
              </WarehouseProvider>
            </AuthProvider>
          </BrowserRouter>
        </TooltipProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
};

export default App;
