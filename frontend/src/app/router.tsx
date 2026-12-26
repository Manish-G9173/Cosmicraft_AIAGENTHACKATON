import { Navigate, createBrowserRouter } from "react-router-dom";
import { useAuth } from "@/app/AuthContext";
import { PortalLayout } from "@/components/PortalLayout";
import { AssistantPage } from "@/features/assistant/AssistantPage";
import { ClaimDetailPage } from "@/features/claims/ClaimDetailPage";
import { ClaimsListPage } from "@/features/claims/ClaimsListPage";
import { CreateClaimPage } from "@/features/claims/CreateClaimPage";
import { DashboardPage } from "@/features/dashboard/DashboardPage";
import { FarmsPoliciesPage } from "@/features/farms/FarmsPoliciesPage";
import { AuthPage } from "@/features/public/AuthPage";
import { LandingPage } from "@/features/public/LandingPage";
import { SettingsPage } from "@/features/settings/SettingsPage";
import { SystemStatusPage } from "@/features/system/SystemStatusPage";
import { TasksRemindersPage } from "@/features/tasks/TasksRemindersPage";

// eslint-disable-next-line react-refresh/only-export-components
function ProtectedPortal() {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#f5f6f2] text-sm text-slate-600">
        Loading ClaimSaathi…
      </div>
    );
  }
  if (!user) return <Navigate to="/auth" replace />;
  return <PortalLayout />;
}

export const router = createBrowserRouter([
  { path: "/", element: <LandingPage /> },
  { path: "/auth", element: <AuthPage /> },
  {
    path: "/app",
    element: <ProtectedPortal />,
    children: [
      { index: true, element: <DashboardPage /> },
      { path: "claims", element: <ClaimsListPage /> },
      { path: "claims/new", element: <CreateClaimPage /> },
      { path: "claims/:claimId", element: <ClaimDetailPage /> },
      { path: "farms", element: <FarmsPoliciesPage /> },
      { path: "assistant", element: <AssistantPage /> },
      { path: "tasks", element: <TasksRemindersPage /> },
      { path: "settings", element: <SettingsPage /> },
      { path: "system", element: <SystemStatusPage /> },
    ],
  },
  { path: "*", element: <Navigate to="/" replace /> },
]);
