# Security and privacy

- The repository and its `data` branch are public. They contain only public job and source data and measured metrics.
- The candidate profile (`config/profile.yaml`) is gitignored and supplied to CI via the `ATLAS_PROFILE_YAML` secret.
  Resumes, immigration details and the application tracker are never committed.
- The application tracker lives in the browser's localStorage until a private backend is authorized.
- Fetched job text is untrusted. The web app renders it as text only (no `dangerouslySetInnerHTML`). No LLM consumes it.
- Discovery only follows URLs whose host maps to a known ATS; arbitrary URLs from job text are never fetched.
- No credentials for job sites are requested or stored. No CAPTCHA solving, proxies or identity rotation.
