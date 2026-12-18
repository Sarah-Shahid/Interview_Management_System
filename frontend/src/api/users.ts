import { api } from "./client";
import type { Page, Role, User } from "./types";

export interface CreateUserInput {
  name: string;
  email: string;
  password: string;
  role: Role;
}

export interface UpdateUserInput {
  name?: string;
  email?: string;
  password?: string;
  role?: Role;
  active?: boolean;
}

export const usersApi = {
  list: (page = 1, pageSize = 20) =>
    api.get<Page<User>>(`/users?page=${page}&page_size=${pageSize}`),
  create: (data: CreateUserInput) => api.post<User>("/users", data),
  update: (id: number, data: UpdateUserInput) => api.patch<User>(`/users/${id}`, data),
};
