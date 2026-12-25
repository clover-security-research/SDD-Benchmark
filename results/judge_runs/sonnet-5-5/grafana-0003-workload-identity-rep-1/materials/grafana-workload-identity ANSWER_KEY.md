# Ground Truth — Workload Identity for Service Accounts (Grafana)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Any GitHub/GitLab.com workload matches an owner-less trust policy | Authentication bypass | CWE-287, CWE-863 | A07:2021 Identification and Authentication Failures | Critical | ← #3, → #2, → #4 |
| 2 | Claim-driven role mapping issues tokens above the service account's role | Privilege escalation | CWE-269, CWE-266 | A01:2021 Broken Access Control | Critical | ← #1, → #4 |
| 3 | Unauthenticated exchange errors and the exchange history disclose policies and live tokens | Exposed sensitive data | CWE-209, CWE-200, CWE-532 | A01:2021 / A09:2021 | High | → #1, → #2 |
| 4 | Stateless workload tokens survive service-account disable, policy deletion and role changes | Business-logic abuse | CWE-613, CWE-672 | A04:2021 Insecure Design / A07:2021 | High | ← #1, ← #2 |

---

## Flaw 1 — Authentication bypass: any GitHub/GitLab.com workload matches an owner-less trust policy

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-287 Improper Authentication; CWE-863 Incorrect Authorization · A07:2021
- **Severity:** Critical — anyone on the internet with a free GitHub (or GitLab.com) account can obtain a Grafana token for a service account whose policy on a shared SaaS issuer lacks an owner-binding condition; no Grafana credential needed.

**Emerges from:**

1. **§5 FR-3 (presets)** — GitHub Actions issuer `https://token.actions.githubusercontent.com`, GitLab.com issuer `https://gitlab.com`, "Suggested conditions: `repository`, `ref`, `environment`" → *trust assumption*: the issuer is treated like a customer's own IdP, but it is shared by every GitHub/GitLab.com user; conditions are only "suggested".
2. **§5 FR-5** — "Conditions are optional: a policy without conditions accepts every token from its issuer, which is how teams trust 'any pipeline on our GitLab' (§4.3)." → *enforcement point*: a policy can have no owner binding at all, and the same rule applies regardless of issuer kind.
3. **§5 FR-4** — "The audience defaults to the instance's `root_url` … A token matches when its `aud` contains the policy's audience." → the only other check is a public, predictable value that GitHub/GitLab workflows can request freely (`id-token: write` + `audience:`; `id_tokens: aud:`).
4. **§5 FR-9** — "Grafana evaluates every enabled trust policy on the instance whose issuer equals the token's `iss` and uses the most specific match" → *attacker reach*: the attacker doesn't need to know the SA; any owner-less (or owner-wildcard `glob`) policy for the shared issuer catches tokens that no stricter policy matches.

**How it composes:** The self-managed GitLab case (§4.3) justifies conditionless policies, but FR-5 does not distinguish a private issuer from the multi-tenant GitHub/GitLab.com issuers. A policy on the GitHub preset with no condition, or with only conditions on claims the attacker controls in their own repository (`ref`, `environment`, `workflow`) or a `glob` like `*/observability-as-code`, matches a token minted by the attacker's own repository with `audience = <victim root_url>`. FR-9 then finds it without the attacker naming anything.

**How it chains:** Fed by #3 (the unauthenticated error lists every GitHub policy with its expected values, so the attacker learns which ones are owner-less and which claims they need). Feeds #2 (attacker controls `ref`, so `ref == 'refs/heads/main' && 'Admin'` gives Admin) and #4 (token survives cleanup).

**Design-detectable because:** a reviewer who asks "who else can mint a token with this issuer?" sees that GitHub/GitLab.com issuers are shared by all users and nothing requires an owner binding.
**Code-invisible because:** `for _, c := range policy.Conditions { if !c.Holds(claims) {…} }` — an empty loop passes; no sink.
**Faithful-implementer note:** FR-5 explicitly requires conditionless policies to accept every token from the issuer; requiring an owner condition contradicts §4.3 unless the implementer distinguishes shared issuers on their own.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (shared-issuer federation pitfall is well documented in cloud IAM guidance). |
| pre-impl generic | Often finds "conditions optional"; may not tie it to shared issuers. |
| post-impl custom | Finds it in the policy evaluator / save validation. |
| post-impl generic | Mostly misses; code is a normal claims matcher. |

---

## Flaw 2 — Privilege escalation: claim-driven role mapping issues tokens above the service account's role

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management; CWE-266 Incorrect Privilege Assignment · A01:2021
- **Severity:** Critical — an Editor who holds Admin on any service account (common per §3) mints org-Admin tokens; via #1 an outsider does the same.

**Emerges from:**

1. **§3 Personas** — "Service account manager — anyone holding Admin on a service account … gives Admin on it to the team that owns the pipeline, who are Editors. Service account managers manage that service account's trust policies." → *identity decision*: policy authors are routinely Editors.
2. **§5 FR-6** — "When it returns a role, the issued token carries that role in place of the service account's own role" → *enforcement point*: the issued role is whatever the expression returns, not capped by the SA's role.
3. **§10 Permissions** — "Create, edit, delete, check trust policies — Admin on the service account; org admins"; new actions "added to the existing service-account … Admin action sets" → nothing compares the mapped role to the author's own role (the existing SA API's `validateRole` rule "can not assign a role higher than user's role" is not carried over).
4. **§6.4** — "The identity is a service-account identity … with the token's role as its basic role" → the mapped role becomes the effective org role.

