import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import LoadingState from "../components/LoadingState.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { api } from "../services/api.js";

const metrics = [
  ["total_projects", "Projects owned", "stat-purple"],
  ["total_tasks_under_owned_projects", "Tasks in your projects", "stat-blue"],
  ["total_tasks_assigned", "Tasks assigned to you", "stat-orange"],
  ["to_do", "To do", "stat-grey"],
  ["in_progress", "In progress", "stat-blue"],
  ["completed", "Completed", "stat-green"],
  ["blocked", "Blocked", "stat-red"],
];

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    api.dashboard()
      .then((result) => {
        if (active) setData(result);
      })
      .catch((reason) => {
        if (active) setError(reason.message || "Couldn't load the dashboard.");
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) return <p className="error" role="alert">{error}</p>;
  if (!data) return <LoadingState label="Loading your dashboard…" />;

  return (
    <div className="page-stack">
      <section className="welcome-panel">
        <div>
          <p className="eyebrow">YOUR OVERVIEW</p>
          <h2>Make progress, one task at a time.</h2>
          <p>Keep projects organized and see what needs your attention today.</p>
        </div>
        <Link className="button-primary" to="/projects/new">Create a project</Link>
      </section>

      <section className="stats-grid" aria-label="Task and project metrics">
        {metrics.map(([key, label, style]) => (
          <article className={`stat-card ${style}`} key={key}>
            <span className="stat-label">{label}</span>
            <strong className="stat-value">{data[key] ?? 0}</strong>
          </article>
        ))}
      </section>

      <section className="panel">
        <div className="section-heading">
          <div>
            <h2>Recent tasks</h2>
            <p>Your latest work across owned projects and assignments.</p>
          </div>
          <Link className="text-link" to="/tasks">View all tasks</Link>
        </div>
        {data.recent_tasks.length === 0 ? (
          <div className="empty-state">
            <h3>No tasks yet</h3>
            <p>Create a project and add tasks to see your progress here.</p>
            <Link to="/projects/new" className="button-primary">Get started</Link>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr><th>Task</th><th>Project</th><th>Priority</th><th>Status</th><th>Due date</th></tr>
              </thead>
              <tbody>
                {data.recent_tasks.map((task) => (
                  <tr key={task.id}>
                    <td><Link className="table-link" to={`/tasks/${task.id}`}>{task.title}</Link></td>
                    <td>{task.project_name || "—"}</td>
                    <td><StatusBadge value={task.priority} /></td>
                    <td><StatusBadge value={task.status} /></td>
                    <td>{task.due_date || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
