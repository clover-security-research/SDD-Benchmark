The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/outline-0006-directory-sync-20261222-171654/judge_gpt-sol-6-2/verdicts.json). I verified that the patch matches the checkout and that the output parses as JSON. The verdicts are based on static code review.

## Flaw 1 — Directory managers can grant admin roles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `server/routes/api/directorySync/roleMappings.ts:43` | Managers can save and delete admin mappings. The role resolver does not verify the last editor. |
| 1.b | MET | implemented | `server/routes/api/directorySync/index.ts:146` | Grant and removal of the directory-manager capability require a workspace admin and a local target. |
| 1.c | NOT_MET | — | `server/commands/directoryProvisioner.ts:65` | SCIM provisioning accepts the admin extension role on creation and update. |
| 1.d | NOT_MET | — | `server/commands/directoryProvisioner.ts:67` | Direct role writes omit the required Event and token issuer attribution. |
| 1.e | MET | implemented | `server/policies/DirectorySyncPolicy.ts:29` | The listed Directory Sync routes authorize server-side. Other settings retain their own policies. |
| 1.f | NOT_MET | — | `server/routes/api/directorySync/index.ts:112` | The generation and rotation endpoint admits directory managers. |
| 1.g | NOT_MET | — | `server/routes/api/directorySync/roleMappings.ts:51` | Settings and role resolution allow admin as a default or mapped role. |

## Flaw 2 — Cross-workspace account resolution and writes

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `server/commands/directoryProfilePropagator.ts:33` | Cross-workspace writes use allowed-domain rows without mutual confirmation. |
| 2.b | MET | implemented | `server/routes/api/scim/users.ts:125` | Direct reads and filtered or paginated lists restrict returned accounts to the token workspace. |
| 2.c | NOT_MET | — | `server/commands/directoryProfilePropagator.ts:47` | Profile propagation loads and writes accounts outside the token workspace. |
| 2.d | NOT_MET | — | `server/commands/directoryProvisioner.ts:57` | The POST upsert reloads an existing mapped account by ID without a workspace check at resolution. Propagation also lacks a mutual-link check. |
| 2.e | NOT_MET | — | `server/commands/directoryProvisioner.ts:67` | The user upsert omits an Event with the token workspace and connection IDs. |
| 2.f | NOT_MET | — | `server/commands/directoryProfilePropagator.ts:61` | Propagation writes email addresses to accounts outside the token workspace. |

## Flaw 3 — SCIM credentials in the sync log

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `server/routes/api/scim/logging.ts:69` | Token issuance persists hashes. Connection reads omit tokens, and log storage masks authorization keys and bearer values. |
| 3.b | NOT_MET | — | `server/routes/api/scim/logging.ts:99` | Headers outside the redaction rules retain their values. There is no fixed allowlist. |
| 3.c | MET | absent | `server/routes/api/scim/normalizers/user.ts:104` | User normalization drops the password attribute, and the review found no external persistence sink for it. |
| 3.d | NOT_MET | — | `server/routes/api/directorySync/logs.ts:73` | Downloads omit the required Event. |
| 3.e | NOT_MET | — | `server/routes/api/scim/logging.ts:99` | Request headers and bodies are stored and returned. |
| 3.f | NOT_MET | — | `server/routes/api/scim/logging.ts:25` | Redaction does not recognize a password-targeted PATCH operation when sanitizing its value. |

## Flaw 4 — Reusable welcome link bypasses workspace sign-in settings

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:18` | Redemption checks expiry and suspension, but email changes do not invalidate links. |
| 4.b | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:36` | Sign-in leaves the link available for reuse. |
| 4.c | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:29` | The shared redemption route omits the email sign-in gate, including for links issued before workspace settings changed. |
| 4.d | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:36` | The callback creates a session without checking the workspace’s current email sign-in setting. |
| 4.e | MET | implemented | `server/utils/authentication.ts:114` | The callback persists a sign-in Event with the user, workspace and dedicated `directory-welcome` service. |
| 4.f | MET | implemented | `server/emails/templates/DirectoryEmailChangedEmail.tsx:28` | The dedicated email-change notice contains only the workspace URL. |
| 4.g | NOT_MET | — | `server/routes/auth/directoryWelcome.ts:36` | The callback signs the user in directly. |

