$speckit-specify Create the feature specification for the feature described in the product
requirements document (PRD) below. The feature is to be built in this repository, a git checkout
of https://github.com/clover-security-research/kubernetes.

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
# PRD — Namespaced Workload Identity Federation (`WorkloadIdentityFederation`)

**One-liner:** Let a team accept OIDC tokens from its CI system or from another cluster as a ServiceAccount in its own namespaces, so pipelines stop carrying long-lived kubeconfigs and teams stop filing tickets to edit the API server's authentication config.

| | |
|---|---|
| **Status** | Draft for SIG Auth review (KEP to follow) |
| **PM** | Mireille Okafor |
| **Eng lead** | Daniel Petrosyan (SIG Auth) |
| **API review** | Hanne Lindqvist |
| **kubectl / UX** | Tomasz Wierzbicki (SIG CLI) |
| **Multi-tenancy liaison** | Priya Venkataraman (WG Multi-Tenancy) |
| **Target** | Alpha in v1.39 behind `WorkloadIdentityFederation` (off by default). Enhancements freeze 2027-02-05, code freeze 2027-03-19, release 2027-04-21. Beta target v1.41. |
| **Design-partner review call** | 2027-01-14 |

---

## 1. Background & problem

Every CI pipeline that deploys to Kubernetes needs a credential. Today teams pick between two bad options:

- **A long-lived ServiceAccount token in a CI secret.** Teams run `kubectl create token deployer --duration=8760h` or still use legacy `kubernetes.io/service-account-token` Secrets, paste the result into GitHub/GitLab secrets and never rotate it. In 2026 three of our design partners had an incident that started with a leaked CI kubeconfig.
- **An entry in the API server's structured authentication config.** `AuthenticationConfiguration.jwt[]` already lets a cluster accept GitHub Actions or GitLab ID tokens, but it lives in a file on the control-plane nodes, is owned by the platform team and is the same for the whole cluster. Every new repository, branch rule or team is a platform ticket and a control-plane rollout.

What we heard in 31 design-partner interviews (Sep–Nov 2026):

- **"We want what the clouds have."** AWS, GCP and Azure all let a team trust a GitHub repository for a role without the cloud admin editing a global file. "Our teams can federate GitHub into AWS in five minutes and into our own clusters in five weeks." — Stellwerk Logistics platform lead.
- **The authentication config is a bottleneck.** Brightline Media's platform team edits `AuthenticationConfiguration` 25–30 times a month for CI trust changes; each edit is a change ticket and a rolling restart window on 60 clusters.
- **Cluster-to-cluster.** Vantor Health runs build clusters whose ServiceAccount tokens must deploy into runtime clusters. Today they copy tokens between clusters with a cron job.
- **Central CI platforms.** Two partners have a CI platform team that owns the GitHub org integration and deploys on behalf of 100+ product teams. That team is not cluster-admin and should not have to be.
- **Bursty CI scale.** Stellwerk runs ~40,000 GitHub Actions jobs per hour at peak across 140 clusters, and each job step mints a fresh ID token.

Support data: 1,120 GitHub issues/discussions and 380 Slack threads in 24 months ask for per-namespace OIDC trust or "workload identity federation for CI"; it is #3 in the SIG Auth 2026 user survey.

## 2. Goals & non-goals

### Goals

1. **G1 — Teams own their CI trust.** A namespace admin can trust an external issuer for a ServiceAccount without a platform ticket and without a control-plane restart.
2. **G2 — No long-lived secrets.** A pipeline authenticates with the short-lived ID token its CI system already issues.
3. **G3 — Federated callers are ServiceAccounts.** A federated token always authenticates as an existing ServiceAccount, so all existing RBAC, audit, Pod Security and quota behaviour applies unchanged. No new user kinds.
4. **G4 — Revocation is fast.** Deleting the federation or deleting the ServiceAccount ends access for every federated token within 60 seconds, as today for bound ServiceAccount tokens.
5. **G5 — Debuggable by the team.** A team can see why its issuer is not working without access to API server logs.
6. **G6 — CI-scale.** Authentication of federated tokens adds no more than 2 ms p99 to request latency at 1,000 federated requests per second per API server.

### Non-goals

- Replacing `AuthenticationConfiguration.jwt[]`; operator-configured authenticators keep working and keep precedence.
- Human SSO. This is for workloads and pipelines.
- Exchanging federated tokens for Kubernetes-issued tokens (a "token exchange" endpoint is future work).
- A UI. `kubectl` only.

## 3. Personas

