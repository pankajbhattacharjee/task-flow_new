import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
import LoadingState from "../components/LoadingState.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { api } from "../services/api.js";

const STATUSES = ["To Do", "In Progress", "Completed", "Blocked"];

export default function TaskDetailsPage() {
  const { taskId } = useParams();
  const navigate = useNavigate();
  const [task, setTask] = useState(null);
  const [projects, setProjects] = useState([]);
  const [users, setUsers] = useState([]);
  const [error, setError] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([api.getTask(taskId), api.listProjects(), api.listUsers()])
      .then(([taskData, projectItems, userItems]) => {
        if (active) {
          setTask(taskData);
          setProjects(projectItems);
          setUsers(userItems);
        }
      })
      .catch((reason) => {
        if (active) setError(reason.message || "Couldn't load this task.");
      });
    return () => {
      active = false;
    };
  }, [taskId]);

  const isOwner = projects.some((project) => project.id === task?.project_id);
  const assignedUser = users.find((user) => user.id === task?.assigned_user_id);

  async function changeStatus(status) {
    setBusy(true);
    setError("");
    try {
      setTask(await api.updateTask(task.id, { status }));
    } catch (reason) {
      setError(reason.message || "Couldn't update task status.");
    } finally {
      setBusy(false);
    }
  }

  async function deleteTask() {
    setBusy(true);
    setError("");
    try {
      await api.removeTask(task.id);
      navigate("/tasks");
    } catch (reason) {
      setError(reason.message || "Couldn't delete the task.");
      setConfirmDelete(false);
    } finally {
      setBusy(false);
    }
  }

  if (error && !task) return <p className="error" role="alert">{error}</p>;
  if (!task) return <LoadingState label="Loading task…" />;

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <Link className="back-link" to="/tasks">← All tasks</Link>
          <div className="title-with-badge">
            <h2>{task.title}</h2>
            <StatusBadge value={task.status} />
          </div>
          <p>{task.description || "No description added."}</p>
        </div>
        {isOwner && (
          <div className="inline-actions">
            <Link to={`/tasks/${task.id}/edit`} className="button-secondary">Edit task</Link>
            <button type="button" className="button-danger" onClick={() => setConfirmDelete(true)}>
              Delete
            </button>
          </div>
        )}
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <section className="detail-meta panel">
        <div>
          <span>Project</span>
          {isOwner
            ? <Link to={`/projects/${task.project_id}`} className="detail-link">{task.project_name || "View project"}</Link>
            : <strong>{task.project_name || "Project"}</strong>}
        </div>
        <div><span>Priority</span><StatusBadge value={task.priority} /></div>
        <div><span>Assigned to</span><strong>{assignedUser ? `${assignedUser.first_name} ${assignedUser.last_name}` : "Unassigned"}</strong></div>
        <div><span>Due date</span><strong>{task.due_date || "Not set"}</strong></div>
      </section>
      <section className="panel status-update">
        <div>
          <h3>Update status</h3>
          <p>{isOwner ? "As the project owner, you can update task status here." : "Assignees can update task status only."}</p>
        </div>
        <select
          aria-label="Task status"
          value={task.status}
          disabled={busy}
          onChange={(event) => changeStatus(event.target.value)}
        >
          {STATUSES.map((status) => <option key={status}>{status}</option>)}
        </select>
      </section>
      {confirmDelete && (
        <ConfirmDialog
          title="Delete task?"
          message={`“${task.title}” will be permanently deleted.`}
          busy={busy}
          onCancel={() => setConfirmDelete(false)}
          onConfirm={deleteTask}
        />
      )}
    </div>
  );
}
