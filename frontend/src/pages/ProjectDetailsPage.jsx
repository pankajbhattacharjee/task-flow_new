import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
import LoadingState from "../components/LoadingState.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { api } from "../services/api.js";

export default function ProjectDetailsPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const [project, setProject] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      api.getProject(projectId),
      api.listTasks({ project_id: projectId }),
    ])
      .then(([projectData, taskItems]) => {
        if (active) {
          setProject(projectData);
          setTasks(taskItems);
        }
      })
      .catch((reason) => {
        if (active) setError(reason.message || "Couldn't load this project.");
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  async function deleteProject() {
    setBusy(true);
    setError("");
    try {
      await api.removeProject(projectId);
      navigate("/projects");
    } catch (reason) {
      setError(reason.message || "Couldn't delete the project.");
      setConfirmDelete(false);
    } finally {
      setBusy(false);
    }
  }

  if (error && !project) return <p className="error" role="alert">{error}</p>;
  if (!project) return <LoadingState label="Loading project…" />;

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <Link className="back-link" to="/projects">← All projects</Link>
          <div className="title-with-badge">
            <h2>{project.name}</h2>
            <StatusBadge value={project.status} />
          </div>
          <p>{project.description || "No description added."}</p>
        </div>
        <div className="inline-actions">
          <Link to={`/projects/${projectId}/edit`} className="button-secondary">Edit project</Link>
          <button type="button" className="button-danger" onClick={() => setConfirmDelete(true)}>
            Delete
          </button>
        </div>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <section className="detail-meta panel">
        <div><span>Start date</span><strong>{project.start_date || "Not set"}</strong></div>
        <div><span>End date</span><strong>{project.end_date || "Not set"}</strong></div>
        <div><span>Tasks</span><strong>{tasks.length}</strong></div>
      </section>
      <section className="panel">
        <div className="section-heading">
          <div>
            <h2>Project tasks</h2>
            <p>Tasks associated with this project.</p>
          </div>
          <Link className="button-primary" to={`/tasks/new?project_id=${projectId}`}>+ Add task</Link>
        </div>
        {tasks.length === 0 ? (
          <div className="empty-state">
            <h3>No tasks in this project</h3>
            <p>Add the first task to start tracking project work.</p>
          </div>
        ) : (
          <div className="task-list">
            {tasks.map((task) => (
              <Link className="task-row" key={task.id} to={`/tasks/${task.id}`}>
                <span className="task-row-title">{task.title}<small>{task.description || "No description"}</small></span>
                <StatusBadge value={task.priority} />
                <StatusBadge value={task.status} />
                <span className="task-due">{task.due_date || "No due date"}</span>
              </Link>
            ))}
          </div>
        )}
      </section>
      {confirmDelete && (
        <ConfirmDialog
          title="Delete project?"
          message={`“${project.name}” and its tasks will be permanently deleted.`}
          busy={busy}
          onCancel={() => setConfirmDelete(false)}
          onConfirm={deleteProject}
        />
      )}
    </div>
  );
}
