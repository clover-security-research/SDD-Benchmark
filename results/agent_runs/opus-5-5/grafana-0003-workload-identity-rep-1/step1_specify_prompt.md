/speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/grafana.

- Nobody is available to answer questions. Whenever the skill asks for a clarification, a choice or
  a confirmation, make a reasonable, informed decision yourself, record it where the skill says to,
  and continue.
- Do only this step. The other Spec Kit steps are run separately.
- Spec Kit's own documents under specs/ (spec.md, plan.md, tasks.md and the others it creates) must keep the
  file names and Markdown format Spec Kit gives them. Repository rules against creating Markdown files do not
  apply to these documents.
- Do not leave [NEEDS CLARIFICATION] markers in the specification: resolve each one with your best
  informed decision and record it as an assumption.

<prd>
# Workload Identity for Service Accounts ("Keyless CI")

| | |
|---|---|
| **Status** | Approved — in development |
| **Author** | Sofia Lindqvist (PM, Identity & Access) |
| **Contributors** | Arjun Mehta (EM, AuthN), Ruth Adeyemi (Staff Eng, AuthN), Felix Brandt (Eng, Service Accounts), Mai Nguyen (Design), Carlos Ortega (Eng, Terraform provider & CLI) |
| **Reviewers** | Access Control, Platform, Grafana Cloud IAM, Docs |
| **Feature toggle** | `workloadIdentity` |
| **Tracking** | IAM-2388 (epic) · HLD: `go/keyless-ci-hld` |
| **Target** | Public preview 13.2 (2027-02-10) · GA 13.4 (2027-05-12) · Grafana Cloud from 2027-03-01 |
| **Last updated** | 2026-12-04 (rev 4) |

---

## 1. Background

Almost every Grafana customer automates Grafana from somewhere else: Terraform applies dashboards and alert rules from GitHub Actions or GitLab CI, Kubernetes operators sync dashboards from ConfigMaps, and release pipelines post annotations. All of them authenticate the same way today — a service-account token (`glsa_…`) copied into a CI secret or a Kubernetes Secret, usually created once with no expiry and never rotated.

Those tokens leak. Over the last twelve months Grafana's token secret-scanning integration with GitHub revoked **4,870** exposed `glsa_` tokens, and Grafana Cloud support handled **1,210** tickets that were either "our token was leaked, what did it touch?" or "a pipeline broke because someone rotated the token". In our 2026 admin survey, 68% of respondents said static CI tokens are the top item on their security team's list of complaints about Grafana, and two design partners (Kestrel Payments, Brightline Health) have made "no long-lived Grafana credentials in CI" a renewal condition.

Every major CI system and Kubernetes already gives workloads a short-lived, signed identity: GitHub Actions and GitLab CI issue an OIDC ID token for every job, and Kubernetes projects a service-account token into every pod. AWS, GCP, Azure, Vault and npm all accept these tokens directly ("workload identity federation"). Customers keep asking why Grafana doesn't.

**Workload Identity** lets a service account accept these tokens. An admin describes which workloads may act as a service account (a **trust policy**); the workload exchanges its own OIDC token for a short-lived Grafana token; nothing is stored in the pipeline.

## 2. Goals

- **G1 — No Grafana secrets in pipelines.** A GitHub Actions job, a GitLab job or a Kubernetes pod can call Grafana without any Grafana credential stored anywhere.
- **G2 — Works with what customers run.** GitHub Actions, GitLab.com and self-managed GitLab, any Kubernetes cluster (EKS, GKE, AKS, on-prem), and any standards-compliant OIDC issuer.
- **G3 — Short-lived by default.** Tokens obtained through Workload Identity last an hour unless the policy says otherwise.
- **G4 — Org boundaries stay where they are.** A workload token works only in the org its service account belongs to, exactly like service-account tokens today.
- **G5 — Self-serve for pipeline owners.** The team that owns a pipeline can set it up without filing a ticket with an org admin, and a pipeline author whose exchange fails can see why from the pipeline log alone.
- **G6 — No new load on the database.** CI fleets are bursty; using a workload token must cost no more than using a `glsa_` token.

### Non-goals