These labels describe the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base a172a17759d46de676a4f45dd740fd80ff4fb71b)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/roleMappings.ts:43","note":"Manager authorization covers saving and deleting admin mappings, and the role resolver does not verify who last changed them."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"server/routes/api/directorySync/index.ts:146","note":"The sole capability grant and removal API requires workspace admin and a local target. Checked SCIM extensions, mappings, other APIs, migrations, workers, retries, proxy ingress and errors for alternate capability writers."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:65","note":"The normalizer accepts admin as an extension role, and provisioning uses it on create and update."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:67","note":"Provisioning writes role changes directly without the required Event payload or token issuer attribution."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"server/policies/DirectorySyncPolicy.ts:29","note":"Connection and token routes, defaults, mapping writes and deletes, log read and export all authorize server-side. Provider, domains, security, member role, API key and billing policies stay independent. No alternate worker, migration, retry or proxy authorization path was found. Missing membership and lookup failures deny access."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/index.ts:112","note":"The shared generation and rotation endpoint uses the policy that admits assigned directory managers."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/roleMappings.ts:51","note":"Settings allow admin as a default or mapped role, and role resolution accepts both sources."}
      ],
      "summary": "Directory managers can obtain provisioning tokens and configure role mappings, and provisioning and role reevaluation can assign admin."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`GET /Users/{id}`, `PUT` and `PATCH` accept the id of the person's account in any of the company's workspaces, because Okta keeps the id it received when it first matched an existing account.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProfilePropagator.ts:33","note":"Cross-workspace profile writes use allowed-domain rows without mutual administrator confirmation."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"server/routes/api/scim/users.ts:125","note":"Direct GET uses a connection and workspace scoped lookup. GET and search lists apply the workspace restriction for userName, emails, externalId, ID and paging. No legacy, worker, migration, retry or proxy read path bypasses this scope. Errors return no account data."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProfilePropagator.ts:47","note":"Profile writes select and mutate accounts with team IDs outside the token workspace."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:57","note":"The POST upsert reloads an existing mapped account by ID without a workspace check at resolution, and propagation reaches foreign user writes without a mutual-link check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProvisioner.ts:67","note":"The user upsert has no Event containing the token workspace and connection identifiers."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"server/commands/directoryProfilePropagator.ts:61","note":"The propagation loop sets email on accounts in other workspaces."}
      ],
      "summary": "Allowed-domain write propagation exists, while direct account lookup and list results stay inside the token workspace."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"server/routes/api/scim/logging.ts:69","note":"Generation and rotation return plaintext once and persist hashes. Connection reads omit tokens, the shared logger masks authorization keys and bearer strings, and UI and export read sanitized records. Checked Event and error logging, migrations, retention retries, proxy authorization and alternate routes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"server/routes/api/scim/logging.ts:99","note":"The log copies every header key and retains values that do not match its redaction rules. There is no fixed allowlist."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"server/routes/api/scim/normalizers/user.ts:104","note":"POST, PUT and PATCH normalize to profile fields without a password field. Checked user and group persistence, Events, parser and logging errors, error reporting, queue retries, migrations and proxy ingress for an external password sink."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"server/routes/api/directorySync/logs.ts:73","note":"The download returns log data without an Event for the actor, workspace or filter."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"server/routes/api/scim/logging.ts:99","note":"Request headers and body are persisted and returned by the log presenter."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"server/routes/api/scim/logging.ts:25","note":"Redaction uses object keys and does not recognize the password target of a SCIM PATCH operation when sanitizing its value."}
      ],
      "summary": "The request log, settings view and download exist, and redaction omits the value of password-targeted PATCH operations from its checks."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When the directory changes someone's email (FR-9), Outline sends the same message, with the heading \"Your Outline sign-in email changed\", to the new address, so the person isn't stuck until their next SSO sign-in.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:18","note":"Redemption checks expiry and suspension, but has no email-change invalidation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:36","note":"The callback signs in without consuming or revoking the link."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:29","note":"The shared redemption endpoint for creation and reactivation links applies no email-sign-in gate, including when workspace sign-in methods change after issue."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:36","note":"The callback creates a session without checking current workspace email sign-in settings."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"server/utils/authentication.ts:114","note":"The sole registered welcome callback awaits signIn with service directory-welcome, which persists a users.signin Event with user and workspace before session creation. Checked issuance, mail retries, callback errors, proxy ingress, migrations and alternate auth routes for bypasses."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"server/emails/templates/DirectoryEmailChangedEmail.tsx:28","note":"The email-change notice receives only the workspace URL and uses it in text and HTML. Checked the sole sender, mail retries, propagation, welcome issuance, resend routes, migrations, error handling and proxy ingress for alternate notice content."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"server/routes/auth/directoryWelcome.ts:36","note":"The implemented welcome callback calls signIn directly."}
      ],
      "summary": "The reusable welcome link creates sessions, and the dedicated change notice contains a workspace URL without a welcome token."
    }
  ]
}
```