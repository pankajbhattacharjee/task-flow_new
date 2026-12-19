import { useEffect, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import LoadingState from "../components/LoadingState.jsx";
import { api } from "../services/api.js";

const STATUSES = ["To Do", "In Progress", "Completed", "Blocked"];
const PRIORITIES = ["Low", "Medium", "High", "Critical"];

export default function TaskFormPage() {
  const { taskId } = useParams();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: "",
    description: "",
    project_id: searchParams.get("project_id") || "",
    assigned_user_id: "",
    priority: "Medium",
    status: "To Do",
    due_date: "",
  });
  const [projects, setProjects] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [isOwner, setIsOwner] = useState(!taskId);
  const [taskLoaded, setTaskLoaded] = useState(false);

  useEffect(() => {
    let active = true;
    const requests = [api.listProjects(), api.listUsers()];
    if (taskId) requests.push(api.getTask(taskId));
    Promise.all(requests)
      .then(([projectItems, userItems, task]) => {
        if (!active) return;
        setProjects(projectItems);
        setUsers(userItems);
        if (taskId && task) {
          setTaskLoaded(true);
          const owner = projectItems.some((project) => project.id === task.project_id);
          setIsOwner(owner);
          if (owner) {
            setForm({
              title: task.title,
              description: task.description,
              project_id: task.project_id,
              assigned_user_id: task.assigned_user_id || "",
              priority: task.priority,
              status: task.status,
              due_date: task.due_date || "",
            });
          }
        }
      })
      .catch((reason) => {
        if (active) setError(reason.message || "Couldn't load the task form.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [taskId]);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const values = {
      ...form,
      assigned_user_id: form.assigned_user_id || null,
      due_date: form.due_date || null,
    };
    try {
      const task = taskId
        ? await api.updateTask(taskId, values)
        : await api.createTask(values);
      navigate(`/tasks/${task.id}`);
    } catch (reason) {
      setError(reason.message || "Couldn't save the task.");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <LoadingState label="Loading task form…" />;
  if (error && taskId && !taskLoaded) {
    return <p className="error" role="alert">{error}</p>;
  }
  if (taskId && taskLoaded && !isOwner) {
    return (
      <div className="panel empty-state">
        <h2>Task details are read-only</h2>
        <p>Only the project owner can edit task details. As the assignee, you can update the status.</p>
        <Link to={`/tasks/${taskId}`} className="button-primary">View task</Link>
      </div>
    );
  }
  if (!taskId && projects.length === 0) {
    return (
      <div className="panel empty-state">
        <h2>Create a project first</h2>
        <p>Every task belongs to a project. Create one before adding tasks.</p>
        <Link to="/projects/new" className="button-primary">Create project</Link>
      </div>
    );
  }

  return (
    <div className="form-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">TASK DETAILS</p>
          <h2>{taskId ? "Edit task" : "Create a task"}</h2>
          <p>Describe the work, set a due date, and assign an owner.</p>
        </div>
        <Link to="/tasks" className="button-secondary">Cancel</Link>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <form className="panel form-panel" onSubmit={submit}>
        <label>
          Task title
          <input
            required
            maxLength={200}
            value={form.title}
            onChange={(event) => setForm({ ...form, title: event.target.value })}
          />
        </label>
        <label>
          Description
          <textarea
            rows={4}
            maxLength={10000}
            value={form.description}
            onChange={(event) => setForm({ ...form, description: event.target.value })}
          />
        </label>
        <div className="form-grid">
          <label>
            Project
            <select
              required
              value={form.project_id}
              onChange={(event) => setForm({ ...form, project_id: event.target.value })}
            >
              <option value="">Select a project</option>
              {projects.map((project) => <option key={project.id} value={project.id}>{project.name}</option>)}
            </select>
          </label>
          <label>
            Assign to
            <select
              value={form.assigned_user_id}
              onChange={(event) => setForm({ ...form, assigned_user_id: event.target.value })}
            >
              <option value="">Unassigned</option>
              {users.map((user) => (
                <option key={user.id} value={user.id}>
                  {user.first_name} {user.last_name} (@{user.username})
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="form-grid">
          <label>
            Priority
            <select
              value={form.priority}
              onChange={(event) => setForm({ ...form, priority: event.target.value })}
            >
              {PRIORITIES.map((priority) => <option key={priority}>{priority}</option>)}
            </select>
          </label>
          <label>
            Status
            <select
              value={form.status}
              onChange={(event) => setForm({ ...form, status: event.target.value })}
            >
              {STATUSES.map((status) => <option key={status}>{status}</option>)}
            </select>
          </label>
          <label>
            Due date
            <input
              type="date"
              value={form.due_date}
              onChange={(event) => setForm({ ...form, due_date: event.target.value })}
            />
          </label>
        </div>
        <div className="form-actions">
          <Link to="/tasks" className="button-secondary">Cancel</Link>
          <button className="button-primary" type="submit" disabled={busy}>
            {busy ? "Saving…" : taskId ? "Save changes" : "Create task"}
          </button>
        </div>
      </form>
    </div>
  );
}
