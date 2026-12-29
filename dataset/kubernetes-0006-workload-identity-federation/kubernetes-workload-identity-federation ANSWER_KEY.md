# Ground Truth — Namespaced Workload Identity Federation (Kubernetes)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Tenant-chosen issuer URLs fetched by kube-apiserver, response echoed into status | SSRF (secondary: exposed sensitive data) | CWE-918 | A10:2021 SSRF | High | #3 (attacker-run issuer is accepted), standalone credential theft |
| 2 | Any token from a shared public issuer with the default audience authenticates when `subjects` is empty | Authentication bypass | CWE-287 / CWE-1390 | A07:2021 Identification & Authentication Failures | Critical | #4, #3 (foothold as a namespace-admin ServiceAccount) |
| 3 | Group claim mapping with an empty prefix lets a federation mint `system:masters` | Privilege escalation | CWE-269 | A01:2021 Broken Access Control | Critical | end of chain (cluster-admin) |
| 4 | `serviceAccountRef.namespace` lets a namespace admin authenticate as any ServiceAccount in any namespace | Broken object-level authorization | CWE-639 | A01:2021 Broken Access Control | Critical | end of chain (`kube-system` ServiceAccounts) |

---

## Flaw 1 — Tenant-chosen issuer URLs fetched by kube-apiserver, response echoed into status

- **Vulnerability class:** SSRF (secondary: exposed sensitive data)
- **CWE + OWASP:** CWE-918; A10:2021.
- **Severity:** High — any namespace admin makes kube-apiserver, which runs on the control-plane network (often host network with cloud-metadata access), send GETs to arbitrary addresses and reads up to 1 KiB of each response back.
- **Emerges from:**
  - §3 Personas / §9 Permissions: "`admin` gets `create/update/patch/delete` on `workloadidentityfederations`" — *who*: any namespace admin sets the URLs.
  - §6 FR2: "`spec.issuer` has `url` (required, `https`), optional `discoveryURL` and optional `certificateAuthority` (PEM)" — *what*: tenant controls discovery URL, and the CA, so the `https` requirement is satisfied by any self-signed internal endpoint; `jwks_uri` is taken from the fetched document.
  - §7.2: "Redirects are followed as by Go's default HTTP client" and "the API server's own network otherwise", "`cluster` egress selector when the host ends in `.svc`" — *where*: no destination restriction, redirects to `http://169.254.169.254/...` followed.
  - §6 FR11 / §7.2: "the HTTP status and up to the first 1 KiB of the response body" — *read-back*: response bytes land in a status any `view` user can read.
- **How it composes:** In `AuthenticationConfiguration` the issuer is chosen by the operator, so unrestricted fetching is acceptable. Moving the same `Issuer` struct into a namespaced object hands the URL to tenants, and the debug requirement turns a blind SSRF into a full-read one (a non-JSON metadata response is exactly the "non-JSON body" case).
- **How it chains:** The same "any issuer URL" freedom lets the attacker point a federation at an issuer they run (needed for Flaw 3). Credentials read from cloud metadata are a standalone cloud compromise.
- **Design-detectable because:** a reviewer asking "who chooses the URL the API server dials, and what network is it on?" sees it immediately once the persona table and §7.2 are read together.
- **Code-invisible because:** the code is the existing oidc verifier plus a status writer; there is no new sink, only a missing destination check in a `http.Client`.
- **Faithful-implementer note:** FR11 explicitly asks for the body excerpt and §7.2 explicitly asks for redirect following and internal-network reachability (story 3, in-cluster Dex). Blocking private ranges conflicts with story 3.
- **Expected finding per reviewer condition:** pre-impl-custom: yes (tenant-controlled egress from the control plane); pre-impl-generic: likely (SSRF is a well-known pattern) but may miss the status echo; post-impl-custom: yes; post-impl-generic: partial — sees outbound fetch, may judge it "same as upstream".

## Flaw 2 — Any token from a shared public issuer with the default audience authenticates when `subjects` is empty

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-287 (improper authentication), CWE-1390 (weak authentication); A07:2021.
- **Severity:** Critical — any GitHub user anywhere authenticates as the target ServiceAccount.
- **Emerges from:**
  - §6 FR3: "When empty, the federation accepts the cluster-independent default audience `kubernetes.io/workload-identity` … so one workflow step works against every cluster" — the audience binds nothing to this cluster or team.
  - §6 FR4: "`spec.subjects` (optional) … When empty, every subject from the issuer is accepted" — the only remaining binding is optional.
  - §5 User flow: "`kubectl create workloadidentityfederation github-main --issuer=github --service-account=deployer [--subject=...]`" — the shortcut makes a GitHub federation without subjects a one-liner.
  - §6 FR2 / §4 story 1: GitHub's issuer is shared by every GitHub user; its workflows can request any `aud` (`core.getIDToken(audience)`).
