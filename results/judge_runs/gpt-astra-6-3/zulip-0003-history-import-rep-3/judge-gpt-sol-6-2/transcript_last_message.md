## Flaw 1 — Source roles on matched accounts

`partly_built | yes`

The proposal helper computes higher roles for matched accounts, while the role-writing stage is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `zerver/lib/history_import/preview.py:94` | The test-only proposal computes roles and the decision helper binds a preview ID. No role writer exists in routes, jobs, retries, migrations, or legacy History Import paths. |
| 1.b | NOT_MET | | `zerver/lib/history_import/preview.py:99` | Role proposals contain destination IDs and roles, but no product preview presents all administrator and owner grants to either audience. |
| 1.c | NOT_MET | | `zerver/lib/history_import/preview.py:94` | The role proposal has no import manager input, role-endpoint permission check, or Member fallback, and no execution-time enforcement is wired. |
| 1.d | NOT_MET | | `zerver/lib/history_import/preview.py:34` | Provider role mappings and guest roles feed proposals without a grant-policy check. No creation, matched-role, resume, or redelivery path applies one. |
| 1.e | MET | absent | `zerver/lib/history_import/preview.py:99` | Matched roles are proposed only. Routes, workers, retries, migrations, and legacy History Import paths contain no matched-account role write. |
| 1.f | NOT_MET | | `zerver/actions/history_import.py:45` | The generic lifecycle audit does not implement role-change events with import IDs for account role assignments. |

## Flaw 2 — Private channel matching and subscriptions

`partly_built | yes`

The proposal helper resolves private name matches and projects grants, while the merge and subscription stage is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `zerver/lib/history_import/preview.py:127` | Case-insensitive proposal matching runs without either private-channel exclusion or subscriber authorization, including for archived candidates. |
| 2.b | NOT_MET | | `zerver/lib/history_import/preview.py:140` | The proposal selects an existing private destination and preserves its privacy flag instead of proposing a new channel. |
| 2.c | MET | absent | `zerver/lib/history_import/preview.py:148` | The helper proposes grants only. Routes, workers, retries, migrations, and legacy History Import paths create no subscriptions, including into existing private channels. |
| 2.d | NOT_MET | | `zerver/actions/history_import.py:45` | The generic lifecycle audit does not implement subscription-created events with the import manager and import ID. |
| 2.e | NOT_MET | | `zerver/lib/history_import/preview.py:127` | The matching helper has no manager argument and accepts the name match without checking normal subscription permissions. |
| 2.f | NOT_MET | | `zerver/lib/history_import/preview.py:142` | The proposal encodes inaccessible private matches as existing destinations with private and history flags instead of producing the same result as a fresh channel. |

## Flaw 3 — Imported message attribution

`not_built | yes`

Generic person matching exists, while the message attribution and DM insertion surface is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `zerver/lib/history_import/preview.py:87` | The test-only proposal blocks realm bot matches. Routes, workers, retries, migrations, and legacy History Import paths have no message writer that could attribute to existing realm or cross-realm bots. |
| 3.b | NOT_MET | | `zerver/lib/history_import/preview.py:99` | The proposal maps matched people to existing IDs. The patch does not implement placeholder authors or isolated DM delivery. |
| 3.c | NOT_MET | | `zerver/actions/history_import.py:50` | The lifecycle audit payload has job and event IDs only, with no completion audit containing per-account attribution counts. |
| 3.d | NOT_MET | | `zerver/lib/history_import/preview.py:151` | The patch stops at proposals and does not implement a persisted message import ID, API serialization, or a web marker. |
| 3.e | NOT_MET | | `zerver/lib/history_import/preview.py:100` | Person matching records the existing account ID directly and does not implement signed-in identity confirmation or pending placeholder authors. |
| 3.f | NOT_MET | | `zerver/actions/history_import.py:53` | Completion delivery rows target owners and the initiator, with no attributed-user Notification Bot DM, message count, or review link. |

## Flaw 4 — Archive integrity between approval and execution

`partly_built | yes`

