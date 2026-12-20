import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router";
import { useAuth } from "./AuthContext";
import { Button } from "@/components/Button";
import { FormField, TextInput } from "@/components/FormField";
import { ApiError } from "@/api/client";

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not log in.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center cover-bg relative overflow-hidden">
      {[
  ["circle", "--color-blue", "left:8%;top:12%;width:120px;height:120px"],
  ["ring", "--color-purple", "right:10%;top:8%;width:110px;height:110px"],
  ["tri", "--color-red", "right:14%;bottom:12%;width:100px;height:100px"],
  ["sq", "--color-yellow", "left:12%;bottom:14%;width:70px;height:70px"],
  ["dia", "--color-green", "left:46%;top:6%;width:36px;height:36px"],
].map(([type, color, pos]) => (
  <span
    key={type}
    aria-hidden="true"
    className={`sh ${type}`}
    style={{
      ...Object.fromEntries(pos.split(";").map((p) => p.split(":"))),
      "--c": `var(${color})`,
    } as React.CSSProperties}
  />
))}
      <form onSubmit={onSubmit} className="bg-surface border border-border rounded-md p-6 w-80">
        <h1 className="text-lg font-semibold mb-4">Tech Recruit</h1>
        <FormField label="Email">
          <TextInput
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </FormField>
        <FormField label="Password" error={error ?? undefined}>
          <TextInput
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </FormField>
        <Button type="submit" variant="primary" className="w-full" disabled={submitting}>
          {submitting ? "Logging in..." : "Log in"}
        </Button>
      </form>
    </div>
  );
}
