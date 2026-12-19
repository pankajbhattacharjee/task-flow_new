import { Navigate, Outlet } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

export default function ProtectedRoute({ children }) {
  const { user, authLoading } = useAuth();

  if (authLoading) {
    return <main className="auth-page"><p className="muted">Checking your session…</p></main>;
  }

  return user ? (children || <Outlet />) : <Navigate to="/login" replace />;
}
