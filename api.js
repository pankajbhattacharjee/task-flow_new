async function request(path, options = {}) {
  const res = await fetch(`/api${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(`Request failed (${res.status})`);
  return res.status === 204 ? null : res.json();
}

export const api = {
  list: () => request("/tasks"),
  create: (task) => request("/tasks", { method: "POST", body: JSON.stringify(task) }),
  update: (id, changes) => request(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(changes) }),
  remove: (id) => request(`/tasks/${id}`, { method: "DELETE" }),
};
