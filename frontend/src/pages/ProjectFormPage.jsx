import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import LoadingState from "../components/LoadingState.jsx";
import { api } from "../services/api.js";

const EMPTY_FORM = {
  name: "",
  description: "",
  start_date: "",
  end_date: "",
  status: "Planned",
};
const STATUSES = ["Planned", "Active", "Completed", "On Hold"];

export default function ProjectFormPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY_FORM);
  const [loading, setLoading] = useState(Boolean(projectId));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!projectId) return undefined;
    let active = true;
    api.getProject(projectId)
      .then((project) => {
        if (active) {
          setForm({
            name: project.name,
            description: project.description,
            start_date: project.start_date || "",
            end_date: project.end_date || "",
            status: project.status,
          });
        }
      })
      .catch((reason) => {
        if (active) setError(reason.message || "Couldn't load the project.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    const values = {
      ...form,
      start_date: form.start_date || null,
      end_date: form.end_date || null,
    };
    try {
      const project = projectId
        ? await api.updateProject(projectId, values)
        : await api.createProject(values);
      navigate(`/projects/${project.id}`);
    } catch (reason) {
      setError(reason.message || "Couldn't save the project.");
    } finally {
      setBusy(false);
    }
  }

  if (loading) return <LoadingState label="Loading project…" />;

  return (
    <div className="form-page">
      <div className="page-heading">
        <div>
          <p className="eyebrow">PROJECT DETAILS</p>
          <h2>{projectId ? "Edit project" : "Create a project"}</h2>
          <p>Give your work a name and a timeline.</p>
        </div>
        <Link to="/projects" className="button-secondary">Cancel</Link>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <form className="panel form-panel" onSubmit={submit}>
        <label>
          Project name
          <input
            required
            minLength={1}
            maxLength={160}
            value={form.name}
            onChange={(event) => setForm({ ...form, name: event.target.value })}
          />
        </label>
        <label>
          Description
          <textarea
            rows={4}
            maxLength={5000}
            value={form.description}
            onChange={(event) => setForm({ ...form, description: event.target.value })}
          />
        </label>
        <div className="form-grid">
          <label>
            Start date
            <input
              type="date"
              value={form.start_date}
              onChange={(event) => setForm({ ...form, start_date: event.target.value })}
            />
          </label>
          <label>
            End date
            <input
              type="date"
              value={form.end_date}
              min={form.start_date || undefined}
              onChange={(event) => setForm({ ...form, end_date: event.target.value })}
            />
          </label>
        </div>
        <label>
          Status
          <select
            value={form.status}
            onChange={(event) => setForm({ ...form, status: event.target.value })}
          >
            {STATUSES.map((status) => <option key={status}>{status}</option>)}
          </select>
        </label>
        <div className="form-actions">
          <Link to="/projects" className="button-secondary">Cancel</Link>
          <button className="button-primary" type="submit" disabled={busy}>
            {busy ? "Saving…" : projectId ? "Save changes" : "Create project"}
          </button>
        </div>
      </form>
    </div>
  );
}
