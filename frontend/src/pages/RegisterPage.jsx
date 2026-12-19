import { Navigate } from "react-router-dom";
import AuthForm from "../components/AuthForm.jsx";
import { useAuth } from "../context/AuthContext.jsx";

export default function RegisterPage() {
  const { user, authLoading } = useAuth();
  if (authLoading) {
    return <main className="auth-page"><p className="muted">Checking your session…</p></main>;
  }
  return user ? <Navigate to="/dashboard" replace /> : <AuthForm mode="register" />;
}
