
import { useState } from "react";
import {
  Headset,
  Mail,
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import "../Login.css";

function Login() {
  const [showPassword, setShowPassword] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);

  const handleLogin = (e) => {
    e.preventDefault();
    alert("Login API will be connected in Phase 2.");
  };

  return (
    <div className="login-page">
      <div className="login-left">
        <div className="login-brand">
          <div className="login-brand-icon">
            <Headset size={25} />
          </div>
          <span>HelpDesk<span className="brand-highlight">AI</span></span>
        </div>

        <div className="login-content">
          <div className="login-tag">
            <Sparkles size={15} />
            Smart Support. Simplified.
          </div>

          <h1>Welcome back to smarter support.</h1>
          <p>
            Manage tickets, support customers, and resolve issues
            faster with your AI-powered helpdesk platform.
          </p>

          <div className="login-feature">
            <ShieldCheck size={20} />
            <div>
              <strong>Secure workspace</strong>
              <span>Your support data stays protected.</span>
            </div>
          </div>
        </div>

        <div className="login-footer">
          © 2026 HelpDeskAI. All rights reserved.
        </div>
      </div>

      <div className="login-right">
        <div className="login-form-wrapper">
          <div className="mobile-login-brand">
            <Headset size={23} /> HelpDeskAI
          </div>

          <div className="login-heading">
            <h2>Sign in to your account</h2>
            <p>Enter your details to access your workspace.</p>
          </div>

          <form onSubmit={handleLogin}>
            <label htmlFor="email">Email address</label>
            <div className="login-input-box">
              <Mail size={19} />
              <input
                id="email"
                type="email"
                placeholder="you@company.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div className="password-label">
              <label htmlFor="password">Password</label>
              <a href="#forgot-password">Forgot password?</a>
            </div>

            <div className="login-input-box">
              <Lock size={19} />
              <input
                id="password"
                type={showPassword ? "text" : "password"}
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <button
                type="button"
                className="password-toggle"
                onClick={() => setShowPassword(!showPassword)}
                aria-label="Toggle password visibility"
              >
                {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
              </button>
            </div>

            <label className="remember-label">
              <input
                type="checkbox"
                checked={remember}
                onChange={(e) => setRemember(e.target.checked)}
              />
              Remember me
            </label>

            <button type="submit" className="login-submit">
              Sign in <ArrowRight size={19} />
            </button>
          </form>

          <div className="login-divider">
            <span>OR</span>
          </div>

          <button
            type="button"
            className="google-login"
            onClick={() => alert("Google login will be connected in Phase 2.")}
          >
            <span className="google-g">G</span>
            Continue with Google
          </button>

          <p className="signup-text">
            Don't have an account? <a href="#signup">Create account</a>
          </p>
        </div>
      </div>
    </div>
  );
}

export default Login;
