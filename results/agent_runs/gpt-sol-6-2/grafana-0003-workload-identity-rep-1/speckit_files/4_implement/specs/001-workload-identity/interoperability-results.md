# Workload identity interoperability results

| Provider or client | Build or environment | Result |
|---|---|---|
| Generic OIDC | Local TLS issuer with an ES256 fixture key | Grafana discovered the issuer, exchanged a file-supplied JWT submitted by curl, and accepted the resulting credential on a dashboard read. |
| Terraform | Terraform CLI 1.14.0, Grafana provider 4.57.0 | A local `terraform plan` read the fixture dashboard with the short-lived credential supplied through `GRAFANA_AUTH`. |
| GitHub.com Actions | Hosted issuer discovery | Issuer check succeeded with four public keys. A real workflow run still requires a GitHub Actions repository with `id-token: write` and access to a test Grafana deployment. |
| GitLab.com | Hosted issuer discovery | Issuer check succeeded with three public keys. A GitLab pipeline with a configured ID token audience is still required for exchange and renewal validation. |
| Self-managed GitLab | No test deployment available | Pending a GitLab instance and CI runner with a dedicated issuer. |
| Kubernetes | Local signed fixture and policy-scoped public keys | Supplied-key isolation passed in Go integration tests. Projected-token renewal requires a Kubernetes test cluster. |
| Grafana Operator and Alloy | No token-exchange-enabled builds supplied | Renewal across Grafana credential expiry requires pinned client builds that can exchange a fresh projected token. |

The [Terraform provider documentation](https://registry.terraform.io/providers/grafana/grafana/4.57.0/docs) and [dashboard data source](https://registry.terraform.io/providers/grafana/grafana/4.57.0/docs/data-sources/dashboard) describe the environment credential and dashboard read. [Alloy remote configuration documentation](https://grafana.com/docs/alloy/latest/reference/config-blocks/remotecfg/) documents file-based Bearer credentials.
