import { Navigate, Outlet } from "react-router";
import { useAuth } from "./AuthContext";
import { LoadingState } from "@/components/States";

export function RequireAuth() {
  const { user, loading } = useAuth();
  if (loading) return <LoadingState label="Checking your session..." />;
  if (!user) return <Navigate to="/login" replace />;
  return <Outlet />;
}

export function RequireAdmin() {
  const { user } = useAuth();
  if (user?.role !== "Admin") return <Navigate to="/" replace />;
  return <Outlet />;
}
