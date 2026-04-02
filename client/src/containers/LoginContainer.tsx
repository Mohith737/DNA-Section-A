import { Navigate, useNavigate } from "react-router-dom";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Typography from "@mui/material/Typography";
import CircularProgress from "@mui/material/CircularProgress";
import FormControlLabel from "@mui/material/FormControlLabel";
import Radio from "@mui/material/Radio";
import RadioGroup from "@mui/material/RadioGroup";
import { type FormEvent, useState } from "react";
import { useAuth, loginWithPassword } from "../lib/auth";
import { DnaCard, DnaTextField, DnaAlert } from "../design-system";
import { GoogleLoginButton } from "../components/login";

type LoginMode = "admin" | "user";

/**
 * LoginContainer – manages auth state and renders login UI.
 */
export function LoginContainer() {
  const { data: user, isLoading } = useAuth();
  const navigate = useNavigate();
  const [loginMode, setLoginMode] = useState<LoginMode>("user");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  if (!isLoading && user) {
    const redirect =
      user.role === "admin"
        ? "/admin"
        : user.role === "manager"
          ? "/manager"
          : user.role === "hr"
            ? "/hr/approvals"
            : "/";
    return <Navigate to={redirect} replace />;
  }

  return (
    <Box
      sx={{
        minHeight: "100vh",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        px: 3,
        py: 8,
      }}
    >
      <DnaCard sx={{ maxWidth: 480, width: "100%", p: 5 }}>
        <Box sx={{ mb: 4 }}>
          <Typography variant="subtitle2" color="text.secondary" gutterBottom>
            DNA
          </Typography>
          <Typography
            variant="h5"
            sx={{
              background: "linear-gradient(90deg, #2563eb, #6366f1, #10b981)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
            }}
          >
            Employee portal, starting with timesheets
          </Typography>
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1 }}>
            Sign in to manage your time entries. More modules are coming soon.
          </Typography>
        </Box>

        {isLoading ? (
          <Box sx={{ display: "flex", justifyContent: "center", py: 4 }}>
            <CircularProgress size={24} />
          </Box>
        ) : (
          <Box
            sx={{ display: "flex", flexDirection: "column", gap: 2 }}
            data-testid="login-panel"
          >
            <RadioGroup
              row
              value={loginMode}
              onChange={(event) => {
                setLoginMode(event.target.value as LoginMode);
                setError("");
              }}
            >
              <FormControlLabel
                value="user"
                control={<Radio />}
                label="User"
                data-testid="login-mode-user"
              />
              <FormControlLabel
                value="admin"
                control={<Radio />}
                label="Admin"
                data-testid="login-mode-admin"
              />
            </RadioGroup>

            {loginMode === "admin" ? (
              <Box
                component="form"
                onSubmit={async (event: FormEvent) => {
                  event.preventDefault();
                  setError("");
                  setIsSubmitting(true);
                  try {
                    const redirect = await loginWithPassword(email.trim(), password);
                    navigate(redirect);
                  } catch (err) {
                    setError(
                      err instanceof Error ? err.message : "Unable to sign in with password.",
                    );
                  } finally {
                    setIsSubmitting(false);
                  }
                }}
                sx={{ display: "flex", flexDirection: "column", gap: 2 }}
              >
                <Typography variant="subtitle2" color="text.secondary">
                  Admin sign in
                </Typography>
                <DnaTextField
                  label="Email"
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  inputProps={{ "data-testid": "admin-login-email" }}
                  required
                />
                <DnaTextField
                  label="Password"
                  type="password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  inputProps={{ "data-testid": "admin-login-password" }}
                  required
                />
                {error ? <DnaAlert severity="error">{error}</DnaAlert> : null}
                <Button
                  type="submit"
                  variant="contained"
                  color="secondary"
                  disabled={isSubmitting}
                  data-testid="admin-login-submit"
                >
                  {isSubmitting ? "Signing in…" : "Sign in"}
                </Button>
              </Box>
            ) : (
              <GoogleLoginButton />
            )}
          </Box>
        )}
      </DnaCard>
    </Box>
  );
}
