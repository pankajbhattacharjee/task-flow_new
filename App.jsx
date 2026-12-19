import { useEffect, useMemo, useState } from "react";
import { api } from "./api.js";

const COLUMNS = [
  { key: "todo", label: "To do" },
  { key: "doing", label: "In progress" },
  { key: "done", label: "Done" },
];
const PRIORITIES = ["low", "medium", "high"];

export default function App() {
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const [form, setForm] = useState({ title: "", notes: "", priority: "medium" });

  useEffect(() => {
    api.list()
      .then(setTasks)
      .catch(() => setError("Can't reach the API. Start the backend on port 8001."))
      .finally(() => setLoading(false));
  }, []);

  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? tasks.filter((t) => (t.title + t.notes).toLowerCase().includes(q)) : tasks;
  }, [tasks, query]);

  async function addTask(e) {
    e.preventDefault();
    if (!form.title.trim()) return;
    try {
      const created = await api.create(form);
      setTasks((prev) => [created, ...prev]);
      setForm({ title: "", notes: "", priority: form.priority });
      setError("");
    } catch {
      setError("Couldn't add the task. Try again.");
    }
  }

  async function changeTask(id, changes) {
    const previous = tasks;
    setTasks((prev) => prev.map((t) => (t.id === id ? { ...t, ...changes } : t)));
    try {
      await api.update(id, changes);
    } catch {
      setTasks(previous);
      setError("Couldn't save that change.");
    }
  }

  async function removeTask(id) {
    const previous = tasks;
    setTasks((prev) => prev.filter((t) => t.id !== id));
    try {
      await api.remove(id);
    } catch {
      setTasks(previous);
      setError("Couldn't delete the task.");
    }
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
                      <button className="icon" onClick={() => removeTask(t.id)} aria-label={`Delete ${t.title}`}>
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
