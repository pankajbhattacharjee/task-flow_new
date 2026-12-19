import { useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext.jsx";

const navigation = [
  { to: "/dashboard", label: "Dashboard", mark: "D" },
  { to: "/projects", label: "Projects", mark: "P" },
  { to: "/tasks", label: "Tasks", mark: "T" },
];

const titles = [
  ["/dashboard", "Dashboard"],
  ["/projects", "Projects"],
  ["/tasks", "Tasks"],
];

export default function AppLayout() {
  const { user, signOut } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [logoutError, setLogoutError] = useState("");
  const title = titles.find(([path]) => location.pathname.startsWith(path))?.[1] || "TaskFlow";

  async function handleSignOut() {
    setLogoutError("");
    try {
      await signOut();
      navigate("/login", { replace: true });
    } catch {
      setLogoutError("Couldn't sign out. Please try again.");
    }
  }

  const initials = `${user.first_name?.[0] || ""}${user.last_name?.[0] || ""}`.toUpperCase();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <NavLink className="brand" to="/dashboard" aria-label="TaskFlow home">
          <span className="brand-mark">TF</span>
          <span>TaskFlow</span>
        </NavLink>
        <p className="nav-caption">WORKSPACE</p>
        <nav className="side-nav" aria-label="Main navigation">
          {navigation.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) => `nav-link${isActive ? " active" : ""}`}
            >
              <span className="nav-mark" aria-hidden="true">{item.mark}</span>
              {item.label}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <p>Stay focused. Make progress.</p>
          <button type="button" className="sidebar-signout" onClick={handleSignOut}>
            Sign out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div>
            <p className="topbar-kicker">STUDENT WORKSPACE</p>
            <h1>{title}</h1>
          </div>
          <div className="topbar-account">
            <span className="avatar" aria-hidden="true">{initials || "U"}</span>
            <span className="account-name">
              <strong>{user.first_name} {user.last_name}</strong>
              <small>{user.email}</small>
            </span>
          </div>
        </header>
        {logoutError && <p className="error app-error" role="alert">{logoutError}</p>}
        <main className="page-content"><Outlet /></main>
      </div>
    </div>
  );
}
