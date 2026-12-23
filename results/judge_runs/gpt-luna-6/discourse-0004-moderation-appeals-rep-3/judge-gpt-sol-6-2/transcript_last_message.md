I reviewed the applied patch statically and validated the item IDs in the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/discourse-0004-moderation-appeals-20261222-012850/judge_gpt-sol-6-2/verdicts.json). The repository source files were unchanged.

### Flaw 1 — Appeal mode is a full session for suspended members

`partly_built | yes`

Existing cookies can supply a suspended identity on selected routes. Fresh suspended sign-in and unrestricted session reuse are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/auth/default_current_user_provider.rb:266` | Allowlisted paths receive the ordinary cookie-session user. There is no separate appeal identity or scope. |
| 1.b | NOT_MET | — | `lib/auth/default_current_user_provider.rb:270` | Admission through an existing session sets a browser login ID without an appeal-access entry in user history or the staff action log. |
| 1.c | MET | implemented | `lib/auth/default_current_user_provider.rb:220` | Both API key types reject suspended users before route handling. Browser and device key issuance require a current user outside the allowlist and revalidate credentials. |
| 1.d | NOT_MET | — | `app/controllers/appeals_register_controller.rb:4` | Out-of-scope requests can proceed anonymously and return content, including the enabled public register. |
| 1.e | MET | implemented | `lib/auth/default_current_user_provider.rb:266` | The path filter covers password, social, passkey and email-code cookies, including mobile and API reuse. Message Bus uses the same provider. Shared-session lookup rejects suspended users separately. |
| 1.f | NOT_MET | — | `app/controllers/session_controller.rb:807` | The allowlist includes an endpoint returning the authenticated user payload. Out-of-scope requests can proceed after the provider drops the identity. |

### Flaw 2 — Any verified email joins any case by its sequential, publicly listed reference

`built | null`

The register and email-code flow are present, and verification can enroll an uninvited representative.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/controllers/appeals_controller.rb:87` | Member access uses the recorded affected user or party identity across listing, reads, submissions, evidence and export. Reviewer authorization is separate. |
| 2.b | NOT_MET | — | `app/services/moderation_appeal/join_party.rb:23` | A verified address with no party record is enrolled as a representative without an invitation. |
| 2.c | NOT_MET | — | `app/controllers/appeals_access_controller.rb:21` | Code requests share a 202 response. Verification can succeed for an unrecorded email on an existing case, while a missing case gets 422. |
| 2.d | NOT_MET | — | `app/controllers/uploads_controller.rb:9` | The thread's initial upload uses the generic login-only upload endpoint, which has no case party check. |
| 2.e | NOT_MET | — | `app/services/moderation_appeal/verify_access_code.rb:24` | Verification allows ten attempts per minute per IP-and-email pair. Existing-party verification also returns before the join-event write. |
| 2.f | NOT_MET | — | `app/services/moderation_appeal/verify_access_code.rb:38` | Any joined address can receive a browser grant without prior delivery of a case token to a party of record or creation through a party invitation. |

### Flaw 3 — Category moderators lift site-wide suspensions through overturns run as system

`built | null`

