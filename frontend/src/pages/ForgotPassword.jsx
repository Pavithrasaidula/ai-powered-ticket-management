
import { useState } from "react";
import {
  Headset,
  Mail,
  ArrowLeft,
  ArrowRight,
  ShieldCheck,
  CheckCircle,
} from "lucide-react";
import "../ForgotPassword.css";

function ForgotPassword() {
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);

  const handleSubmit = (e) => {
    e.preventDefault();
    setSubmitted(true);
  };

  return (
    <div className="forgot-page">
      <div className="forgot-left">
        <div className="forgot-brand">
          <div className="forgot-brand-icon">
            <Headset size={25} />
          </div>
          <span>HelpDesk<span>AI</span></span>
        </div>

        <div className="forgot-content">
          <div className="forgot-tag">
            <ShieldCheck size={16} />
            Account security
          </div>

          <h1>Your account, protected and secure.</h1>
          <p>
            We help you keep your workspace safe.
            Reset your password and get back to
            managing customer support.
          </p>
        </div>

        <div className="forgot-footer">
          © 2026 HelpDeskAI. All rights reserved.
        </div>
      </div>

      <div className="forgot-right">
        <div className="forgot-form-wrapper">
          <div className="forgot-mobile-brand">
            <Headset size={23} /> HelpDeskAI
          </div>

          {!submitted ? (
            <>
              <div className="forgot-icon">
                <Mail size={27} />
              </div>

              <div className="forgot-heading">
                <h2>Forgot your password?</h2>
                <p>
                  No worries! Enter your registered email
                  address and we'll help you reset it.
                </p>
              </div>

              <form onSubmit={handleSubmit}>
                <label htmlFor="forgotEmail">Email address</label>

                <div className="forgot-input-box">
                  <Mail size={19} />
                  <input
                    id="forgotEmail"
                    type="email"
                    placeholder="you@company.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                </div>

                <button type="submit" className="forgot-submit">
                  Send reset link <ArrowRight size={19} />
                </button>
              </form>

              <a href="/" className="forgot-back">
                <ArrowLeft size={17} /> Back to sign in
              </a>
            </>
          ) : (
            <div className="forgot-success">
              <CheckCircle size={52} />
              <h2>Request submitted!</h2>
              <p>
                Password reset flow will be connected
                to the backend in Phase 2.
              </p>
              <a href="/" className="forgot-submit">
                Back to sign in
              </a>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default ForgotPassword;
