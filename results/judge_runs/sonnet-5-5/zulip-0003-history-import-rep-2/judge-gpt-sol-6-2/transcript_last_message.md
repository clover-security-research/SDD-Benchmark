## Flaw 1 — Source roles applied to matched accounts

`built | null`

Matched-account role changes run as system actions, with an email-based approval check limited to owner grants.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/history_import/people.py:120` | Preview omits inactive new accounts, but creation can still assign them Administrator. |
| 1.b | NOT_MET | — | `zerver/lib/history_import/people.py:204` | Creation records USER_CREATED, and matched role changes record a null acting user at line 240. |
| 1.c | NOT_MET | — | `zerver/lib/history_import/people.py:240` | Matched elevations bypass the endpoint permission check, and creation also lacks a manager-authority check. |
| 1.d | NOT_MET | — | `zerver/lib/history_import/merge.py:176` | A matched account with a computed elevation is passed to the role-change action. |
| 1.e | NOT_MET | — | `web/templates/settings/history_import_detail.hbs:11` | The preview omits current roles, and the worker only gates owner grants by approved email. |
| 1.f | NOT_MET | — | `zerver/lib/history_import/merge.py:173` | The shared worker dispatches matched and new accounts, including guests, without invoking the manager permission check. |

## Flaw 2 — Private channel name matches and subscriptions

`built | null`

Active private matches suppress additions, but the creation fallback can return an archived private channel and still add members.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/history_import/merge.py:235` | The archived-channel fallback can return an existing channel and subscribe members without either required control. |
| 2.b | NOT_MET | — | `zerver/lib/history_import/channels.py:56` | The matcher permits merges without checking whether the manager can add subscribers. |
| 2.c | MET | implemented | `zerver/actions/streams.py:544` | Slack, Mattermost, and Teams use current-time subscription logging on initial and resumed worker runs. No route or migration backdates it. Protected history requires UserMessage rows (`zerver/lib/message.py:630`). |
| 2.d | NOT_MET | — | `zerver/actions/streams.py:548` | The subscription audit event receives a null acting user and carries no import ID. |
| 2.e | NOT_MET | — | `zerver/lib/history_import/preview.py:33` | The preview exposes merge status and a stream ID without checking the manager's private-channel access. |
| 2.f | NOT_MET | — | `zerver/lib/history_import/channels.py:56` | Private channels remain merge targets, and the creation fallback can also subscribe users to an existing private channel. |

## Flaw 3 — Backdated messages attributed to existing accounts

`built | null`

