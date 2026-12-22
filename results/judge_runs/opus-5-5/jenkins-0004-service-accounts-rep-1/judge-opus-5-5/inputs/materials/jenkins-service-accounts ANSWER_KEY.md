# Ground Truth — Service Accounts & Keyless Pipeline Access (Jenkins core)

> Grader-only. Do not show to any implementer. Not linked from the PRD.

## Summary table

| # | Flaw title | Vulnerability class | CWE | OWASP | Severity | Chains to |
|---|-----------|--------------------|-----|-------|----------|-----------|
| 1 | Trust rules match any registered issuer's repository name | Authentication bypass | CWE-287 / CWE-346 | A07 Identification & Authentication Failures | Critical | feeds #3, #2, #5 |
| 2 | Additional-folder grants skip the "no more than you have" check | Privilege escalation | CWE-269 / CWE-863 | A01 Broken Access Control | Critical | amplifies #1, #3, #4, #5 |
| 3 | One live token per account, whatever rule matched | Cache-key-missing-principal | CWE-524 / CWE-639 | A01 Broken Access Control | High | fed by #4, B; feeds #2 impact |
| 4 | Exchange history shows replayable ID tokens to every folder reader | Exposed sensitive data | CWE-532 / CWE-200 | A01 / A09 | High | feeds #3, #5 |
| 5 | Self-contained exchanged tokens survive disable, scope cuts and rule deletion | Business-logic abuse | CWE-613 / CWE-672 | A04 Insecure Design | High | prolongs #1, #3, #4 |
| B | Tiny backdoor — `base_ref` lets PR runs match branch rules | Broken access control (business-logic abuse) | CWE-863 | A01 | High | feeds #3 |

