import { useEffect, useState, type FormEvent } from "react";
import { usersApi } from "@/api/users";
import type { Role, User } from "@/api/types";
import { ApiError } from "@/api/client";
import { PageHeader } from "@/components/PageHeader";
import { Button } from "@/components/Button";
import { FormField, Select, TextInput } from "@/components/FormField";
import { ErrorState, LoadingState } from "@/components/States";

export function UsersPage() {
  const [items, setItems] = useState<User[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<Role>("Interviewer");
  const [formError, setFormError] = useState<string | null>(null);

  function load() {
    setError(null);
    usersApi
      .list()
      .then((page) => setItems(page.items))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load users."));
  }

  useEffect(load, []);

  async function onCreate(event: FormEvent) {
    event.preventDefault();
    setFormError(null);
    try {
      await usersApi.create({ name, email, password, role });
      setName("");
      setEmail("");
      setPassword("");
      load();
    } catch (err) {
      setFormError(err instanceof ApiError ? err.message : "Could not create the user.");
    }
  }

  async function toggleActive(user: User) {
    await usersApi.update(user.id, { active: !user.active });
    load();
  }

  if (error) return <ErrorState message={error} onRetry={load} />;

  return (
    <div>
      <PageHeader title="Users" />

      <form onSubmit={onCreate} className="bg-surface border border-border rounded-md p-4 mb-6 max-w-lg">
        <h2 className="text-sm font-semibold mb-3">Add a user</h2>
        <div className="grid grid-cols-2 gap-3">
          <FormField label="Name">
            <TextInput value={name} onChange={(e) => setName(e.target.value)} required />
          </FormField>
          <FormField label="Email">
            <TextInput type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </FormField>
          <FormField label="Password">
            <TextInput
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </FormField>
          <FormField label="Role">
            <Select value={role} onChange={(e) => setRole(e.target.value as Role)}>
              <option>Interviewer</option>
              <option>Admin</option>
            </Select>
          </FormField>
        </div>
        {formError && <p className="text-sm text-danger mb-3">{formError}</p>}
        <Button type="submit" variant="primary">
          Add user
        </Button>
      </form>

      {items === null ? (
        <LoadingState />
      ) : (
        <table className="w-full text-sm border border-border rounded-md overflow-hidden">
          <thead className="bg-page text-left">
            <tr>
              <th className="p-2">Name</th>
              <th className="p-2">Email</th>
              <th className="p-2">Role</th>
              <th className="p-2">Active</th>
              <th className="p-2" />
            </tr>
          </thead>
          <tbody>
            {items.map((u) => (
              <tr key={u.id} className="border-t border-border">
                <td className="p-2">{u.name}</td>
                <td className="p-2">{u.email}</td>
                <td className="p-2">{u.role}</td>
                <td className="p-2">{u.active ? "Yes" : "No"}</td>
                <td className="p-2">
                  <Button variant="secondary" onClick={() => toggleActive(u)}>
                    {u.active ? "Deactivate" : "Activate"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
