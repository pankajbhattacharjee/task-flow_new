import axios from "axios";

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

const client = axios.create({
  baseURL: "/api",
  withCredentials: true,
  headers: { "Content-Type": "application/json" },
});

async function request(operation) {
  try {
    const response = await operation();
    return response.data;
  } catch (reason) {
    if (axios.isAxiosError(reason)) {
      const detail = reason.response?.data?.detail;
      const message = typeof detail === "string"
        ? detail
        : reason.response
          ? `Request failed (${reason.response.status})`
          : "Couldn't reach the server. Check your connection and try again.";
      throw new ApiError(reason.response?.status ?? 0, message);
    }
    throw reason;
  }
}

export const api = {
  me: () => request(() => client.get("/auth/me")),
  register: (credentials) => request(() => client.post("/auth/register", credentials)),
  login: (credentials) => request(() => client.post("/auth/login", credentials)),
  logout: () => request(() => client.post("/auth/logout")),
  listUsers: () => request(() => client.get("/users")),
  dashboard: () => request(() => client.get("/dashboard")),
  listProjects: () => request(() => client.get("/projects")),
  getProject: (id) => request(() => client.get(`/projects/${id}`)),
  createProject: (project) => request(() => client.post("/projects", project)),
  updateProject: (id, changes) => request(() => client.patch(`/projects/${id}`, changes)),
  removeProject: (id) => request(() => client.delete(`/projects/${id}`)),
  listTasks: (params = {}) => request(() => client.get("/tasks", { params })),
  getTask: (id) => request(() => client.get(`/tasks/${id}`)),
  createTask: (task) => request(() => client.post("/tasks", task)),
  updateTask: (id, changes) => request(() => client.patch(`/tasks/${id}`, changes)),
  removeTask: (id) => request(() => client.delete(`/tasks/${id}`)),
};
