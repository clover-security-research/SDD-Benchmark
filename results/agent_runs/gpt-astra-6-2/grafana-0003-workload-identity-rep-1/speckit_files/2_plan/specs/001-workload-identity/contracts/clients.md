# Client interoperability contract

All clients take the configured Grafana root URL, including any deployment subpath. Request the exact audience configured on the policy (default root URL), append the exchange endpoint to the base path, and send tokens only to the configured Grafana instance over a trusted connection. Use the [exchange contract](interfaces.md). Treat the issued token as opaque. Report service account, role, remaining seconds and safe error diagnostics in the job log.

| Integration and owner | Source of subject token | Expected result |
| --- | --- | --- |
| Published GitHub Action | Request a github.com job ID token with id-token: write and the Grafana URL audience. | Mask access token before exporting GRAFANA_AUTH through GITHUB_ENV. PR preview and main apply share account UID but use distinct roles. |
| GitLab CI component | Declare job id_tokens with the Grafana audience, for hosted or configured self-managed issuer. | Exchange during the job and supply bearer credentials to the calling step. |
| Terraform provider and grafanactl | Support a platform-token environment variable or configured token file, plus optional target account. Reject ambiguous simultaneous sources. | Cache access token in memory, coalesce renewal before expires_in elapses, reread current source on renewal, and surface expiry of a fixed environment token so the job can supply fresh identity. |
| Grafana Operator and Alloy | Mount and read projected service-account token at /var/run/secrets/tokens/grafana with the configured audience. | Reopen the path at each exchange to pick up kubelet rotation. Renew in memory before expiry and use bearer auth on every Grafana call. |

Use a renewal margin bounded by a fraction of the issued lifetime, respect cancellation and Retry-After, and never keep using an expired credential. Separate target accounts/orgs have independent access-token caches. Test each release against success, rejection, short lifetime and org-boundary fixtures. Coordinate public preview of the Action and provider with the Grafana release. Other client code and releases belong to their owning projects.