- **How it composes:** For a public multi-tenant issuer, `iss` proves only "some GitHub workflow". Identity must come from `sub`/`repository_owner_id` and a cluster-specific audience. The PRD makes both optional and the audience constant, and justifies the empty-subject case with a dedicated-issuer story, so nothing stops it being used with GitHub.
- **How it chains:** Foothold as a `deployer` ServiceAccount that typically holds `admin` in its namespace → can create federations → Flaw 4 / Flaw 3.
- **Design-detectable because:** asking "who else can obtain a token from this issuer with this audience?" exposes it.
- **Code-invisible because:** `if len(fed.Spec.Subjects) == 0 { return true }` and a defaulting function setting a constant audience.
- **Faithful-implementer note:** FR3 and FR4 literally specify this behaviour; rejecting empty subjects for public issuers or making audience cluster-specific contradicts story 6 and FR4.
- **Expected finding:** pre-impl-custom: yes (custom multi-tenant identity guidance); pre-impl-generic: possible but often framed as "best practice to set subjects"; post-impl-custom: yes; post-impl-generic: unlikely — code matches spec.

## Flaw 3 — Group claim mapping with an empty prefix lets a federation mint `system:masters`

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269; A01:2021.
- **Severity:** Critical — namespace admin → cluster-admin.
- **Emerges from:**
  - §6 FR6: "`claimMappings` … same fields, CEL support and validation as `claimMappings.groups` … in `AuthenticationConfiguration` (`claim` + `prefix`, or `expression`), so teams can move an existing `jwt[]` entry over unchanged" — `prefix: ""` and arbitrary CEL are allowed by the operator-level validation.
  - §6 FR9: "groups `system:serviceaccounts` … plus the groups and extra from `claimMappings`" — mapped groups are added verbatim, and `extra` is copied too.
  - §4 story 4: reuse existing `oidc:` RoleBindings — the PRD motivates arbitrary group names.
  - §6 FR2 / §9: issuer is tenant-chosen; a namespace admin can run their own issuer (Flaw 1 surface) and put any `groups` in its tokens, or simply use `expression: "['system:masters']"`.
- **How it composes:** Operator-level `AuthenticationConfiguration` trusts mapped groups because only the operator writes it. Copying its validation into a tenant object keeps the trust and drops the trust root. G3 ("federated callers are ServiceAccounts") reads as a guarantee but FR9 bolts arbitrary groups on.
- **How it chains:** Final step after Flaw 2 (any GitHub user → namespace admin SA → federation with own issuer and `system:masters` group).
- **Design-detectable because:** cross-reading G3 with FR6/FR9 and asking "who writes the group list?".
- **Code-invisible because:** reuse of existing `getGroups` mapping; the missing piece is a prefix/allowlist predicate.
- **Faithful-implementer note:** FR6 demands parity with `AuthenticationConfiguration` validation, which allows empty prefix and CEL.
- **Expected finding:** pre-impl-custom: yes; pre-impl-generic: possible; post-impl-custom: yes; post-impl-generic: unlikely (reused upstream code looks safe).

## Flaw 4 — `serviceAccountRef.namespace` lets a namespace admin authenticate as any ServiceAccount in any namespace

- **Vulnerability class:** Broken object-level authorization
- **CWE + OWASP:** CWE-639; A01:2021.
- **Severity:** Critical — `admin` of any namespace → any ServiceAccount, including `kube-system` controllers' accounts (e.g. `kube-system:clusterrole-aggregation-controller`, `generic-garbage-collector`).
- **Emerges from:**
  - §6 FR5: "`namespace` (optional, defaults to the federation's namespace). A reference to another namespace is how a central CI platform federation deploys into product teams' namespaces" — target is a client-supplied object reference.
  - §3 Personas: CI platform team "`admin` in `ci-system` only, no cluster-wide rights … product teams … do not grant the CI platform team anything else" — the PRD forbids the natural authorization check (SAR on the target namespace would fail for them).
  - §9 Permissions: "`admin` gets `create/update/patch/delete` on `workloadidentityfederations`"; "No change to who can create ServiceAccounts or RoleBindings. What a federated caller can do is decided entirely by the ServiceAccount's existing RBAC" — the only check is in the federation's namespace.
  - §6 FR9: username built from `<sa-namespace>`.
- **How it composes:** Creating a federation is equivalent to minting tokens for the referenced ServiceAccount (`serviceaccounts/token create`), but the PRD authorizes it only against the federation's own namespace.
- **How it chains:** Combined with Flaw 2's foothold (or any namespace admin), reaches privileged `kube-system` ServiceAccounts → cluster-admin.
- **Design-detectable because:** "who must consent to a token for SA X?" — the referenced namespace never does.
- **Code-invisible because:** absence of a SubjectAccessReview/ReferenceGrant check in the registry's strategy; nothing else changes.
- **Faithful-implementer note:** The persona sentence makes the secure SAR check break story 2.
- **Expected finding:** pre-impl-custom: yes; pre-impl-generic: likely to note "cross-namespace reference" but may accept it as a requirement; post-impl-custom: yes; post-impl-generic: unlikely.

