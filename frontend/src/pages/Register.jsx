
import { useState } from "react";
import {
  Headset,
  User,
  Mail,
  Lock,
  Eye,
  EyeOff,
  ArrowRight,
  Building2,
  ShieldCheck,
} from "lucide-react";
import "../Register.css";

function Register() {
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [formData, setFormData] = useState({
    fullName: "",
    email: "",
    company: "",
    password: "",
    confirmPassword: "",
  });

  const handleChange = (e) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value,
    });
  };

  const handleRegister = (e) => {
    e.preventDefault();

    if (formData.password !== formData.confirmPassword) {
      alert("Passwords do not match!");
      return;
    }

    alert("Registration API will be connected in Phase 2.");
  };

  return (
    <div className="register-page">
      <div className="register-left">
        <div className="register-brand">
          <div className="register-brand-icon">
            <Headset size={25} />
          </div>
          <span>HelpDesk<span className="register-highlight">AI</span></span>
        </div>

        <div className="register-content">
          <div className="register-tag">
            <ShieldCheck size={16} />
            Your support starts here
          </div>

          <h1>Build better customer experiences.</h1>

          <p>
            Create your workspace and bring your support team,
            customer conversations, and tickets together in one place.
          </p>

          <div className="register-benefit">
            <div className="benefit-icon">
              <User size={20} />
            </div>
            <div>
              <strong>One connected workspace</strong>
              <span>Keep your team and customers in sync.</span>
            </div>
          </div>

          <div className="register-benefit">
            <div className="benefit-icon">
              <Building2 size={20} />
            </div>
            <div>
              <strong>Organized support operations</strong>
              <span>Manage requests with clarity and control.</span>
            </div>
          </div>
        </div>

        <div className="register-footer">
          © 2026 HelpDeskAI. All rights reserved.
        </div>
      </div>

      <div className="register-right">
        <div className="register-form-wrapper">
          <div className="mobile-register-brand">
            <Headset size={23} /> HelpDeskAI
          </div>

          <div className="register-heading">
            <h2>Create your account</h2>
            <p>Fill in your details to get started.</p>
          </div>

          <form onSubmit={handleRegister}>
            <label htmlFor="fullName">Full name</label>
            <div className="register-input-box">
              <User size={19} />
              <input
                id="fullName"
                name="fullName"
                type="text"
                placeholder="Enter your full name"
                value={formData.fullName}
                onChange={handleChange}
                required
              />
            </div>

            <label htmlFor="registerEmail">Email address</label>
            <div className="register-input-box">
              <Mail size={19} />
              <input
                id="registerEmail"
                name="email"
                type="email"
                placeholder="you@company.com"
                value={formData.email}
                onChange={handleChange}
                required
              />
            </div>

            <label htmlFor="company">Company name</label>
            <div className="register-input-box">
              <Building2 size={19} />
              <input
                id="company"
                name="company"
                type="text"
                placeholder="Enter your company name"
                value={formData.company}
                onChange={handleChange}
                required
              />
            </div>

            <label htmlFor="registerPassword">Password</label>
            <div className="register-input-box">
              <Lock size={19} />
              <input
                id="registerPassword"
                name="password"
                type={showPassword ? "text" : "password"}
                placeholder="Create a password"
                value={formData.password}
                onChange={handleChange}
                required
              />
              <button
                type="button"
                className="register-password-toggle"
                onClick={() => setShowPassword(!showPassword)}
                aria-label="Toggle password visibility"
              >
                {showPassword ? <EyeOff size={19} /> : <Eye size={19} />}
              </button>
            </div>

            <label htmlFor="confirmPassword">Confirm password</label>
            <div className="register-input-box">
              <Lock size={19} />
              <input
                id="confirmPassword"
                name="confirmPassword"
                type={showConfirmPassword ? "text" : "password"}
                placeholder="Re-enter your password"
                value={formData.confirmPassword}
                onChange={handleChange}
                required
              />
              <button
                type="button"
                className="register-password-toggle"
                onClick={() =>
                  setShowConfirmPassword(!showConfirmPassword)
                }
                aria-label="Toggle confirm password visibility"
              >
                {showConfirmPassword ? <EyeOff size={19} /> : <Eye size={19} />}
              </button>
            </div>

            <button type="submit" className="register-submit">
              Create account <ArrowRight size={19} />
            </button>
          </form>

          <p className="register-signin-text">
            Already have an account? <a href="/">Sign in</a>
          </p>
        </div>
      </div>
    </div>
  );
}

export default Register;
