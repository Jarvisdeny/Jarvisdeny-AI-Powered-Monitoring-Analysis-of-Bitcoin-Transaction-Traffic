import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Bitcoin, Lock, Mail } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { extractErrorMessage } from "../services/api";
import { ErrorBanner } from "../components/UIStates";

export default function LoginPage() {
  const { login } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (!email.trim() || !password) {
      setError("Please enter both your email and password.");
      return;
    }
    setSubmitting(true);
    try {
      await login(email.trim(), password);
      addToast("Signed in to BitGuard AI.", "success");
      navigate("/dashboard");
    } catch (err) {
      setError(extractErrorMessage(err, "Sign-in failed. Please check your credentials."));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 22 }}>
          <div className="brand-icon">
            <Bitcoin size={22} />
          </div>
          <div>
            <h2 style={{ fontSize: "1.25rem", fontWeight: 700 }}>BitGuard AI</h2>
            <p style={{ fontSize: "0.8rem", color: "#94A3B8" }}>
              Bitcoin Transaction Traffic Monitoring
            </p>
          </div>
        </div>

        <h3 style={{ fontSize: "1.05rem", marginBottom: 6 }}>Analyst Sign In</h3>
        <p style={{ fontSize: "0.84rem", color: "#94A3B8", marginBottom: 20 }}>
          Enter your registered credentials to access the monitoring console.
        </p>

        {error && (
          <div style={{ marginBottom: 16 }}>
            <ErrorBanner message={error} />
          </div>
        )}

        <form onSubmit={handleSubmit} style={{ display: "flex", flexDirection: "column", gap: 15 }}>
          <div className="form-group">
            <label className="form-label" htmlFor="login-email">
              Email Address
            </label>
            <div style={{ position: "relative" }}>
              <Mail
                size={16}
                color="#64748B"
                style={{ position: "absolute", left: 12, top: 12 }}
              />
              <input
                id="login-email"
                type="email"
                className="input"
                style={{ paddingLeft: 38 }}
                placeholder="analyst@college.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="login-password">
              Password
            </label>
            <div style={{ position: "relative" }}>
              <Lock
                size={16}
                color="#64748B"
                style={{ position: "absolute", left: 12, top: 12 }}
              />
              <input
                id="login-password"
                type="password"
                className="input"
                style={{ paddingLeft: 38 }}
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>
          </div>

          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <p style={{ marginTop: 18, fontSize: "0.84rem", color: "#94A3B8", textAlign: "center" }}>
          New analyst account?{" "}
          <Link to="/register" style={{ color: "#3B82F6", fontWeight: 600 }}>
            Register here
          </Link>
        </p>
      </div>
    </div>
  );
}
