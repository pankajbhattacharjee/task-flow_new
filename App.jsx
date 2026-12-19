import { useEffect, useMemo, useState } from "react";
import { ApiError, api } from "./api.js";

const COLUMNS = [
  { key: "todo", label: "To do" },
  { key: "doing", label: "In progress" },
  { key: "done", label: "Done" },
];
const PRIORITIES = ["low", "medium", "high"];

export default function App() {
  const [user, setUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);
  const [authMode, setAuthMode] = useState("login");
  const [authEmail, setAuthEmail] = useState("");
  const [authPassword, setAuthPassword] = useState("");
  const [authBusy, setAuthBusy] = useState(false);
  const [authError, setAuthError] = useState("");
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [query, setQuery] = useState("");
  const [form, setForm] = useState({ title: "", notes: "", priority: "medium" });

  useEffect(() => {
    let active = true;
    api.me()
      .then((account) => {
        if (active) setUser(account);
      })
      .catch((reason) => {
        if (active && reason.status !== 401) {
          setAuthError("Couldn't verify your session. Check your connection and try again.");
        }
      })
      .finally(() => {
        if (active) setAuthLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!user) {
      setTasks([]);
      setLoading(false);
      return undefined;
    }

    let active = true;
    setLoading(true);
    setError("");
    api.list()
      .then((items) => {
        if (active) setTasks(items);
      })
      .catch((reason) => {
        if (!active) return;
        if (reason.status === 401) {
          setAuthError("Your session expired. Please sign in again.");
          setUser(null);
        } else {
          setError("Couldn't load your tasks. Check your connection and try again.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [user]);

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? tasks.filter((t) => (t.title + t.notes).toLowerCase().includes(q)) : tasks;
  }, [tasks, query]);

  async function authenticate(e) {
    e.preventDefault();
    setAuthBusy(true);
    setAuthError("");
    try {
      const credentials = { email: authEmail, password: authPassword };
      const account = authMode === "register"
        ? await api.register(credentials)
        : await api.login(credentials);
      setUser(account);
      setAuthPassword("");
    } catch (reason) {
      setAuthError(reason instanceof ApiError ? reason.message : "Couldn't complete sign in. Try again.");
    } finally {
      setAuthBusy(false);
    }
  }

  async function signOut() {
    setError("");
    try {
      await api.logout();
      setUser(null);
      setTasks([]);
      setAuthMode("login");
      setAuthPassword("");
      setAuthError("");
    } catch {
      setError("Couldn't sign out. Please try again.");
    }
  }

  async function addTask(e) {
    e.preventDefault();
    if (!form.title.trim()) return;
    try {
      const created = await api.create(form);
      setTasks((prev) => [created, ...prev]);
      setForm({ title: "", notes: "", priority: form.priority });
      setError("");
    } catch (reason) {
      if (reason.status === 401) {
        setAuthError("Your session expired. Please sign in again.");
        setUser(null);
      } else {
        setError("Couldn't add the task. Try again.");
      }
    }
  }

  async function changeTask(id, changes) {
    const previous = tasks;
    setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, ...changes } : t)));
    try {
      await api.update(id, changes);
    } catch (reason) {
      setTasks(previous);
      if (reason.status === 401) {
        setAuthError("Your session expired. Please sign in again.");
        setUser(null);
      } else {
        setError("Couldn't save that change.");
      }
    }
  }

  async function removeTask(id) {
    const previous = tasks;
    setTasks((prev) => prev.filter((t) => t.id !== id));
    try {
      await api.remove(id);
    } catch (reason) {
      setTasks(previous);
      if (reason.status === 401) {
        setAuthError("Your session expired. Please sign in again.");
        setUser(null);
      } else {
        setError("Couldn't delete the task.");
      }
    }
  }

  function changeAuthMode(mode) {
    setAuthMode(mode);
    setAuthError("");
    setAuthPassword("");
  }

  if (authLoading) {
    return <main className="auth-page"><p className="muted">Checking your session…</p></main>;
  }

  if (!user) {
    const registering = authMode === "register";
    return (
      <main className="auth-page">
        <section className="auth-card" aria-labelledby="auth-title">
          <div className="auth-mark" aria-hidden="true">TF</div>
          <p className="auth-eyebrow">Your personal workspace</p>
          <h1 id="auth-title">{registering ? "Create your account" : "Welcome back"}</h1>
          <p className="auth-description">
            {registering
              ? "Sign up to keep your tasks private and in sync."
              : "Sign in to pick up where you left off."}
          </p>
          <form className="auth-form" onSubmit={authenticate}>
            <label>
              Email
              <input
                type="email"
                name="email"
                autoComplete="email"
                required
                maxLength={254}
                value={authEmail}
                onChange={(e) => setAuthEmail(e.target.value)}
              />
            </label>
            <label>
              Password
              <input
                type="password"
                name="password"
                autoComplete={registering ? "new-password" : "current-password"}
                required
                minLength={8}
                maxLength={128}
                value={authPassword}
                onChange={(e) => setAuthPassword(e.target.value)}
              />
              {registering && <span className="field-hint">Use at least 8 characters.</span>}
            </label>
            {authError && <p className="error" role="alert">{authError}</p>}
            <button className="auth-submit" type="submit" disabled={authBusy}>
              {authBusy ? "Please wait…" : registering ? "Create account" : "Sign in"}
            </button>
          </form>
          <p className="auth-switch">
            {registering ? "Already have an account?" : "New to TaskFlow?"}
            <button
              type="button"
              onClick={() => changeAuthMode(registering ? "login" : "register")}
            >
              {registering ? "Sign in" : "Create an account"}
            </button>
          </p>
        </section>
      </main>
    );
  }

  const done = tasks.filter((t) => t.status === "done").length;

  return (
    <div className="app">
      <header className="top">
        <h1>TaskFlow</h1>
        <p className="progress">
          {tasks.length === 0 ? "No tasks yet" : `${done} of ${tasks.length} finished`}
        </p>
        <input
          className="search"
          type="search"
          placeholder="Search tasks"
          aria-label="Search tasks"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
        <div className="account">
          <span>{user.email}</span>
          <button type="button" className="sign-out" onClick={signOut}>Sign out</button>
        </div>
      </header>

      <form className="composer" onSubmit={addTask}>
        <input
          required
          maxLength={200}
          placeholder="What needs doing?"
          aria-label="Task title"
          value={form.title}
          onChange={(e) => setForm({ ...form, title: e.target.value })}
        />
        <input
          placeholder="Notes (optional)"
          aria-label="Notes"
          value={form.notes}
          onChange={(e) => setForm({ ...form, notes: e.target.value })}
        />
        <select
          aria-label="Priority"
          value={form.priority}
          onChange={(e) => setForm({ ...form, priority: e.target.value })}
        >
          {PRIORITIES.map((p) => (
            <option key={p} value={p}>{p} priority</option>
          ))}
        </select>
        <button type="submit">Add task</button>
      </form>

      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p className="muted">Loading tasks…</p>}

      <main className="board">
        {COLUMNS.map((col) => {
          const items = visible.filter((t) => t.status === col.key);
          return (
            <section key={col.key} className={`column ${col.key}`} aria-label={col.label}>
              <h2>
                {col.label} <span className="count">{items.length}</span>
              </h2>
              {items.length === 0 && !loading && (
                <p className="empty muted">
                  {query ? "No matches." : col.key === "todo" ? "Add a task above to begin." : "Nothing here yet."}
                </p>
              )}
              <ul>
                {items.map((t) => (
                  <li key={t.id} className={`card p-${t.priority}`}>
                    <div className="card-head">
                      <strong>{t.title}</strong>
                      <button
                        type="button"
                        className="icon"
                        onClick={() => removeTask(t.id)}
                        aria-label={`Delete ${t.title}`}
                      >
                        Delete
                      </button>
                    </div>
                    {t.notes && <p className="notes">{t.notes}</p>}
                    <div className="card-foot">
                      <select
                        aria-label={`Priority for ${t.title}`}
                        value={t.priority}
                        onChange={(e) => changeTask(t.id, { priority: e.target.value })}
                      >
                        {PRIORITIES.map((p) => <option key={p} value={p}>{p}</option>)}
                      </select>
                      <select
                        aria-label={`Status for ${t.title}`}
                        value={t.status}
                        onChange={(e) => changeTask(t.id, { status: e.target.value })}
                      >
                        {COLUMNS.map((c) => <option key={c.key} value={c.key}>{c.label}</option>)}
                      </select>
                    </div>
                  </li>
                ))}
              </ul>
            </section>
          );
        })}
      </main>
    </div>
  );
}