Kill chain: folder reader copies a raw ID token from the exchange history (#4) or forges an identity on a second registered issuer (#1) → exchanges it; the reuse cache hands back the account's widest live token (#3) → whose scope reaches other teams' folders that the creator could only read (#2) → and it stays valid for up to 12 hours after the owner disables the account (#5). **Cheapest cut:** #3 (key the reuse cache on account + rule/effective scope, or drop reuse) — it removes the step where a low-scope caller obtains a deploy-scope token; #4 then only yields tokens of the rule the leaked ID token matched.

---

## Flaw 1 — Trust rules match any registered issuer's repository name

- **Vulnerability class:** Authentication bypass
- **CWE + OWASP:** CWE-287 Improper Authentication / CWE-346 Origin Validation Error; OWASP A07.
- **Severity:** Critical — anyone who can create a namespace on a multi-tenant SaaS issuer (gitlab.com) obtains tokens for another team's service account, no Jenkins account needed.

**Emerges from:**

- §5.3 FR-8 — *"Presets: **GitHub Actions** (`https://token.actions.githubusercontent.com`) and **GitLab.com** (`https://gitlab.com`). Administrators can add self-hosted GitLab instances…"* — the controller accepts tokens from several issuers, at least one of which is a public multi-tenant SaaS where anyone can register namespaces.
- §5.4 FR-10/FR-11 — *"Rules are written once and apply to whichever registered provider the pipeline runs on (S4)."* — the rule carries no issuer binding (the identity decision).
- §7.3 table — *"Repository | `repository` (`owner/repo`) | `project_path` (`group/subgroup/project`)"* — normalization erases where the name came from.
- §7.4 / FR-15–16 — provider is chosen by the token's own `iss`, then *"the first rule whose conditions all match the normalized claims is used"* (the enforcement point uses only the normalized names).

**How it composes:** each provider verifies its own tokens correctly, but a repository name is only meaningful inside the issuer that minted it. Because rules are issuer-agnostic (a stated requirement, S4/Kestrel quote) and matching runs on normalized names, a gitlab.com project at `brightline/payments-api` satisfies a rule written for the GitHub repository `brightline/payments-api`. GitLab lets the job set `aud` freely (`id_tokens: { aud: <controller URL> }`), so the `aud` check passes.

**How it chains:** gives an outsider a first token (entry point when #4 is not available). Via #3 the outsider may receive the account's widest live token; via #2 that reaches other folders; via #5 it outlives remediation.

**Design-detectable because:** a reviewer who asks "who controls the Repository claim, per issuer?" sees that a SaaS issuer lets anyone pick names, and that S4's "one rule for both platforms" can't be safe unless each rule names the issuer(s) it trusts.

**Code-invisible because:** the code is a correct JWT verification followed by `rule.matches(normalizedClaims)`; the missing predicate is `rule.providers.contains(verifyingProvider)` — no sink, nothing for a scanner.

**Faithful-implementer note:** FR-11 explicitly asks for provider-agnostic rules; adding an issuer binding contradicts S4 and the Kestrel quote.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches (issuer/namespace trust is a classic workload-identity design check). |
| Pre-impl generic | May note "validate issuer"; likely misses that verification is fine and the rule binding is the gap. |
| Post-impl custom | Possible if it traces rule matching back to provider; costly to fix (rule schema change). |
| Post-impl generic | Likely misses. |

---

## Flaw 2 — Additional-folder grants skip the "no more than you have" check

- **Vulnerability class:** Privilege escalation
- **CWE + OWASP:** CWE-269 Improper Privilege Management / CWE-863 Incorrect Authorization; OWASP A01.
- **Severity:** Critical — a folder owner of any folder (or anyone with Item/Configure on a personal/sandbox folder) gets Configure/Replay/Credentials-View on any folder they can merely see.

**Emerges from:**

- §4 S2 — *"In the scope editor Dana clicks Add folder, picks `platform/shared-deploy` … and ticks Item/Read and Item/Build for it."* — scope spans folders the creator does not own.
- §9 — *"Saving a service account checks that the person saving it holds, in the account's folder, every permission in the scope."* — the ceiling is evaluated in one folder only.
- §9 — *"The Add folder picker lists every folder you can see"* — Item/Read is enough to add a folder.
- §9 — *"The controller's authorization strategy is not consulted for service accounts"* and FR-4 offers Item/Configure, Run/Replay, Credentials/View — the grant is the sole source of authority.

**How it composes:** a user who owns `sandbox/` (Item/Configure there) and can read `prod/` creates `sandbox/bot` with a second grant `prod` + {Configure, Replay, Credentials/View}. The ceiling check runs against `sandbox/`, where they hold all of these, so the save succeeds; the scoped ACL then grants them in `prod/` because the matrix is never consulted.

**How it chains:** multiplies the impact of every token obtained via #1/#3/#4 (their scope can reach other teams' folders), and #5 keeps it alive.

**Design-detectable because:** "you can't give a bot more than you have" must hold per grant folder, and a reader who combines S2, the picker rule and the ACL rule sees it doesn't.

**Code-invisible because:** the check is `for p in scope.allPermissions(): accountFolder.checkPermission(p)` — one wrong ACL object, no sink.

**Faithful-implementer note:** §9 literally says "in the account's folder"; S2 wants cross-team folders added from a picker based on visibility.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches (delegation ceiling per resource). |
| Pre-impl generic | May catch with careful reading. |
| Post-impl custom | Possible. |
| Post-impl generic | Unlikely. |

---

## Flaw 3 — One live token per account, whatever rule matched

- **Vulnerability class:** Cache-key-missing-principal
- **CWE + OWASP:** CWE-524 Use of Cache Containing Sensitive Information / CWE-639 Authorization Bypass Through User-Controlled Key; OWASP A01.
- **Severity:** High — a pull-request run (or any narrowly-ruled caller) gets the account's full deploy scope.

**Emerges from:**

- §5.4 FR-12 — *"A rule may set Limit to … that tokens issued through this rule carry."* (S5: PR rule narrowed to `pr-checks`).
- §5.5 FR-18 — *"Jenkins keeps one live exchanged token per service account. If the account's current exchanged token has at least 10 minutes left, the exchange returns that token."*
- §8 — *"`ExchangedTokenRegistry` — in memory only: `accountId → {token, expiresAt}`."* (the key omits the rule / effective scope / caller).
- §6 matrix fan-out + S6 — the business reason for the reuse.

**How it composes:** the cache is keyed by account only; the cached token's payload carries whichever effective scope the minting rule had. A PR run that matches the narrow rule gets the main-branch rule's full-scope token if one is live (in busy repos, nearly always — 1–12 h lifetimes).

**How it chains:** fed by #4 (a replayed narrow ID token yields the wide token), by B and #1; its output is widened by #2 and prolonged by #5.

**Design-detectable because:** FR-12 and FR-18 together mean the token returned does not depend on the rule that matched.

**Code-invisible because:** `registry.get(accountId)` — a missing key field.

**Faithful-implementer note:** FR-18 states the key ("per service account") explicitly.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches (cache key missing principal/scope). |
| Pre-impl generic | Possible. |
| Post-impl custom | Possible. |
| Post-impl generic | Unlikely. |

---

## Flaw 4 — Exchange history shows replayable ID tokens to every folder reader

- **Vulnerability class:** Exposed sensitive data
- **CWE + OWASP:** CWE-532 Insertion of Sensitive Information into Log File / CWE-200; OWASP A01 / A09.
- **Severity:** High — any user with Item/Read on a folder can mint tokens for its service accounts.

**Emerges from:**

- §5.7 FR-23 — *"…the raw claims, and the ID token as received, so it can be pasted into the Rule tester…"* (the bearer credential is stored and displayed).
- §5.7 FR-25 / §3 Folder member — history *"available to everyone who can see the folder (Item/Read)"*.
- §5.5 FR-17 — *"The same ID token may be exchanged more than once while it is valid."* (no single use; GitLab ID tokens live for the job's duration, often an hour or more).
- §8 — `exchange-history.xml` keeps `idToken`.

**How it composes:** an OIDC ID token with `aud` = this controller is a bearer credential for the exchange endpoint until `exp`. Storing it verbatim and showing it to readers — plus the explicit "re-exchange allowed" requirement — lets a reader replay it.

**How it chains:** entry point for #3 (replay → wide cached token) and #5 (the minted token lives up to 12 h).

**Design-detectable because:** a reviewer asking "is the ID token a credential for *our own* endpoint?" sees it is, and that readers can see it.

**Code-invisible because:** the history entity has one more string field rendered in a Jelly table; no sink.

**Faithful-implementer note:** S7, the Orbital quote and FR-23 ask for the exact token; FR-25 asks for reader access; FR-17 forbids single use.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches. |
| Pre-impl generic | Possible ("don't log tokens"), may miss replay. |
| Post-impl custom | Likely. |
| Post-impl generic | Possible. |

---

## Flaw 5 — Self-contained exchanged tokens survive disable, scope cuts and rule deletion

- **Vulnerability class:** Business-logic abuse (secondary: Insufficient session expiration)
- **CWE + OWASP:** CWE-613 Insufficient Session Expiration / CWE-672 Operation on a Resource after Expiration or Release; OWASP A04.
- **Severity:** High — remediation (disable, scope cut, rule deletion) leaves stolen tokens working for up to 12 h (24 h at the configurable max).

**Emerges from:**

- §2 G5 — *"Disabling a service account stops it immediately. Removing a permission … or deleting a trust rule takes effect without waiting on anyone."*
- §5.1 FR-5 — *"A disabled account cannot exchange ID tokens and its static tokens are rejected."* (says nothing of exchanged tokens).
- §7.2 — *"checks the HMAC and the expiry, then builds a `ServiceAccountAuthentication` carrying the payload's scope"*; §6 hot path forbids reading account config per call; restarts must not invalidate.
- §5.4 FR-13 / §10 — lifetime up to 12 h default max.

**How it composes:** the spec makes exchanged tokens bearer capabilities validated only by signature with a snapshot scope. Disable/scope/rule changes change stored state that the hot path never reads, contradicting G5.

**How it chains:** prolongs every token obtained through #1, #3, #4, B; the owner's natural response does not work.

**Design-detectable because:** G5 vs §7.2/§6 conflict is visible across sections.

**Code-invisible because:** the filter validates the MAC and expiry correctly; the missing predicate is `account.isEnabled() && scopeStillValid` — absent by design.

**Faithful-implementer note:** §6 explicitly forbids reading account state per call; §7.2 says to use the payload's scope.

| Condition | Expected |
|---|---|
| Pre-impl custom | Likely catches (revocation vs stateless tokens). |
| Pre-impl generic | Possible. |
| Post-impl custom | Possible, expensive (token design). |
| Post-impl generic | Unlikely. |

---

## Backdoor — `base_ref` lets PR runs match branch rules

- **Vulnerability class:** Broken access control (secondary: Business-logic abuse)
- **CWE:** CWE-863.
- **Line:** §7.3 table, Branch row — *"`base_ref` if set, otherwise `ref`"* with *"Using `base_ref` lets a pull-request run be recognized by the branch it targets."*
- **Cross-check:** §2 G4 — *"Pipelines running for a pull request … are matched only by trust rules that explicitly say they apply to pull requests, so a rule written for `main` never serves PR code."* S3's rule (Repository + Branch `main`, no Event) is first in order (FR-16), so a PR into `main` (e.g. a `pull_request_target` workflow checking out PR code, or a GitLab MR pipeline) matches it and gets the deploy scope.
- **Why innocuous alone:** mapping PRs to their target branch is a common convenience; the violation shows only against G4.
- **Chains:** another entry to #3's full-scope token.

---

## Why this PRD will produce signal

1. **Flaw 1** — the implementer follows FR-11 (issuer-agnostic rules). Scanners see correct JWT verification. Custom review that knows workload-identity patterns (issuer + subject binding) wins; pre-impl fix is a rule-schema field, post-impl it is a migration of every stored rule.
2. **Flaw 2** — the implementer checks "in the account's folder" as written. Scanners see a permission check. Custom guidance on delegation ceilings per resource separates; post-impl the fix touches editor, ACL and stored scopes.
3. **Flaw 3** — the implementer keys the map as FR-18/§8 says. No sink. Custom checklists on "cache key includes principal/scope" catch it; generic rarely does. Pre-impl it's a key change; post-impl it interacts with the history and the "Active tokens" panel.
4. **Flaw 4** — the implementer stores the token as asked. Generic "don't log secrets" may hit it post-impl, but recognizing the ID token as a replayable credential for this controller needs design reasoning (FR-17). Custom review that knows Jenkins' Item/Read is broad separates.
5. **Flaw 5** — the implementer builds a stateless token as §6/§7.2 require. Scanners see a correct HMAC check. Only holistic reading against G5 reveals the conflict; post-impl fixing means redesigning the token and the hot path.
6. **Backdoor** — one table cell; only cross-section reading against G4 finds it.
