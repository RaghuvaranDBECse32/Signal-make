# Security and production readiness

## Implemented safeguards

- Environment-backed settings validated by `signal_core.config.Settings`.
- Provider access through fixed endpoints; user-supplied store URLs are parsed into store identifiers rather than fetched as arbitrary URLs.
- Pydantic schemas, CSV extension/content checks, bounded upload reads and a request-body limit.
- Per-process rate limiting, bounded retries/timeouts and per-provider error handling.
- CORS allowlist, security response headers, request IDs and logs that omit query strings.
- CSV formula neutralization on export.
- Optional LLM summaries use server-side secrets and untrusted-review prompt handling; outputs are advisory.
- Next.js CSP/security headers, escaping, accessible labels/focus states, and security CI tooling.

## Known risks that must be resolved before production

1. **No authentication / authorization.** Dataset IDs are high-entropy identifiers, not a substitute for access control. Anyone who knows one can access it. Use public/synthetic data only until account/tenant authorization is implemented.
2. **Ephemeral SQLite on Render Free.** The database is lost on free service spin-down, restarts and redeploys. Do not treat it as a durable database or store sensitive customer data there.
3. **In-memory limits/cache.** The rate limiter/cache are process-local and can reset; shared infrastructure is needed for multiple replicas.
4. **One-container resource contention.** Next.js, FastAPI, Streamlit and Nginx share one small free instance. Memory/runtime load must be measured on Render; the container may be restarted or OOM-killed under load.
5. **Provider reliability.** Google Play scraping is unofficial and Apple reviews are bounded; the system reports provider failure rather than fabricating data.
6. **Analysis limits.** VADER is English-centric and issue topics are keyword/rule-based; polarity strength is not calibrated confidence. Human review is required for decisions.
7. **LLM limits.** Prompt injection mitigations reduce but do not eliminate risk. Never send confidential reviews to a third-party LLM without consent and policy review.

Before production: implement auth, tenant isolation, durable persistence/backups, shared rate limiting, secret rotation, dependency pinning/audits, threat modelling, retention/deletion policy, access logging, observability, load tests, CSP nonce strategy and a security review.