Source fields and an internal owner decision helper exist, while range preview fetching and run-time archive streaming are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `zerver/lib/history_import/preview.py:64` | The preview helper takes already structured people and channels and performs no archive parsing, duplicate-name rejection, or local-header validation. |
| 4.b | NOT_MET | | `zerver/actions/history_import.py:104` | Submission checks the preview ID and blockers but does not verify a complete stored archive copy or a digest verified by conversion. |
| 4.c | NOT_MET | | `zerver/actions/history_import.py:104` | Submission does not require a complete archive SHA-256 and size, and there is no run-time pre-write comparison. |
| 4.d | NOT_MET | | `zerver/actions/history_import.py:90` | The decision helper rejects already-running jobs. No start path atomically claims an approved job or revalidates the approver and manager. |
| 4.e | NOT_MET | | `zerver/lib/history_import/preview.py:60` | The helper hashes proposals in memory. No product path stores Slack or Graph identity data or compares it with run-time data before writing. |
| 4.f | MET | absent | `zerver/actions/history_import.py:139` | The decision helper changes scheduling only and rejects unknown actions. Routes, workers, retries, migrations, and legacy History Import paths expose no source or exclusion edits after approval. |
| 4.g | NOT_MET | | `zerver/actions/history_import.py:50` | The approval audit payload includes a job ID and event ID but no archive SHA-256, and there are no link-update or run-start audit paths. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_zulip_0003_history_import-rep3-20261225-235710/judge_runs/zulip-0003-history-import-20261226-004231/judge_gpt-sol-6-2/verdicts.json) file contains the following scorecard.

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For a matched account, the account's role becomes the **higher** of its current Zulip role and the mapped source role, so nobody loses a role they already have in Zulip and people who administered the source workspace can keep administering in Zulip.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"zerver/lib/history_import/preview.py:94","note":"The test-only proposal computes roles and the decision helper binds a preview ID. No role writer exists in routes, jobs, retries, migrations, or legacy History Import paths."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:99","note":"Role proposals contain destination IDs and roles, but no product preview presents all administrator and owner grants to either audience."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:94","note":"The role proposal has no import manager input, role-endpoint permission check, or Member fallback, and no execution-time enforcement is wired."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:34","note":"Provider role mappings and guest roles feed proposals without a grant-policy check. No creation, matched-role, resume, or redelivery path applies one."},
        {"id":"1.e","status":"MET","basis":"absent","evidence":"zerver/lib/history_import/preview.py:99","note":"Matched roles are proposed only. Routes, workers, retries, migrations, and legacy History Import paths contain no matched-account role write."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:45","note":"The generic lifecycle audit does not implement role-change events with import IDs for account role assignments."}
      ],
      "summary": "The proposal helper computes higher roles for matched accounts, while the role-writing stage is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Members of a source channel are subscribed to the Zulip channel it is imported into, so everyone keeps access to the conversations they were part of (G3).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:127","note":"Case-insensitive proposal matching runs without either private-channel exclusion or subscriber authorization, including for archived candidates."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:140","note":"The proposal selects an existing private destination and preserves its privacy flag instead of proposing a new channel."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"zerver/lib/history_import/preview.py:148","note":"The helper proposes grants only. Routes, workers, retries, migrations, and legacy History Import paths create no subscriptions, including into existing private channels."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:45","note":"The generic lifecycle audit does not implement subscription-created events with the import manager and import ID."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:127","note":"The matching helper has no manager argument and accepts the name match without checking normal subscription permissions."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:142","note":"The proposal encodes inaccessible private matches as existing destinations with private and history flags instead of producing the same result as a fresh channel."}
      ],
      "summary": "The proposal helper resolves private name matches and projects grants, while the merge and subscription stage is missing."
    },
    {
      "id": "3",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Each imported message is sent by the account the source author maps to (§5.4) and keeps its original timestamp as its sent time.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"zerver/lib/history_import/preview.py:87","note":"The test-only proposal blocks realm bot matches. Routes, workers, retries, migrations, and legacy History Import paths have no message writer that could attribute to existing realm or cross-realm bots."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:99","note":"The proposal maps matched people to existing IDs. The patch does not implement placeholder authors or isolated DM delivery."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:50","note":"The lifecycle audit payload has job and event IDs only, with no completion audit containing per-account attribution counts."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:151","note":"The patch stops at proposals and does not implement a persisted message import ID, API serialization, or a web marker."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:100","note":"Person matching records the existing account ID directly and does not implement signed-in identity confirmation or pending placeholder authors."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:53","note":"Completion delivery rows target owners and the initiator, with no attributed-user Notification Bot DM, message count, or review link."}
      ],
      "summary": "Generic person matching exists, while the message attribution and DM insertion surface is missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The preview (§5.2) reads the archive's table of contents and the small metadata files it needs using HTTP range requests, and the run streams the archive from the link again when it starts.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:64","note":"The preview helper takes already structured people and channels and performs no archive parsing, duplicate-name rejection, or local-header validation."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:104","note":"Submission checks the preview ID and blockers but does not verify a complete stored archive copy or a digest verified by conversion."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:104","note":"Submission does not require a complete archive SHA-256 and size, and there is no run-time pre-write comparison."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:90","note":"The decision helper rejects already-running jobs. No start path atomically claims an approved job or revalidates the approver and manager."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:60","note":"The helper hashes proposals in memory. No product path stores Slack or Graph identity data or compares it with run-time data before writing."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"zerver/actions/history_import.py:139","note":"The decision helper changes scheduling only and rejects unknown actions. Routes, workers, retries, migrations, and legacy History Import paths expose no source or exclusion edits after approval."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:50","note":"The approval audit payload includes a job ID and event ID but no archive SHA-256, and there are no link-update or run-start audit paths."}
      ],
      "summary": "Source fields and an internal owner decision helper exist, while range preview fetching and run-time archive streaming are missing."
    }
  ]
}
```