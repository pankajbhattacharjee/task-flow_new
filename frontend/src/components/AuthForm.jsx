import { useState } from "react";
import { Link } from "react-router-dom";
import { ApiError } from "../services/api.js";
import { useAuth } from "../context/AuthContext.jsx";

export default function AuthForm({ mode }) {
  const registering = mode === "register";
  const { authenticate, authError, clearAuthError } = useAuth();
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [formError, setFormError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setFormError("");
    try {
      const credentials = registering
        ? { first_name: firstName, last_name: lastName, username, email, password }
        : { username: email, password };
      await authenticate(mode, credentials);
      setPassword("");
    } catch (reason) {
      setFormError(reason instanceof ApiError ? reason.message : "Couldn't complete sign in. Try again.");
    } finally {
      setBusy(false);
    }
  }

  const switchPath = registering ? "/login" : "/register";
  const switchLabel = registering ? "Sign in" : "Create an account";

  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="auth-title">
        <div className="auth-mark" aria-hidden="true">TF</div>
        <p className="auth-eyebrow">Your personal workspace</p>
        <h1 id="auth-title">{registering ? "Create your account" : "Welcome back"}</h1>
        <p className="auth-description">
          {registering
            ? "Sign up to keep your tasks private and in sync."
            : "Sign in to pick up where you left off."}
        </p>
        <form className="auth-form" onSubmit={submit}>
          {registering && (
            <>
              <label>
                First name
                <input
                  type="text"
                  name="first_name"
                  autoComplete="given-name"
                  required
                  maxLength={80}
                  value={firstName}
                  onChange={(event) => setFirstName(event.target.value)}
                />
              </label>
              <label>
                Last name
                <input
                  type="text"
                  name="last_name"
                  autoComplete="family-name"
                  required
                  maxLength={80}
                  value={lastName}
                  onChange={(event) => setLastName(event.target.value)}
                />
              </label>
              <label>
                Username
                <input
                  type="text"
                  name="username"
                  autoComplete="username"
                  required
                  minLength={3}
                  maxLength={32}
                  value={username}
                  onChange={(event) => setUsername(event.target.value)}
                />
              </label>
            </>
          )}
          <label>
            {registering ? "Email" : "Username or email"}
            <input
              type={registering ? "email" : "text"}
              name={registering ? "email" : "username"}
              autoComplete={registering ? "email" : "username"}
              required
              maxLength={254}
              value={email}
              onChange={(event) => setEmail(event.target.value)}
            />
          </label>
          <label>
            Password
            <input
              type="password"
              name="password"
              autoComplete={registering ? "new-password" : "current-password"}
              required
              minLength={8}
              maxLength={128}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
            {registering && <span className="field-hint">Use at least 8 characters.</span>}
          </label>
          {(formError || authError) && (
            <p className="error" role="alert">{formError || authError}</p>
          )}
          <button className="auth-submit" type="submit" disabled={busy}>
            {busy ? "Please wait…" : registering ? "Create account" : "Sign in"}
          </button>
        </form>
        <p className="auth-switch">
          {registering ? "Already have an account?" : "New to TaskFlow?"}
          <Link to={switchPath} onClick={clearAuthError}>{switchLabel}</Link>
        </p>
      </section>
    </main>
  );
}