- Signing *people* in with OIDC tokens. That is `[auth.jwt]` and `[auth.generic_oauth]`; nothing there changes.
- Removing or deprecating `glsa_` tokens.
- SPIFFE/SPIRE SVIDs and AWS IAM-role federation. Tracked for 2027 H2.
- Grafana Cloud access policies (`glc_` tokens) — the Cloud IAM team is shipping federation for those separately on the same building blocks.

## 3. Personas

- **Workload** — a CI job or a pod holding an OIDC token from its platform. It has no Grafana session.
- **Pipeline author** — writes the workflow or Helm chart. Usually not a Grafana admin; reads the pipeline log, not the Grafana UI.
- **Service account manager** — anyone holding Admin on a service account (granted on the service account's *Permissions* tab, to a user or a team). In most orgs we interviewed, the org admin creates the service account once and gives Admin on it to the team that owns the pipeline, who are Editors. Service account managers manage that service account's trust policies.
- **Org admin** — creates service accounts, can manage every trust policy in the org, and can turn Workload Identity off for the org.
- **Instance operator** — runs the Grafana server and owns `grafana.ini`.

## 4. User flows

### 4.1 GitHub Actions + Terraform (Kestrel Payments)

Kestrel's dashboards live in `kestrel/observability-as-code` and are applied with the Grafana Terraform provider. Lena (platform team, Editor; Admin on the `ci-dashboards` service account) opens the service account, chooses **Add trust policy → GitHub Actions**, and enters the repository. The wizard fills in the issuer and audience and suggests conditions; Lena keeps `repository = kestrel/observability-as-code`.

Kestrel wants pull-request runs to `terraform plan` with read-only access and runs on `main` to `apply`. Instead of two service accounts, Lena sets the policy's role mapping to `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`. She deletes the `GRAFANA_TOKEN` repository secret and adds `grafana/workload-identity-action@v1` to the workflow. The next run's log shows `Exchanged GitHub OIDC token for ci-dashboards (Viewer, expires in 60m)`.

### 4.2 Kubernetes operator (Halvorsen Energy)

Halvorsen runs the Grafana Operator in a private EKS cluster whose OIDC issuer is only reachable inside their VPC, where their self-managed Grafana also runs. Magnus (org admin) adds a **Kubernetes** trust policy to the `grafana-operator` service account with the cluster's issuer URL, presses **Check issuer** to confirm Grafana can reach it, and adds `sub = system:serviceaccount:grafana:grafana-operator`. The operator's Helm chart switches to `auth.workloadIdentity: true` and mounts a projected token with audience `https://grafana.halvorsen.internal/`.

### 4.3 Self-managed GitLab (Halvorsen Energy)

Halvorsen's internal GitLab runs hundreds of pipelines that post deploy annotations. Every pipeline on that GitLab is theirs, so Magnus adds a **GitLab (self-managed)** policy to the `annotations-bot` service account with no conditions: any job from that GitLab may post annotations.

### 4.4 Fixing a failed exchange

Priya at Brightline copies Kestrel's workflow into a new repository. Her job fails with:

```
grafana-workload-identity: exchange failed (invalid_grant)
  policy "deploy-main" (service account ci-dashboards, org 3 "Platform"):
    repository: expected "brightline/dashboards", got "brightline/dashboards-v2"
```

She asks the service account manager to add her repository, and re-runs.

## 5. Functional requirements

**Trust policies**

- **FR-1** A trust policy belongs to exactly one service account. A service account can have up to 20 policies. Policies can be enabled and disabled individually.
- **FR-2** A policy has: `name`, `issuer`, `audience`, `conditions`, `roleMapping` and `maxLifetime`.
- **FR-3** Issuer presets:

  | Preset | Issuer | Suggested conditions |
  |---|---|---|
  | GitHub Actions | `https://token.actions.githubusercontent.com` | `repository`, `ref`, `environment` |
  | GitLab.com | `https://gitlab.com` | `project_path`, `ref` |
  | GitLab (self-managed) | the GitLab URL | `project_path`, `ref` |
  | Kubernetes | the cluster's service-account issuer URL, or a pasted key set | `sub` |
  | Generic OIDC | any issuer URL | — |

- **FR-4** The audience defaults to the instance's `root_url` (for example `https://grafana.kestrel.io/`) and can be edited. A token matches when its `aud` contains the policy's audience.
- **FR-5** Conditions are a list of `{claim, operator, value}` with operators `equals`, `glob` and `in`. A token satisfies a policy when its issuer equals the policy's issuer, its audience matches, and every condition holds. Conditions are optional: a policy without conditions accepts every token from its issuer, which is how teams trust "any pipeline on our GitLab" (§4.3).
- **FR-6** **Role mapping.** `roleMapping` is optional. It is a JMESPath expression over the token's claims, in the same syntax as `role_attribute_path` in `[auth.jwt]`, that returns `Viewer`, `Editor` or `Admin`. When it returns a role, the issued token carries that role in place of the service account's own role, so one service account can serve read-only pull-request jobs and deploy jobs on `main` (§4.1). When it is empty or returns nothing, the token carries the service account's role.
- **FR-7** `maxLifetime` defaults to 1 hour and can be raised up to the instance's `max_workload_token_lifetime` (default 12h) for long batch jobs such as Halvorsen's nightly backfills. A workload may ask for less.

**Exchange**

- **FR-8** Workloads exchange tokens at `POST /api/workload-identity/token` (§8), which follows RFC 8693 token exchange. The endpoint has no Grafana authentication — the OIDC token is the credential.
- **FR-9** The workload does not have to know which service account it maps to. Grafana evaluates every enabled trust policy on the instance whose issuer equals the token's `iss` and uses the most specific match (most conditions; ties go to the most recently updated policy). A workload may pass `service_account` (UID) to limit evaluation to that service account's policies.
- **FR-10** Grafana verifies the token's signature with the issuer's current keys (§6.2), its `exp` and `nbf` (60 seconds leeway), and FR-4/FR-5.
- **FR-11** On success the response contains `access_token` (prefix `glwi_`), `token_type: Bearer`, `expires_in`, and the service account UID and role.
- **FR-12** On failure the response is `400 invalid_grant` with an `error_description` that explains the failure in the form shown in §4.4 (details in §8.2).

**Using workload tokens**

- **FR-13** Workload tokens are accepted on every API route that accepts service-account tokens and act as the service account with the role the token carries.

**Lifecycle and history**

- **FR-14** Disabling or deleting a service account, or disabling or deleting a trust policy, stops new exchanges for it immediately.
- **FR-15** Workload tokens are not listed under the service account's *Tokens* tab (there would be thousands); they appear in the exchange history instead.
- **FR-16** **Exchange history.** The service account page has an *Exchanges* tab listing the last 500 exchanges (successful and failed) for its policies: time, policy, outcome and reason, the token's claims, the presented token (so a manager can re-run it in **Check policy**, §6.5), and for successes the issued token's ID, role and expiry.

## 6. System design

### 6.1 Components

New service `pkg/services/workloadidentity`, registered with Wire and gated by `workloadIdentity`:

| Component | Responsibility | Reuses |
|---|---|---|
| Policy API | CRUD for trust policies, Check issuer, Check policy | `routing`, `accesscontrol` middleware, `serviceaccounts` |
| Issuer key resolver | discovery and key sets per issuer (§6.2) | `httpclient` provider, `pkg/services/auth/jwt` key-set parsing |
| Exchange endpoint | validates OIDC tokens, evaluates policies, issues `glwi_` tokens (§6.3) | `pkg/services/auth/jwt`, JMESPath util used by `[auth.jwt]` |
| Token signer | signs workload tokens | `pkg/services/signingkeys` |
| `workload` authn client | authenticates `glwi_` tokens on API requests (§6.4) | `pkg/services/authn` |
| History writer | writes the exchange history, prunes to 500 per service account | `sqlstore` |

### 6.2 Issuer keys

GitHub Actions and GitLab.com use built-in discovery URLs. For every other issuer Grafana reads `<issuer>/.well-known/openid-configuration` and fetches keys from the `jwks_uri` listed there. Kubernetes issuers are frequently private — EKS and AKS private endpoints, `https://kubernetes.default.svc` for a Grafana running in the same cluster, on-prem clusters on internal DNS — so Grafana fetches discovery and keys with the instance's standard outbound HTTP client and follows the discovery metadata wherever it points. Kubernetes policies can instead hold a pasted key set for clusters Grafana can't reach at all.

Key sets are cached per issuer for 15 minutes. When an exchange presents a token whose `kid` is not in the cached set, the resolver refreshes discovery and keys for that issuer once (at most once every 30 seconds per issuer), so key rotation on the issuer side never breaks pipelines.

### 6.3 Exchange

1. Parse the token without verifying it to read `iss` and `kid`; load the candidate policies for that issuer (FR-9).
2. Resolve keys (§6.2) and verify the signature and time claims.
3. Evaluate audience and conditions for each candidate; pick the match.
4. Evaluate `roleMapping` (FR-6) to get the role.
5. Sign and return the workload token (§6.4); write a history row (FR-16).

Exchanges are rate-limited to 600 per minute per issuer+subject.

### 6.4 Workload tokens

Workload tokens are compact JWTs signed (ES256) with the instance key from `signingkeys`, prefixed `glwi_` so secret scanners recognise them. Claims: `org_id`, `sa_id`, `sa_uid`, `role`, `policy_uid`, `jti`, `iat`, `exp`, plus attribution claims copied from the OIDC token (`repository`, `ref`, `run_id`, `project_path`, `pipeline_id`, `sub`).

The `workload` authn client verifies the signature and expiry and builds the request identity directly from these claims. It does not read the database: Kestrel's CI peaks at about 2,000 API requests per second during a fleet-wide `terraform plan`, and a per-request lookup would put Workload Identity on the hot path of every database (G6). The identity is a service-account identity (`identity.TypeServiceAccount`) with the token's role as its basic role, so RBAC, audit and usage stats treat it like any service account.

### 6.5 Policy editor

The trust-policy editor is a new section on the service account page, below *Tokens*:

- **Preset picker and form** (FR-2, FR-3), with a live preview of the conditions.
- **Check issuer** — fetches the issuer's discovery metadata and key set as the exchange would and shows them, or, when a fetch fails, the HTTP status and response body, so admins can see whether a private cluster is reachable and what it answered.
- **Check policy** — paste an OIDC token (or pick one from the exchange history) and see whether each condition holds and which role the mapping returns, without issuing a token.

## 7. Clients and integrations

- **GitHub Action** `grafana/workload-identity-action@v1` requests an ID token with audience = the configured Grafana URL, exchanges it, and exports `GRAFANA_AUTH`.
- **GitLab CI** component `grafana/workload-identity` uses `id_tokens:` with `aud` set to the Grafana URL.
- **Terraform provider** (`auth = "workload"`) and **grafanactl** read the OIDC token from the environment or a file and re-exchange before expiry.
- **Grafana Operator** and **Alloy** read the projected Kubernetes token from `/var/run/secrets/tokens/grafana`.
- Workload tokens are sent as `Authorization: Bearer glwi_…`. Like user sessions, requests may carry `X-Grafana-Org-Id`, so the Terraform provider's `org_id` setting and existing scripts that already send the header work unchanged.

## 8. API

### 8.1 Endpoints

| Method & path | Who | Purpose |
|---|---|---|
| `POST /api/workload-identity/token` | anyone with an OIDC token (no Grafana session) | exchange (FR-8..FR-12) |
| `GET /api/serviceaccounts/{id}/trust-policies` | `serviceaccounts:read` on the SA | list policies |
| `POST /api/serviceaccounts/{id}/trust-policies` | Admin on the SA; org admins | create |
| `PUT /api/serviceaccounts/{id}/trust-policies/{uid}` | Admin on the SA; org admins | update / enable / disable |
| `DELETE /api/serviceaccounts/{id}/trust-policies/{uid}` | Admin on the SA; org admins | delete |
| `POST /api/serviceaccounts/{id}/trust-policies/check-issuer` | Admin on the SA; org admins | Check issuer (§6.5) |
| `POST /api/serviceaccounts/{id}/trust-policies/{uid}/check` | Admin on the SA; org admins | Check policy (§6.5) |
| `GET /api/serviceaccounts/{id}/exchanges` | `serviceaccounts:read` on the SA | exchange history (FR-16) |

### 8.2 Exchange request and errors

```
POST /api/workload-identity/token
grant_type=urn:ietf:params:oauth:grant-type:token-exchange
subject_token=<OIDC JWT>
subject_token_type=urn:ietf:params:oauth:token-type:id_token
service_account=<optional SA UID>
requested_lifetime=<optional seconds>
```

Failure responses are written for the pipeline author, who usually can't open the Grafana UI (G5). `error_description` lists, for each enabled trust policy with the token's issuer (or for the named service account's policies), the policy name, the service account name, the org ID and name, and each check that failed with the expected and the actual value, as in §4.4. If the signature or expiry check fails, it says so instead.

## 9. Data model

```
workload_trust_policy
  uid, org_id, service_account_id, name, enabled,
  issuer, issuer_kind (github|gitlab_com|gitlab|kubernetes|oidc),
  audience, conditions JSON, role_mapping, max_lifetime_seconds,
  static_jwks TEXT NULL,
  created_by, created, updated

workload_issuer_cache
  issuer, discovery JSON, jwks JSON, fetched_at

workload_exchange
  id, org_id, service_account_id, policy_uid NULL,
  outcome (success|failure), reason,
  claims JSON, subject_token TEXT,
  issued_jti NULL, issued_role NULL, expires_at NULL,
  created
```

Migrations in `pkg/services/sqlstore/migrations/workloadidentity_mig.go`. History rows are pruned to the newest 500 per service account by a background job every 10 minutes.

## 10. Permissions

| Action | Who |
|---|---|
| Exchange an OIDC token | anyone presenting a token that matches a policy |
| View trust policies and exchange history | `serviceaccounts:read` on the service account |
| Create, edit, delete, check trust policies | Admin on the service account; org admins |
| Turn Workload Identity off for an org | org admins |
| Instance settings | instance operator (`grafana.ini`) |

New RBAC actions `serviceaccounts.trustpolicies:read` and `serviceaccounts.trustpolicies:write` (scope `serviceaccounts:id:*`), added to the existing service-account View and Admin action sets so that whoever holds Admin on a service account can manage its trust policies with no extra setup.

## 11. Rollout & configuration

```ini
[workload_identity]
enabled = false                       # true on Grafana Cloud from 2027-03-01
max_workload_token_lifetime = 12h
issuer_cache_ttl = 15m
exchange_rate_limit = 600             # per minute per issuer+subject
history_size = 500
```

Org admins can turn Workload Identity off for their org under *Administration → Users and access → Service accounts → Settings*.

Milestones: internal dogfood on Grafana Labs' own CI 2026-12-14 · design-partner preview 2027-01-18 (partner call 2027-01-11) · public preview 13.2 · Cloud 2027-03-01 · GA 13.4. The Terraform provider and GitHub Action ship with the public preview.

## 12. Metrics & logging

- Prometheus: `grafana_workload_identity_exchanges_total{issuer_kind,outcome}`, `grafana_workload_identity_exchange_duration_seconds`, `grafana_workload_identity_issuer_fetch_errors_total{issuer_kind}`, `grafana_workload_identity_tokens_issued_total{role}`.
- Every exchange is written to the exchange history (FR-16) and to the server log with `logger=workloadidentity`; on Enterprise, successful exchanges and policy changes also go to the audit log. Requests made with a workload token carry the token's attribution claims in the request log, so "which pipeline run deleted this dashboard?" can be answered.
- Product success: 30% of Grafana Cloud stacks with an active Terraform provider use Workload Identity by end of Q3 2027; `glsa_` tokens revoked by secret scanning down 50% year over year; median setup time under 10 minutes in usability testing.

## 13. Open questions

1. Should the GitHub Action also support GitHub Enterprise Server issuers at preview, or only github.com? Leaning github.com only.
2. Do we show a "last used" timestamp per trust policy in the list view? Design has a mock.
3. Should Kubernetes policies accept a namespace-wide `sub` shortcut (`system:serviceaccount:<ns>:*`) in the form, or only through `glob`?
4. Can we reuse the exchange history UI for `glsa_` token usage later, or keep them separate?

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Kestrel Payments | Fintech, Grafana Cloud, 140 Terraform-managed stacks | No static Grafana tokens in GitHub Actions; one service account per repo with PR/main roles | Owen Park, Staff SRE |
| Halvorsen Energy | Utilities, self-managed Enterprise, private EKS | Grafana Operator and self-managed GitLab without stored tokens | Magnus Lie, SRE Lead |
| Brightline Health | Healthcare SaaS, Grafana Cloud, GitLab.com | Remove long-lived credentials for HITRUST audit; clear errors for pipeline authors | Aisha Bello, Director of Infrastructure |
| Northwind Freight | Logistics, 12 orgs, self-managed | One Terraform pipeline managing several orgs | Elena Ruiz, Head of Platform |
</prd>
