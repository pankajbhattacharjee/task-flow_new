import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
import LoadingState from "../components/LoadingState.jsx";
import StatusBadge from "../components/StatusBadge.jsx";
import { api } from "../services/api.js";

export default function ProjectsPage() {
  const [projects, setProjects] = useState(null);
  const [error, setError] = useState("");
  const [deleting, setDeleting] = useState(null);
  const [busy, setBusy] = useState(false);

  async function loadProjects() {
    setError("");
    try {
      setProjects(await api.listProjects());
    } catch (reason) {
      setError(reason.message || "Couldn't load projects.");
    }
  }

  useEffect(() => {
    loadProjects();
  }, []);

  async function deleteProject() {
    if (!deleting) return;
    setBusy(true);
    setError("");
    try {
      await api.removeProject(deleting.id);
      setDeleting(null);
      await loadProjects();
    } catch (reason) {
      setError(reason.message || "Couldn't delete the project.");
    } finally {
      setBusy(false);
    }
  }

  if (!projects) return error ? <p className="error" role="alert">{error}</p> : <LoadingState />;

  return (
    <div className="page-stack">
      <div className="page-heading">
        <div>
          <p className="eyebrow">ORGANIZE YOUR WORK</p>
          <h2>Your projects</h2>
          <p>Plan milestones, manage project status, and keep related tasks together.</p>
        </div>
        <Link to="/projects/new" className="button-primary">+ New project</Link>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {projects.length === 0 ? (
        <div className="panel empty-state">
          <h3>Start with a project</h3>
          <p>Projects give your coursework and team assignments a clear home.</p>
          <Link to="/projects/new" className="button-primary">Create your first project</Link>
        </div>
      ) : (
        <div className="project-grid">
          {projects.map((project) => (
            <article className="project-card" key={project.id}>
              <div className="project-card-top">
                <StatusBadge value={project.status} />
                <div className="inline-actions">
                  <Link className="icon-link" to={`/projects/${project.id}/edit`} aria-label={`Edit ${project.name}`}>Edit</Link>
                  <button
                    type="button"
                    className="icon-button danger-text"
                    onClick={() => setDeleting(project)}
                    aria-label={`Delete ${project.name}`}
                  >
                    Delete
                  </button>
                </div>
              </div>
              <h3><Link to={`/projects/${project.id}`}>{project.name}</Link></h3>
              <p className="project-description">{project.description || "No description added."}</p>
              <div className="project-dates">
                <span>Start <strong>{project.start_date || "Not set"}</strong></span>
                <span>End <strong>{project.end_date || "Not set"}</strong></span>
              </div>
            </article>
          ))}
        </div>
      )}
      {deleting && (
        <ConfirmDialog
          title="Delete project?"
          message={`“${deleting.name}” and its tasks will be permanently deleted.`}
          busy={busy}
          onCancel={() => setDeleting(null)}
          onConfirm={deleteProject}
        />
      )}
    </div>
  );
}
