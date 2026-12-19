import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import LoadingState from "../components/LoadingState.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { api } from "../services/api.js";

const EMPTY_FILTERS = {
  search: "",
  project_id: "",
  status: "",
  priority: "",
  assigned_user_id: "",
};
const STATUSES = ["To Do", "In Progress", "Completed", "Blocked"];
const PRIORITIES = ["Low", "Medium", "High", "Critical"];

export default function TasksPage() {
  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [appliedFilters, setAppliedFilters] = useState(EMPTY_FILTERS);
  const [tasks, setTasks] = useState(null);
  const [projects, setProjects] = useState([]);
  const [users, setUsers] = useState([]);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    const params = Object.fromEntries(
      Object.entries(appliedFilters).filter(([, value]) => value),
    );
    setTasks(null);
    setError("");
    Promise.all([api.listTasks(params), api.listProjects(), api.listUsers()])
      .then(([taskItems, projectItems, userItems]) => {
        if (active) {
          setTasks(taskItems);
          setProjects(projectItems);
          setUsers(userItems);
        }
      })
      .catch((reason) => {
        if (active) {
          setTasks([]);
          setError(reason.message || "Couldn't load tasks.");
        }
      });
    return () => {
      active = false;
    };
  }, [appliedFilters]);

  function applyFilters(event) {
    event.preventDefault();
    setAppliedFilters({ ...filters });
  }

  function clearFilters() {
    setFilters({ ...EMPTY_FILTERS });
    setAppliedFilters({ ...EMPTY_FILTERS });
  }

  if (!tasks) return error ? <p className="error" role="alert">{error}</p> : <LoadingState label="Loading tasks…" />;

  const usersById = Object.fromEntries(users.map((user) => [user.id, user]));
  const ownedProjectIds = new Set(projects.map((project) => project.id));

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <p className="eyebrow">KEEP WORK MOVING</p>
          <h2>Tasks</h2>
          <p>Find tasks across your projects and assignments.</p>
        </div>
        <Link to="/tasks/new" className="button-primary">+ New task</Link>
      </div>
      {error && <p className="error" role="alert">{error}</p>}

      <form className="panel filter-panel" onSubmit={applyFilters}>
        <label className="search-filter">
          Search
          <input
            type="search"
            placeholder="Search title or description"
            value={filters.search}
            onChange={(event) => setFilters({ ...filters, search: event.target.value })}
          />
        </label>
        <label>
          Project
          <select
            value={filters.project_id}
            onChange={(event) => setFilters({ ...filters, project_id: event.target.value })}
          >
            <option value="">All projects</option>
            {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
          </select>
        </label>
        <label>
          Status
          <select
            value={filters.status}
            onChange={(event) => setFilters({ ...filters, status: event.target.value })}
          >
            <option value="">All statuses</option>
            {STATUSES.map((status) => <option key={status}>{status}</option>)}
          </select>
        </label>
        <label>
          Priority
          <select
            value={filters.priority}
            onChange={(event) => setFilters({ ...filters, priority: event.target.value })}
          >
            <option value="">All priorities</option>
            {PRIORITIES.map((priority) => <option key={priority}>{priority}</option>)}
          </select>
        </label>
        <label>
          Assigned user
          <select
            value={filters.assigned_user_id}
            onChange={(event) => setFilters({ ...filters, assigned_user_id: event.target.value })}
          >
            <option value="">Anyone</option>
            {users.map((user) => (
              <option key={user.id} value={user.id}>
                {user.first_name} {user.last_name} (@{user.username})
              </option>
            ))}
          </select>
        </label>
        <div className="filter-actions">
          <button type="submit" className="button-primary">Apply filters</button>
          <button type="button" className="button-secondary" onClick={clearFilters}>Clear</button>
        </div>
      </form>

      <section className="panel">
        <div className="section-heading">
          <div>
            <h2>All visible tasks <span className="heading-count">{tasks.length}</span></h2>
            <p>Tasks in projects you own and tasks assigned to you.</p>
          </div>
        </div>
        {tasks.length === 0 ? (
          <div className="empty-state">
            <h3>No matching tasks</h3>
            <p>Try changing or clearing the filters, or create a new task.</p>
          </div>
        ) : (
          <div className="task-list">
            {tasks.map((task) => {
              const assignedUser = usersById[task.assigned_user_id];
              return (
                <article className="task-row" key={task.id}>
                  <Link className="task-row-title" to={`/tasks/${task.id}`}>
                    {task.title}
                    <small>{task.description || "No description"}</small>
                  </Link>
                  {ownedProjectIds.has(task.project_id)
                    ? (
                      <Link className="task-project-link" to={`/projects/${task.project_id}`}>
                        {task.project_name || "Project"}
                      </Link>
                    )
                    : <span className="task-project-link">{task.project_name || "Project"}</span>}
                  <span className="task-assignee">
                    {assignedUser ? `${assignedUser.first_name} ${assignedUser.last_name}` : "Unassigned"}
                  </span>
                  <StatusBadge value={task.priority} />
                  <StatusBadge value={task.status} />
                  <span className="task-due">{task.due_date || "No due date"}</span>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
}