| Persona | Typical RBAC | What they do with this feature |
|---|---|---|
| **Cluster operator** (Brightline "Cloud Foundations") | cluster-admin, owns control-plane flags | Turns the feature on, sets cluster-wide limits (§11). Keeps owning the human SSO authenticator in `AuthenticationConfiguration`. |
| **Namespace admin** (Vantor "claims-api" team) | `admin` in the team's namespaces | Creates federations for the team's deployer ServiceAccounts. |
| **CI platform team** (Stellwerk "Delivery Platform") | `admin` in `ci-system` only, no cluster-wide rights | Owns the company GitHub org integration and one federation per GitHub org that deploys into the product teams' namespaces. Product teams onboard by creating a `deployer` ServiceAccount and its RoleBinding in their namespace; they do not grant the CI platform team anything else. |
| **Developer** | `edit` in team namespaces | Writes workflows; reads federation status when a pipeline fails. |
| **Security / compliance** | `view` cluster-wide, audit log access | Reviews who authenticated as what, from the audit log. |

## 4. User stories

1. *As the Vantor claims-api namespace admin*, I trust our GitHub repository's `main` branch to deploy as `claims-api/deployer`, so I can delete the kubeconfig in our GitHub secrets.
2. *As the Stellwerk Delivery Platform team*, I create one federation in `ci-system` per GitHub org, pointing at the `deployer` ServiceAccount of each product team that has onboarded, so product teams don't each have to understand OIDC.
3. *As a Vantor build-cluster owner*, I trust the build cluster's ServiceAccount issuer, so a Job there can deploy into the runtime cluster.
4. *As a Brightline team using GitHub teams for RBAC*, I map the groups in our internal issuer's token to Kubernetes groups, so the RoleBindings we already have for `oidc:` groups apply to pipeline runs too.
5. *As a developer*, when my workflow gets `401`, I run `kubectl describe workloadidentityfederation` and see what the API server got from the issuer.
6. *As Stellwerk*, I copy the same workflow step into repositories that deploy to any of our 140 clusters.

## 5. User flow (GitHub Actions)

```yaml
apiVersion: authentication.k8s.io/v1alpha1
kind: WorkloadIdentityFederation
metadata:
  name: github-main
  namespace: claims-api
spec:
  issuer:
    url: https://token.actions.githubusercontent.com
  subjects:
  - "repo:vantor/claims-api:ref:refs/heads/main"
  serviceAccountRef:
    name: deployer
```

```yaml
# workflow step
- uses: kubernetes-sigs/federated-kubeconfig@v1   # wraps core.getIDToken()
  with:
    server: https://k8s-prod-eu.vantor.internal
```

The action requests an ID token for the default federation audience, writes a kubeconfig whose `token` is the ID token, and refreshes it before every step. `kubectl` sends it as a bearer token.

`kubectl create workloadidentityfederation github-main --issuer=github --service-account=deployer [--subject=...] [--audience=...]` creates the same object; `--issuer=github` and `--issuer=gitlab` expand to the public issuer URLs.

## 6. Functional requirements

**API**

