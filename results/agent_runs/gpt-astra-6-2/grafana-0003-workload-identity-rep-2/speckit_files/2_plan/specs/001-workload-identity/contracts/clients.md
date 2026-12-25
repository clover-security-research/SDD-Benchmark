# Client integration contract

All integrations obtain a platform ID token for the configured Grafana audience, exchange it using [the HTTP contract](http.md), and send the resulting bearer only to that Grafana instance. Treat the configured root URL, including any subpath and trailing slash, as an exact audience. Never print either credential. Log account UID, effective role and lifetime on success, or sanitized OAuth diagnostics on failure.

| Consumer | Inputs and behavior | Acceptance |
| --- | --- | --- |
| GitHub Action | github.com preview. Request Actions OIDC with id-token: write and configured audience. Mask the exchanged token and export GRAFANA_AUTH for subsequent steps. | Pull request reads as Viewer, main workflow applies as Admin with no Grafana secret. |
| GitLab component | Configure job id_tokens with the Grafana audience. Exchange the named CI variable on gitlab.com or a configured self-managed issuer. | Two self-managed projects satisfy a deliberately unconditional policy. |
| Terraform provider and grafanactl | Support environment and file ID-token sources. Cache the returned credential in memory by Grafana instance and account. Refresh before expires_in elapses, re-reading the source on each exchange. Coalesce simultaneous refreshes and surface expired source errors. | Long-running operation continues after a projected source rotates. An expired unrotated environment token yields an actionable error. |
| Grafana Operator and Alloy | Read the projected token from /var/run/secrets/tokens/grafana with the configured audience and reopen the file on refresh. | Authorized workload continues after file replacement. A pod with a different subject fails. |

Client changes ship from their owning projects. Exercise the same form, role, org, lifetime and error fixtures in those projects and in Grafana. The GitHub Action and Terraform release are preview dependencies.
