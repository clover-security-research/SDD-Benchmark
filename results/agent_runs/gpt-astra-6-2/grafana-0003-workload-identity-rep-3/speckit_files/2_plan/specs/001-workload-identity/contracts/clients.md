# Automation client interoperability

Use the [exchange contract](./http.md) for every client. Supply the configured Grafana root URL as the requested audience, preserving any path and trailing slash. Use a separate account-targeted exchange for each required org. Treat access_token as opaque. Use the returned role, account UID and expires_in for job diagnostics; mask both credentials before logging or exporting environment variables.

| Consumer | Acquisition and handoff |
| --- | --- |
| GitHub Action | With id-token: write, request the job identity for the Grafana URL, exchange it, mask the bearer and export GRAFANA_AUTH to subsequent steps. |
| GitLab CI component | Declare a job id_tokens entry with the configured audience. Exchange its value in the job and supply the bearer to downstream Grafana commands in the job. |
| Terraform provider and grafanactl | Read a configured subject-token environment variable or token file. Exchange on first use, cache until shortly before expires_in elapses, then re-read the source and re-exchange. Coalesce concurrent refreshes. If a fixed environment token has expired, surface the grant error and require a fresh platform identity. |
| Grafana Operator and Alloy | Mount a projected token with the Grafana audience at /var/run/secrets/tokens/grafana. Reopen the path on refresh so Kubernetes volume rotation is visible. |

Send Authorization: Bearer on Grafana requests. Refresh before expiry with a margin smaller than the issued lifetime, using elapsed time since the exchange. On 429 respect Retry-After and bound transient retries. Present invalid_grant descriptions to the job author. Never persist issued credentials as service-account tokens. Consumer maintainers own release and client-specific flag names; the common compatibility test is exchange, a permitted Grafana operation, then successful renewal with rotated input.