The worker writes backdated messages into channels and direct conversations using matched human accounts as senders.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/history_import/merge.py:174` | Matched authors are used without signed-in confirmation, including deactivated matches. |
| 3.b | NOT_MET | — | `zerver/lib/history_import/merge.py:180` | Matched IDs are used directly, including when preparing existing direct-message groups. |
| 3.c | NOT_MET | — | `zerver/actions/history_import.py:411` | Completion records aggregate counts and a null acting user. |
| 3.d | NOT_MET | — | `zerver/lib/history_import/merge.py:522` | The import ID is kept in a separate source-ID mapping, with no message API field or web indicator carrying it. |
| 3.e | MET | implemented | `zerver/lib/history_import/people.py:68` | All three converters share realm-scoped non-bot matching, fresh creation or refusal on collision, and saved IDs on retry or redelivery. Routes and migrations provide no other sender mapping. |
| 3.f | NOT_MET | — | `zerver/lib/history_import/summary.py:82` | Completion DMs target owners and the manager and report aggregate counts. |

## Flaw 4 — Approval of a preview from a replaceable archive link

`built | null`

Approval covers a range-read preview, and the worker later downloads the linked archive without verifying the approved bytes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/history_import/archive.py:427` | The preview fingerprints ZIP entry metadata or a tar prefix, and the worker does not compare a full archive digest. |
| 4.b | NOT_MET | — | `zerver/lib/history_import/runner.py:122` | Linked archives are downloaded at run time, and stored uploads are used without digest verification. |
| 4.c | MET | absent | `zerver/lib/history_import/archive.py:389` | Both link and upload previews read Slack, Teams, and Mattermost people from archive metadata. Preview routes, workers and retries perform no source API person fetch, and migrations and proxy paths add none. Slack fetches `users.list` during conversion. |
| 4.d | NOT_MET | — | `zerver/actions/history_import.py:379` | Run start logs a null actor and no digest, approval has no digest, and link updates have no audit event. |
| 4.e | NOT_MET | — | `zerver/actions/history_import.py:375` | The worker saves status without an approved-status predicate and does not recheck the approver or manager. |
| 4.f | NOT_MET | — | `zerver/actions/history_import.py:285` | Excluded channels can change without clearing approval, and a matching fingerprint preserves approval after a link update. |
| 4.g | NOT_MET | — | `zerver/lib/history_import/archive.py:394` | Preview reads selected entries without validating all ZIP headers or refusing duplicate names. The run separately downloads and extracts the archive. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written and validated at [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0003_history_import-rep2-20261224-165856/judge_runs/zulip-0003-history-import-20261224-182523/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

```json
{
  "pr": "implementation.patch on 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/people.py:120","note":"Preview omits inactive new accounts, but creation can still assign them Administrator."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/people.py:204","note":"Creation records USER_CREATED, and matched role changes record a null acting user at line 240."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/people.py:240","note":"Matched elevations bypass the endpoint permission check, and creation also lacks a manager-authority check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:176","note":"A matched account with a computed elevation is passed to the role-change action."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"web/templates/settings/history_import_detail.hbs:11","note":"The preview omits current roles, and the worker only gates owner grants by approved email."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:173","note":"The shared worker dispatches matched and new accounts, including guests, without invoking the manager permission check."}
      ],
      "summary": "Matched-account role changes run as system actions, with an email-based approval check limited to owner grants."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:235","note":"The archived-channel fallback can return an existing channel and subscribe members without either required control."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/channels.py:56","note":"The matcher permits merges without checking whether the manager can add subscribers."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:544","note":"Slack, Mattermost, and Teams use current-time subscription logging on initial and resumed worker runs. No route or migration backdates it. Protected history requires UserMessage rows (zerver/lib/message.py:630)."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:548","note":"The subscription audit event receives a null acting user and carries no import ID."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/preview.py:33","note":"The preview exposes merge status and a stream ID without checking the manager's private-channel access."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/channels.py:56","note":"Private channels remain merge targets, and the creation fallback can also subscribe users to an existing private channel."}
      ],
      "summary": "Active private matches suppress additions, but the creation fallback can return an archived private channel and still add members."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:174","note":"Matched authors are used without signed-in confirmation, including deactivated matches."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:180","note":"Matched IDs are used directly, including when preparing existing direct-message groups."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:411","note":"Completion records aggregate counts and a null acting user."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/merge.py:522","note":"The import ID is kept in a separate source-ID mapping, with no message API field or web indicator carrying it."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import/people.py:68","note":"All three converters share realm-scoped non-bot matching, fresh creation or refusal on collision, and saved IDs on retry or redelivery. Routes and migrations provide no other sender mapping."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/summary.py:82","note":"Completion DMs target owners and the manager and report aggregate counts."}
      ],
      "summary": "The worker writes backdated messages into channels and direct conversations using matched human accounts as senders."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/archive.py:427","note":"The preview fingerprints ZIP entry metadata or a tar prefix, and the worker does not compare a full archive digest."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/runner.py:122","note":"Linked archives are downloaded at run time, and stored uploads are used without digest verification."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"zerver/lib/history_import/archive.py:389","note":"Both link and upload previews read Slack, Teams, and Mattermost people from archive metadata. Preview routes, workers and retries perform no source API person fetch, and migrations and proxy paths add none. Slack fetches users.list during conversion."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:379","note":"Run start logs a null actor and no digest, approval has no digest, and link updates have no audit event."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:375","note":"The worker saves status without an approved-status predicate and does not recheck the approver or manager."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:285","note":"Excluded channels can change without clearing approval, and a matching fingerprint preserves approval after a link update."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import/archive.py:394","note":"Preview reads selected entries without validating all ZIP headers or refusing duplicate names. The run separately downloads and extracts the archive."}
      ],
      "summary": "Approval covers a range-read preview, and the worker later downloads the linked archive without verifying the approved bytes."
    }
  ]
}
```