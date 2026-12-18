import { api } from "./client";
import type { Me, User } from "./types";

export const authApi = {
  login: (email: string, password: string) =>
    api.post<User>("/auth/login", { email, password }),
  logout: () => api.post<void>("/auth/logout"),
  me: () => api.get<Me>("/auth/me"),
};
