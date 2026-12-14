import { useState } from "react";
import { Eye, EyeOff, Lock, Mail, Utensils, User } from "lucide-react";
import { supabase } from "../lib/supabase";

export default function Auth() {
  const [isLogin, setIsLogin] = useState(true);
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState("error");
  const [canResendVerification, setCanResendVerification] = useState(false);
  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    confirmPassword: "",
  });

  function handleChange(event) {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setMessage("");

    if (!isLogin && form.password !== form.confirmPassword) {
      setMessageType("error");
      setMessage("Passwords do not match.");
      return;
    }

    if (form.password.length < 8) {
      setMessageType("error");
      setMessage("Password must contain at least 8 characters.");
      return;
    }

    setLoading(true);
    try {
      if (isLogin) {
        const { error } = await supabase.auth.signInWithPassword({
          email: form.email,
          password: form.password,
        });
        if (error) {
          if (error.message.toLowerCase().includes("email not confirmed")) {
            setCanResendVerification(true);
          }
          throw error;
        }
        window.location.replace("/");
        return;
      }

      const { data, error } = await supabase.auth.signUp({
        email: form.email,
        password: form.password,
        options: {
          data: { full_name: form.name },
          emailRedirectTo: window.location.origin,
        },
      });
      if (error) throw error;

      if (data.session) {
        window.location.replace("/");
        return;
      }

      setCanResendVerification(true);
      setMessageType("success");
      setMessage(
        "Check your inbox and spam folder, then verify your email before signing in."
      );
    } catch (requestError) {
      setMessageType("error");
      setMessage(
        requestError instanceof TypeError
          ? "Could not reach Supabase. Check your internet connection and try again."
          : requestError instanceof Error
            ? requestError.message
            : "Authentication failed. Please try again."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleResendVerification() {
    if (!form.email.trim()) {
      setMessageType("error");
      setMessage("Enter your email address first.");
      return;
    }

    setLoading(true);
    setMessage("");
    try {
      const { error } = await supabase.auth.resend({
        type: "signup",
        email: form.email,
        options: { emailRedirectTo: window.location.origin },
      });
      if (error) throw error;

      setMessageType("success");
      setMessage("If this address has a pending signup, a verification email has been sent. Check spam too.");
    } catch (requestError) {
      setMessageType("error");
      setMessage(
        requestError instanceof TypeError
          ? "Could not reach Supabase. Check your internet connection and try again."
          : requestError instanceof Error
            ? requestError.message
            : "Could not resend the verification email."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handlePasswordReset() {
    if (!form.email.trim()) {
      setMessageType("error");
      setMessage("Enter your email address first.");
      return;
    }

    setLoading(true);
    setMessage("");
    try {
      const { error } = await supabase.auth.resetPasswordForEmail(form.email, {
        redirectTo: window.location.origin,
      });
      if (error) throw error;

      setMessageType("success");
      setMessage("Password reset email sent. Check your inbox.");
    } catch (requestError) {
      setMessageType("error");
      setMessage(
        requestError instanceof Error
          ? requestError.message
          : "Could not send the password reset email."
      );
    } finally {
      setLoading(false);
    }
  }

  function toggleMode() {
    setIsLogin((current) => !current);
    setMessage("");
    setMessageType("error");
    setCanResendVerification(false);
    setShowPassword(false);
  }

  return (
    <main className="auth-page">
      <div className="auth-shell">
        <aside className="auth-showcase">
          <div className="auth-brand">
            <span className="auth-brand-icon"><Utensils size={22} /></span>
            <span>SmartBite <strong>AI</strong></span>
          </div>

          <div className="auth-showcase-copy">
            <span className="auth-kicker"><i /> SMARTER FOOD CHOICES</span>
            <h1>Good food.<br /><em>Better choices.</em></h1>
            <p>
              Discover restaurants, compare dishes, and find something delicious
              that fits your budget.
            </p>
          </div>

          <div className="auth-food-art" aria-hidden="true">
            <span className="auth-art-spark auth-art-spark-one">✦</span>
            <span className="auth-art-spark auth-art-spark-two">✧</span>
            <div className="auth-art-plate"><span>🥗</span></div>
            <div className="auth-art-note">
              <span className="auth-art-note-icon">✓</span>
              <span>
                <strong>Picked for you</strong>
                <small>Great taste, smart price</small>
              </span>
            </div>
          </div>

          <p className="auth-showcase-footer">
            A smarter way to choose your next meal.
          </p>
        </aside>

        <section className="auth-panel" aria-labelledby="auth-title">
          <div className="auth-mobile-brand">
            <span className="auth-brand-icon"><Utensils size={20} /></span>
            <span>SmartBite <strong>AI</strong></span>
          </div>

          <div className="auth-form-wrap">
            <span className="auth-form-kicker">
              {isLogin ? "WELCOME BACK" : "GET STARTED"}
            </span>
            <h2 id="auth-title">
              {isLogin ? "Welcome back!" : "Create your account"}
            </h2>
            <p className="auth-subtitle">
              {isLogin
                ? "Sign in to find your next favorite meal."
                : "Join us to discover food that fits your taste and budget."}
            </p>

            <form className="auth-form" onSubmit={handleSubmit}>
              {!isLogin && (
                <label className="auth-field">
                  <span>Full name</span>
                  <div className="auth-input-wrap">
                    <User size={18} aria-hidden="true" />
                    <input
                      type="text"
                      name="name"
                      placeholder="Your name"
                      value={form.name}
                      onChange={handleChange}
                      required
                      autoComplete="name"
                    />
                  </div>
                </label>
              )}

              <label className="auth-field">
                <span>Email address</span>
                <div className="auth-input-wrap">
                  <Mail size={18} aria-hidden="true" />
                  <input
                    type="email"
                    name="email"
                    placeholder="you@example.com"
                    value={form.email}
                    onChange={handleChange}
                    required
                    autoComplete="email"
                  />
                </div>
              </label>

              <label className="auth-field">
                <span>Password</span>
                <div className="auth-input-wrap">
                  <Lock size={18} aria-hidden="true" />
                  <input
                    type={showPassword ? "text" : "password"}
                    name="password"
                    placeholder="At least 8 characters"
                    value={form.password}
                    onChange={handleChange}
                    required
                    minLength={8}
                    autoComplete={isLogin ? "current-password" : "new-password"}
                  />
                  <button
                    type="button"
                    className="auth-password-toggle"
                    onClick={() => setShowPassword((visible) => !visible)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                  >
                    {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
                  </button>
                </div>
              </label>

              {!isLogin && (
                <label className="auth-field">
                  <span>Confirm password</span>
                  <div className="auth-input-wrap">
                    <Lock size={18} aria-hidden="true" />
                    <input
                      type="password"
                      name="confirmPassword"
                      placeholder="Re-enter your password"
                      value={form.confirmPassword}
                      onChange={handleChange}
                      required
                      minLength={8}
                      autoComplete="new-password"
                    />
                  </div>
                </label>
              )}

              {isLogin && (
                <div className="auth-form-options">
                  <span>Secure sign in</span>
                  <button
                    type="button"
                    onClick={handlePasswordReset}
                    disabled={loading}
                  >
                    Forgot password?
                  </button>
                </div>
              )}

              {message && (
                <div className={`auth-message-wrap ${messageType}`}>
                  <p
                    className={`auth-message ${messageType}`}
                    role={messageType === "error" ? "alert" : "status"}
                  >
                    {message}
                  </p>
                  {canResendVerification && (
                    <button
                      className="auth-resend"
                      type="button"
                      onClick={handleResendVerification}
                      disabled={loading}
                    >
                      Resend verification email
                    </button>
                  )}
                </div>
              )}

              <button className="auth-submit" type="submit" disabled={loading}>
                {loading
                  ? "Please wait..."
                  : isLogin
                    ? "Sign in"
                    : "Create account"}
                {!loading && <span aria-hidden="true">→</span>}
              </button>
            </form>

            <p className="auth-switch">
              {isLogin ? "New to SmartBite?" : "Already have an account?"}
              <button type="button" onClick={toggleMode}>
                {isLogin ? "Create an account" : "Sign in"}
              </button>
            </p>
            <p className="auth-footnote">
              Your account is managed securely by Supabase.
            </p>
          </div>
        </section>
      </div>
    </main>
  );
}
