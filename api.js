export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request(path, options = {}) {
  const res = await fetch(`/api${path}`, {
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    if (res.headers.get("content-type")?.includes("application/json")) {
      const body = await res.json();
      if (typeof body.detail === "string") message = body.detail;
    }
    throw new ApiError(res.status, message);
  }
  return res.status === 204 ? null : res.json();
}

export const api = {
  me: () => request("/auth/me"),
  register: (credentials) => request("/auth/register", {
    method: "POST",
    body: JSON.stringify(credentials),
  }),
  login: (credentials) => request("/auth/login", {
    method: "POST",
    body: JSON.stringify(credentials),
  }),
  logout: () => request("/auth/logout", { method: "POST" }),
  list: () => request("/tasks"),
  create: (task) => request("/tasks", { method: "POST", body: JSON.stringify(task) }),
  update: (id, changes) => request(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(changes) }),
  remove: (id) => request(`/tasks/${id}`, { method: "DELETE" }),
};