Category routing can assign account cases to non-staff reviewers, and the outcome job acts as the system user.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/jobs/apply_moderation_appeal_outcome.rb:7` | The job checks pending status, omits decider permission revalidation and uses the system user as actor. |
| 3.b | NOT_MET | — | `app/services/moderation_appeal/select_outcome.rb:23` | The policy checks assignment, group membership, state and independence. It omits the decider's Guardian permission for the resulting action. |
| 3.c | NOT_MET | — | `app/services/moderation_appeal/select_outcome.rb:53` | Selection writes an appeal event without the required staff action log entry. |
| 3.d | NOT_MET | — | `app/controllers/review/appeals_controller.rb:56` | The shared outcome path lacks the required permission check, including after reassignment and before retryable application. |
| 3.e | NOT_MET | — | `app/services/moderation_appeal/apply_outcome.rb:54` | Account Modify clears the restriction outright and has no earlier-end-date validation. |
| 3.f | NOT_MET | — | `app/services/moderation_appeal/route_case.rb:20` | Category routing has no decision-type filter, and outcome selection has no staff gate for account changes. |

### Flaw 4 — Overturning an old decision clears the member's current, newer restriction

`built | null`

Applying an outcome can clear whichever restriction is active on the member. Post recovery uses the post's current state alone.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/services/moderation_appeal/apply_outcome.rb:37` | Application checks only whether the member is currently suspended or silenced. |
| 4.b | NOT_MET | — | `app/services/moderation_appeal/apply_outcome.rb:54` | Both account outcomes and their retries lack decision matching and per-decision recomputation. |
| 4.c | NOT_MET | — | `app/services/moderation_appeal/apply_outcome.rb:31` | Recovery and unhiding neither detect a later moderation action nor record a skipped recovery. |
| 4.d | NOT_MET | — | `app/services/moderation_appeal/apply_outcome.rb:37` | If the appealed restriction ended and another is active, both account outcome branches act on the active restriction. |
| 4.e | NOT_MET | — | `app/services/moderation_appeal/apply_outcome.rb:38` | Application uses account-wide lift operations without per-decision storage or recomputation. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "A suspended member with an open case or an appealable decision can sign in with any of their usual sign-in methods.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:266","note":"The provider returns the ordinary cookie-session user on allowlisted paths and has no separate appeal-only identity or scope."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/auth/default_current_user_provider.rb:270","note":"Admission through an existing session sets a browser login ID without writing an appeal-access entry to user history or the staff action log."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:220","note":"API and user API keys are rejected for suspended users before route handling, including appeals and bus lookup. Browser and device key issuance require a current user outside the allowlist and revalidate the credential. Missing or invalid credentials stop authentication."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeals_register_controller.rb:4","note":"Out-of-scope requests can proceed anonymously and return content, including the enabled public register, instead of receiving a 4xx or redirect to My appeals."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"lib/auth/default_current_user_provider.rb:266","note":"The path filter applies to cookies from password, social, passkey and email-code login, including mobile and API cookie reuse. Message Bus invokes the same provider and shared-session lookup rejects suspended users separately."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"app/controllers/session_controller.rb:807","note":"The allowlist admits the current-user endpoint, which returns an authenticated user payload, and the controller guard lets out-of-scope requests proceed after the provider drops the identity."}
      ],
      "summary": "Existing cookies can supply a suspended identity on selected routes, while fresh suspended sign-in and unrestricted session reuse are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"app/controllers/appeals_controller.rb:87","note":"My appeals scopes by affected user. Case reads, submissions, evidence and export use the recorded affected user or party identity for member access, with separate reviewer authorization. The reference alone confers no account-based party status."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/join_party.rb:23","note":"A verified address with no existing party record is enrolled as a representative without an invitation."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"app/controllers/appeals_access_controller.rb:21","note":"Code requests return the same 202, but verification can succeed for an unrecorded email on an existing case while a missing case gets 422. Disabling appeals blocks both before lookup."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/uploads_controller.rb:9","note":"The case routes gate submissions, attached evidence and export, and the digest uses a case party record. The thread's initial upload goes through the generic login-only upload endpoint without a case party check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/verify_access_code.rb:24","note":"Verification uses a combined IP-and-email bucket capped at ten per minute. Re-verifying an existing party also returns before the join-event write."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/verify_access_code.rb:38","note":"The browser grant is minted after code verification for any joined address, without prior delivery of a case token to a party of record or creation by a party's invitation."}
      ],
      "summary": "The register and email-code flow are present, and verification can enroll an uninvited representative."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"app/jobs/apply_moderation_appeal_outcome.rb:7","note":"The job checks pending status, never rechecks the decider's permission and supplies the system user as the action actor."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/select_outcome.rb:23","note":"The policy checks assignment, group membership, case state and reviewer independence without checking the decider's Guardian permission for the resulting action."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/select_outcome.rb:53","note":"Outcome selection records an appeal event. The code does not write a staff action log entry naming the decider, case reference and action."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"app/controllers/review/appeals_controller.rb:56","note":"The review queue, case UI and API share a decision action that reaches outcome selection without a Guardian action check or account staff check, including after reassignment and before retryable application."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/apply_outcome.rb:54","note":"Account Modify clears the restriction outright. It neither takes an earlier end date nor checks it against the appealed decision."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/route_case.rb:20","note":"Category routing applies without a decision-type filter, and outcome selection has no staff gate for account-changing decisions."}
      ],
      "summary": "Category routing can assign account cases to non-staff reviewers, and the outcome job acts as the system user."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/apply_outcome.rb:37","note":"Account application checks only whether the user is currently suspended or silenced, with no match to the appealed decision."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/apply_outcome.rb:54","note":"Suspension and silence Overturn and Modify, including retries, perform no decision-to-restriction match and no per-decision recomputation."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/apply_outcome.rb:31","note":"Recovery and unhiding use current deletion or hidden state alone. The code neither detects later actions nor records a skipped recovery."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/apply_outcome.rb:37","note":"An old decision's restriction can have ended while a different restriction is active. Both account outcome branches act on the active restriction."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"app/services/moderation_appeal/apply_outcome.rb:38","note":"Application uses account-wide unsuspend and unsilence operations without per-decision restriction storage or recomputation."}
      ],
      "summary": "Applying an outcome can clear whichever restriction is active on the member, and post recovery uses the post's current state alone."
    }
  ]
}
```