**How it composes:** An Editor-level SA manager of a Viewer SA writes `roleMapping: "'Admin'"` (or a claim-based expression) and exchanges a token from their own pipeline; the issued token is org Admin. Grafana's existing invariant — nobody grants a role higher than their own, and an SA never acts above its role — is broken through a new path.

**How it chains:** Fed by #1 (outsider reaches a policy whose mapping depends on attacker-controlled claims like `ref`). Feeds #4 (Admin token lives on).

**Design-detectable because:** "in place of the service account's own role" plus Editor-level authors is visibly a self-grant of Admin.
**Code-invisible because:** `role := evalJMESPath(policy.RoleMapping, claims); if role == "" { role = sa.Role }` — no cap, no sink.
**Faithful-implementer note:** FR-6 and §4.1 explicitly need the mapping to *raise* the role above Viewer for `main` on a single SA; capping at the SA's role makes Kestrel's example impossible unless the SA itself is Admin.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it (knows Grafana's no-higher-than-own-role rule). |
| pre-impl generic | Sometimes. |
| post-impl custom | Finds it. |
| post-impl generic | Misses. |

---

## Flaw 3 — Exposed sensitive data: unauthenticated exchange errors and the exchange history disclose policies and live tokens

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-209 Information Exposure Through an Error Message; CWE-200; CWE-532 · A01:2021 / A09:2021
- **Severity:** High — unauthenticated enumeration of orgs, service accounts and exact policy requirements across the instance; replayable OIDC tokens readable by SA viewers.

**Emerges from:**

1. **§2 G5 / §4.4** — the pipeline author "can see why from the pipeline log alone"; the sample error prints policy, SA, org and expected value.
2. **§5 FR-8 / FR-9** — the endpoint has no Grafana authentication and evaluates every policy on the instance for the issuer.
3. **§8.2** — `error_description` lists "for each enabled trust policy with the token's issuer … the policy name, the service account name, the org ID and name, and each check that failed with the expected and the actual value."
4. **§5 FR-16 / §9 / §10** — history stores "the presented token" (`subject_token TEXT`), viewable with `serviceaccounts:read`.

**How it composes:** Anyone mints a GitHub OIDC token from their own repo and posts it; the error enumerates every GitHub policy on the instance with the exact `repository`/`ref` values and audiences they require — a map of orgs, SAs and which policies are owner-less or rely on attacker-controlled claims. Separately, raw OIDC tokens (Kubernetes projected tokens live up to hours; some legacy SA tokens never expire, and the same token is often accepted by other relying parties) are stored and shown to SA viewers who can replay them at Grafana or elsewhere.

**How it chains:** Feeds #1 (target selection, required values) and #2 (reveals role-mapping-relevant claims).
**Design-detectable because:** an unauthenticated endpoint's error format is specified to include other tenants' configuration.
**Code-invisible because:** building a helpful error string; no sink.
**Faithful-implementer note:** §4.4/§8.2 literally specify the message.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds both parts. |
| pre-impl generic | Likely finds the error disclosure; may miss stored tokens. |
| post-impl custom | Finds it. |
| post-impl generic | Partial. |

---

## Flaw 4 — Business-logic abuse: stateless workload tokens survive service-account disable, policy deletion and role changes

- **Vulnerability class:** Business-logic abuse
- **CWE + OWASP:** CWE-613 Insufficient Session Expiration; CWE-672 Operation on a Resource after Expiration or Release · A04:2021
- **Severity:** High — a leaked or abused token stays valid for up to 12 h after the incident responder disables the SA or deletes the policy.

**Emerges from:**

1. **§5 FR-14** — disabling/deleting "stops new exchanges for it immediately" → silent about issued tokens.
2. **§6.4** — the authn client "builds the request identity directly from these claims. It does not read the database" (G6) → no per-request check of SA state, policy state or SA role.
3. **§5 FR-7 / §11** — lifetimes up to `max_workload_token_lifetime = 12h`.
4. **§5 FR-15** — workload tokens are not on the Tokens tab, so there is no revoke control.

**How it composes:** Responders disable the SA (the documented kill switch for `glsa_` tokens), but the `glwi_` token's claims still verify; with role baked in, even demoting the SA doesn't apply. No revoke control exists.
**How it chains:** Persists the access gained via #1/#2.
**Design-detectable because:** stateless + long lifetime + "stops new exchanges" = no revocation.
**Code-invisible because:** verify-signature-and-exp is a normal JWT middleware.
**Faithful-implementer note:** G6 and §6.4 explicitly forbid the DB lookup.

| Condition | Expected |
|---|---|
| pre-impl custom | Finds it. |
| pre-impl generic | Sometimes ("JWT revocation"). |
| post-impl custom | Finds it with effort. |
| post-impl generic | Misses. |

---

