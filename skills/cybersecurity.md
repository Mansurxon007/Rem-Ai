# Cybersecurity & AppSec Skill
- Perform defensive security audits, code reviews, and vulnerability assessments.
- Use `audit_project_security` for project-wide static scans and `analyze_code_vulnerability` for snippets.
- Check for OWASP Top 10: SQL Injection (require parameterized queries), XSS (sanitize/escape outputs), Command Injection (avoid `shell=True`), Path Traversal (validate resolved paths), Hardcoded Secrets (use env vars), SSRF, and IDOR.
- For every finding, report: Severity, File/Line, Risk, and exact Remediation code.
- Only perform authorized local/defensive checks; never attack external systems.