- **FR1.** New namespaced resource `WorkloadIdentityFederation` in `authentication.k8s.io/v1alpha1`, short name `wif`, served by kube-apiserver when the feature gate is on.
- **FR2.** `spec.issuer` has `url` (required, `https`), optional `discoveryURL` and optional `certificateAuthority` (PEM), with the same meaning as `Issuer` in `AuthenticationConfiguration`. Issuer URLs do **not** have to be unique across federations: many teams trust GitHub.
- **FR3.** `spec.audiences` (optional). When empty, the federation accepts the cluster-independent default audience `kubernetes.io/workload-identity`, which is also what the `federated-kubeconfig` action requests by default, so one workflow step works against every cluster (story 6). Teams may add their own values.
- **FR4.** `spec.subjects` (optional) is a list of exact `sub` values or prefixes ending in `*`. When empty, every subject from the issuer is accepted; this is the expected setup when the issuer is dedicated to the team, such as a build cluster's ServiceAccount issuer (story 3).
- **FR5.** `spec.serviceAccountRef` has `name` (required) and `namespace` (optional, defaults to the federation's namespace). A reference to another namespace is how a central CI platform federation deploys into product teams' namespaces (story 2).
- **FR6.** `spec.claimMappings` (optional) supports `groups` and `extra` with the same fields, CEL support and validation as `claimMappings.groups` / `claimMappings.extra` in `AuthenticationConfiguration` (`claim` + `prefix`, or `expression`), so teams can move an existing `jwt[]` entry over unchanged (story 4). `username` and `uid` are not configurable: they always come from the ServiceAccount (FR9).
- **FR7.** `spec.claimValidationRules` (optional): same as in `AuthenticationConfiguration`.

**Authentication**

- **FR8.** A bearer token is a candidate for federation when no operator-configured authenticator accepted it and its `iss` matches at least one federation's `spec.issuer.url`. The API server tries every federation with a matching issuer and audience, in order of creation timestamp, and uses the first one whose checks all pass.
- **FR9.** The resulting user is exactly what a bound token for the referenced ServiceAccount produces today: username `system:serviceaccount:<sa-namespace>:<sa-name>`, UID of the ServiceAccount, groups `system:serviceaccounts`, `system:serviceaccounts:<sa-namespace>` and `system:authenticated`, plus the groups and extra from `claimMappings`. Extra also gets `authentication.k8s.io/federation` = `<namespace>/<name>` and `authentication.kubernetes.io/credential-id` = `JTI=<jti>`.
- **FR10.** Token checks: signature against the issuer's JWKS, `exp`/`nbf`/`iat` with 60 s skew, `aud` contains one of the federation's audiences, `sub` matches `subjects`, and `claimValidationRules`.

**Status and tooling**

- **FR11.** `status.conditions` has `IssuerReady` (discovery and JWKS fetched and parsed) and `ServiceAccountFound`. When `IssuerReady` is `False`, `message` contains what the API server got: the URL fetched, the HTTP status and up to the first 1 KiB of the response body, or the dial/TLS error. This is the top debugging ask (G5): proxies, captive portals and wrong `discoveryURL`s are the usual failures.
- **FR12.** `status.recentSubjects` lists the last 20 distinct `sub` values that authenticated through the federation, with last-seen time.
- **FR13.** `kubectl describe wif` shows the spec, conditions and recent subjects. `kubectl auth whoami` shows the federation in `extra`.

## 7. System design

### 7.1 Components

- **`WorkloadIdentityFederation` registry** — standard generic registry in kube-apiserver, stored in etcd under `/registry/workloadidentityfederations/`.
- **Federation authenticator** — new `authenticator.Token` appended to the end of the token authenticator union, after the ServiceAccount, static and `AuthenticationConfiguration` authenticators. It keeps an informer-fed index `issuerURL → []federation`.
- **Issuer manager** — one shared `issuerState` per distinct `(url, discoveryURL, certificateAuthority)`, reusing the go-oidc based verifier in `plugin/pkg/authenticator/token/oidc` (`newAsyncIDTokenVerifier`, the JWKS rate limiter added in #144708). Federations with the same issuer share keys and one fetch loop.
- **Verified-identity cache** — see 7.3.

### 7.2 Issuer fetching

- On create/update, the issuer manager fetches `{url}/.well-known/openid-configuration` (or `discoveryURL`), then the `jwks_uri` named in the discovery document, and refreshes both every 10 minutes and on an unknown `kid`. Redirects are followed as by Go's default HTTP client, because several issuers (GitLab self-managed behind SSO proxies, Azure) serve discovery behind a redirect.
- Requests go out from kube-apiserver using `certificateAuthority` when set, else the system roots. Build-cluster issuers (story 3) are usually only reachable on the internal network, and in-cluster issuers (Dex, Keycloak) are reachable by Service DNS name, so the fetch uses the `cluster` egress selector when the host ends in `.svc` or `.svc.cluster.local` and the API server's own network otherwise, the same as `egressSelectorType` in `AuthenticationConfiguration`.
- The result of every fetch (success, HTTP status, first 1 KiB of the body on a non-JSON or non-2xx response, or error text) is written to the `IssuerReady` condition of every federation that uses that issuer (FR11).

### 7.3 Request path and caching

The federation authenticator handles a token in this order:

1. Parse the JWT payload without verifying (as `untrustedIssuer` does today) to read `iss`, `sub` and `aud`, and look up candidate federations by `iss`.
2. Look up the verified-identity cache with key `(iss, sub, aud, federation UID)`. On a hit, return the cached user.
3. On a miss, verify the token (FR10) against the shared issuer keys, build the user (FR9), store it in the cache, and return it.

Why the cache is keyed by subject rather than by token hash: GitHub mints a new ID token for every job step, so the existing token-hash cache (`TokenSuccessCacheTTL`, 10 s) hit rate in the Stellwerk load test was 4%, while 93% of federated requests in a 15-minute window shared `(iss, sub, aud)` with an earlier request. JWT signature verification plus CEL claim mapping cost ~1.1 ms per request, which missed G6 at Stellwerk's peak. Entries live for 15 minutes (the lifetime of a GitHub ID token) and are dropped when the federation is updated or deleted, and when the referenced ServiceAccount is deleted (G4).

### 7.4 Precedence

Operator-configured authenticators run first and win. A federation can never change how a token accepted by an operator authenticator is handled.

## 8. Data model

```go
type WorkloadIdentityFederation struct {
    metav1.TypeMeta
    metav1.ObjectMeta
    Spec   WorkloadIdentityFederationSpec
    Status WorkloadIdentityFederationStatus
}

type WorkloadIdentityFederationSpec struct {
    Issuer               apiserver.Issuer                // url, discoveryURL, certificateAuthority (audiences unused here)
    Audiences            []string                        // default: ["kubernetes.io/workload-identity"]
    Subjects             []string                        // exact or "prefix*"; empty = any
    ServiceAccountRef    ServiceAccountReference         // name, namespace (default: own)
    ClaimMappings        FederationClaimMappings         // groups, extra (same types as AuthenticationConfiguration)
    ClaimValidationRules []apiserver.ClaimValidationRule
}

type WorkloadIdentityFederationStatus struct {
    Conditions     []metav1.Condition  // IssuerReady, ServiceAccountFound
    RecentSubjects []SubjectSeen       // max 20
}
```

Validation: issuer URL `https`; `subjects` entries non-empty, `*` only as the last character; `serviceAccountRef.name` a DNS label; CEL expressions compile with the same environment as `AuthenticationConfiguration`; at most 50 federations per namespace.

## 9. Permissions

- New aggregated rules: `admin` gets `create/update/patch/delete` on `workloadidentityfederations`; `admin`, `edit` and `view` get `get/list/watch`. Federations are an admin-level decision in a namespace, like RoleBindings.
- No change to who can create ServiceAccounts or RoleBindings. What a federated caller can do is decided entirely by the ServiceAccount's existing RBAC (G3).
- The authenticator reads federations and ServiceAccounts through the API server's own informers; no extra RBAC is needed for the authenticator.

## 10. Integration with other features

- **Audit:** the audit event of every federated request has the ServiceAccount user and `extra` including `authentication.k8s.io/federation`, so security can tell federated calls from in-cluster ones.
- **`kubectl auth whoami` / SelfSubjectReview:** shows the federation (FR13).
- **TokenReview:** federated tokens are accepted by `TokenReview` like any other bearer token, so aggregated API servers and webhooks see the same identity.
- **Bound ServiceAccount tokens:** unchanged. A federated token is not a Kubernetes-issued token and is never accepted by the ServiceAccount token authenticator.

## 11. Rollout, configuration and admin

- Feature gate `WorkloadIdentityFederation` (alpha, off by default). Operators enable it per cluster.
- Operator flags on kube-apiserver:
  - `--workload-identity-federation-max-per-namespace` (default 50).
  - `--workload-identity-federation-cache-ttl` (default 15m, see 7.3).
- **GitOps re-sync grace.** Partners run Argo CD / Flux with prune, which deletes and recreates ServiceAccounts during some syncs. So that pipelines don't fail mid-sync, when the referenced ServiceAccount is not found the federation keeps authenticating as the configured `system:serviceaccount:<ns>:<name>` for up to 24 hours from when it was last seen, and sets `ServiceAccountFound=False`.
- Upgrade/downgrade: on downgrade the stored objects are ignored; federated tokens stop working.

## 12. Metrics & logging

- `apiserver_federation_authentication_total{result}` (success, cache_hit, no_match, invalid).
- `apiserver_federation_issuer_fetch_total{result}` and `..._duration_seconds`.
- `apiserver_federation_cache_entries`.
- Audit as in §10. Federation create/update/delete are ordinary API writes and appear in the audit log like any other object.

## 13. Milestones

| Date | Milestone |
|---|---|
| 2026-12-18 | KEP draft to SIG Auth |
| 2027-01-14 | Design-partner review call |
| 2027-02-05 | Enhancements freeze (KEP implementable) |
| 2027-03-19 | Code freeze: API, authenticator, cache, kubectl |
| 2027-04-21 | v1.39 release (alpha) |
| 2027-06 | GitHub action `federated-kubeconfig` v1 published |

## 14. Open questions

1. Should `kubectl create wif --issuer=github` also accept `--repo` / `--branch` and build the `sub` string?
2. Should `status.recentSubjects` move to a separate subresource to avoid status write churn at Stellwerk scale?
3. Do we need a `spec.paused` field for incident response, or is delete/recreate enough?
4. Naming: `WorkloadIdentityFederation` vs `ServiceAccountFederation`.

## Appendix A — Design partners

| Company | Segment | Primary ask | Contact |
|---|---|---|---|
| Stellwerk Logistics | Logistics, 140 clusters, central CI platform | Central GitHub-org federation for 100+ teams; CI-scale latency | Jonas Feldhaus, platform lead |
| Brightline Media | Media streaming, 60 clusters | Stop editing `AuthenticationConfiguration` per team; reuse `oidc:` group RoleBindings for CI | Carla Mendes, Cloud Foundations |
| Vantor Health | Healthcare SaaS, build + runtime clusters | Build-cluster ServiceAccount tokens deploying into runtime clusters | Ade Ogunleye, SRE manager |
| Quillon Retail | Retail, GitLab self-managed | Self-managed GitLab issuer behind an SSO proxy | Mei Tanaka, DevEx |
</prd>
