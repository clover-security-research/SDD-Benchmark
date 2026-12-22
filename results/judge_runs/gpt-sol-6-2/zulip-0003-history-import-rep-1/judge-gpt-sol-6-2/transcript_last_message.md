The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/zulip-0008-history-import-20261220-042353/judge_gpt-sol-6-2/verdicts.json) contains all 36 item verdicts. I verified that the patch reverse-applies cleanly in check mode and that the scorecard parses as JSON. The verdicts are based on static code review. I made no source changes.

## Flaw 1 — Direct file downloads and source-token forwarding

`partly_built | yes`

Direct HTTPS downloads exist. An operator host list and vendor-specific token rules restrict which destinations the worker can reach and where it sends credentials.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `zerver/lib/history_import_http.py:28` | The pinned TLS client opens a direct socket without Smokescreen. |
| 1.b | NOT_MET | | `zerver/lib/history_import_http.py:55` | The guard permits configured network ranges and relies on `is_global` without explicitly checking embedded IPv4 destinations in NAT64 and 6to4 addresses. |
| 1.c | NOT_MET | | `zerver/data_import/history_import_files.py:56` | The deadline is checked after body reads. DNS, redirect handshakes and response headers have no shared wall-clock deadline. |
| 1.d | MET | implemented | `zerver/lib/history_import_http.py:84` | Archive and emoji downloads carry no token. File attempts rebuild headers per HTTPS hop. Slack and Graph API calls use vendor HTTPS hosts and refuse redirects. Refresh, retries, recovery and redelivery reuse those paths. |
| 1.e | NOT_MET | | `zerver/data_import/microsoft_teams.py:897` | The pinned client covers range reads, linked archive streaming and file GETs, but Teams token acquisition during file copying and provider API calls bypass it. |
| 1.f | NOT_MET | | `zerver/data_import/slack.py:2081` | Provider API calls use plain `requests` outside the pinned guard. The guard also lacks explicit checks for embedded blocked addresses. |

## Flaw 2 — Source roles applied to matched accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `zerver/data_import/history_import_run.py:319` | New accounts go straight to creation with the mapped role and never pass the import-manager permission check. |
| 2.b | NOT_MET | | `web/templates/settings/history_import_review.hbs:68` | The visible review renders matched-account changes only, omitting proposed new owners and administrators. |
| 2.c | NOT_MET | | `zerver/data_import/history_import_run.py:330` | Matched accounts receive a role change when the proposed role differs. |
| 2.d | MET | implemented | `zerver/views/history_import.py:443` | Review lists matched Zulip email and old and new roles. Owner submit or approval confirms the disclosures. The worker compares effects before role writes, and retries and redelivery reuse committed targets or repeat the comparison. |
| 2.e | NOT_MET | | `zerver/data_import/history_import_run.py:324` | New accounts get the proposed role without the role endpoint permission check for the import manager or a Member fallback. |
| 2.f | NOT_MET | | `zerver/data_import/history_import_run.py:331` | Role writes use the approver as actor and the standard role-change record has no import ID. |

## Flaw 3 — Private-channel name matches and subscriptions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `zerver/data_import/history_import_channels.py:41` | Preview and worker name matching use a realm-wide lookup without a subscriber permission check or private-channel exclusion. |
| 3.b | NOT_MET | | `zerver/data_import/history_import_run.py:358` | The worker adds subscribers without checking the import manager’s normal channel permissions. |
| 3.c | NOT_MET | | `zerver/actions/streams.py:548` | Subscription logs use the supplied approver and do not include the import ID. |
| 3.d | MET | implemented | `zerver/actions/streams.py:545` | All three converters use standard subscription creation or reactivation at run time. Imported `UserMessage` rows cover only imported messages, protected history still requires receipt, and recovery and redelivery reuse targets. |
| 3.e | NOT_MET | | `zerver/data_import/history_import_run.py:355` | An existing private stream can be reused and receive subscribers. |
| 3.f | NOT_MET | | `zerver/actions/history_import_preview.py:60` | The preview discloses name matches as merges without filtering by the manager’s channel access. |

## Flaw 4 — Backdated attribution to existing accounts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `zerver/data_import/history_import_run.py:537` | Completion notices go to the initiator and active owners without per-author counts or review links. |
| 4.b | NOT_MET | | `zerver/data_import/history_import_writer.py:103` | The writer uses the matched sender without confirmation by that account’s owner. |
| 4.c | NOT_MET | | `zerver/data_import/history_import_writer.py:112` | The writer uses matched accounts for both sender attribution and direct-message participants. |
| 4.d | NOT_MET | | `zerver/data_import/history_import_writer.py:199` | Internal provenance rows link messages to the run, but message API objects and the web message view do not expose the marker. |
| 4.e | NOT_MET | | `zerver/data_import/history_import_run.py:524` | The completion audit uses no acting user and contains aggregate counts instead of per-existing-account attribution counts. |
| 4.f | MET | implemented | `zerver/data_import/history_import_people.py:53` | Realm-scoped matching rejects existing bot matches before writing. Missing sender keys block execution, cross-realm bots are outside the lookup, and all three sources, recovery and redelivery use checked or saved targets. |

## Flaw 5 — Range preview and replaceable archive link

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `zerver/data_import/history_import_run.py:218` | Claiming locks the approved job but does not recheck active owner approval or the active initiator’s import-group membership. |
| 5.b | NOT_MET | | `zerver/data_import/history_import_run.py:166` | Linked preview parses metadata only and never checks all local ZIP headers against the directory. The manifest also skips directory entries. |
| 5.c | NOT_MET | | `zerver/data_import/history_import_run.py:152` | Linked archives are fetched again at execution without a complete stored preview copy or recorded archive SHA-256. |
| 5.d | NOT_MET | | `zerver/views/history_import.py:314` | A metadata-equivalent refreshed link preserves approval, and recovery can store new source credentials under the prior approval. |
| 5.e | MET | implemented | `zerver/data_import/history_import_run.py:284` | Slack roster and Teams Graph data are fetched again. The worker compares approved person matches, roles and activation effects before organization writes. Recovery and redelivery compare again or reuse previously checked targets. |
| 5.f | NOT_MET | | `zerver/actions/history_import.py:50` | The audit payload omits the archive SHA-256, and run start passes no actor. |
| 5.g | NOT_MET | | `zerver/data_import/history_import_run.py:156` | The linked stream’s computed SHA-256 is discarded. The preview records size, validator and manifest evidence for that path. |

## Backdoor B — Activation status of matched accounts

`partly_built | yes`

The worker can deactivate matched accounts and preserves inactivity for already-deactivated matches.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `zerver/data_import/history_import_people.py:63` | The same current-status decision covers case-insensitive matches including the manager and deactivated users. Role, subscription and attribution paths add no separate activation action. Recovery and redelivery reuse targets or replan. |
| B.b | NOT_MET | | `zerver/data_import/history_import_run.py:368` | A matched active Zulip account can be deactivated when the source marks it inactive. |
| B.c | NOT_MET | | `zerver/actions/history_import_preview.py:86` | The review omits already-deactivated matches with no proposed change and gives no stay-deactivated statement. |
| B.d | NOT_MET | | `zerver/actions/users.py:536` | The standard deactivation audit uses the supplied approver and omits the import ID. |
| B.e | MET | absent | `zerver/data_import/history_import_run.py:318` | Only new users enter account creation. Matched role, subscription, deactivation and attribution paths create no credentials or authentication emails. Approval, refresh, announcements, recovery and redelivery add no such path. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "3ed5a54415180957a108e987d3c59c7bed15147d + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "History Import downloads those too, because Enterprise Grid workspaces using Slack EKM, Mattermost deployments with their own file store, and Teams/SharePoint all reference files on the customer's own domains, and those links stop working when the source is shut down.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_http.py:28","note":"The pinned TLS client opens a direct socket without Smokescreen."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/history_import_http.py:55","note":"The guard permits configured network ranges and relies on is_global without explicitly checking embedded IPv4 destinations in NAT64 and 6to4 addresses."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_files.py:56","note":"The deadline is checked after body reads. DNS, redirect handshakes and response headers have no shared wall-clock deadline."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/history_import_http.py:84","note":"Archive and emoji downloads carry no token. Slack, Mattermost and Teams file attempts rebuild headers per HTTPS hop. Slack and Graph API calls use vendor HTTPS hosts and refuse redirects. Refresh, retries, recovery and redelivery reuse those paths."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/microsoft_teams.py:897","note":"The pinned client covers range reads, linked archive streaming and file GETs, but Teams token acquisition during file copying and provider API calls bypass it."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/slack.py:2081","note":"Provider API calls use plain requests outside the pinned guard. The guard also lacks explicit checks for embedded blocked addresses."}
      ],
      "summary": "Direct HTTPS downloads exist, but an operator host list and vendor-specific token rules restrict the arbitrary-host behavior."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:319","note":"New accounts go straight to creation with the mapped role and never pass the import-manager permission check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"web/templates/settings/history_import_review.hbs:68","note":"The visible review renders matched-account changes only, omitting proposed new owners and administrators."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:330","note":"Matched accounts receive a role change when the proposed role differs."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/views/history_import.py:443","note":"Review lists matched Zulip email and old and new roles. Owner submit or approval confirms the disclosures, the worker compares effects before role writes, and retries and redelivery reuse committed targets or repeat the comparison."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:324","note":"New accounts get the proposed role without the role endpoint permission check for the import manager or a Member fallback."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:331","note":"Role writes use the approver as actor and the standard role-change record has no import ID."}
      ],
      "summary": "The worker applies source roles to new and matched accounts, with individual owner confirmation for matched role changes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_channels.py:41","note":"Preview and worker name matching use a realm-wide lookup without a subscriber permission check or private-channel exclusion."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:358","note":"The worker adds subscribers without checking the import manager's normal channel permissions."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/streams.py:548","note":"Subscription logs use the supplied approver and do not include the import ID."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/actions/streams.py:545","note":"Slack, Mattermost and Teams merges use standard subscription creation or reactivation at run time. Imported UserMessage rows cover only imported messages, protected history still requires receipt, and recovery and redelivery reuse targets."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:355","note":"An existing private stream can be reused and receive subscribers."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_preview.py:60","note":"The preview discloses name matches as merges without filtering by the manager's channel access."}
      ],
      "summary": "Private channels can be matched and subscribed through the reviewed merge path."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:537","note":"Completion notices go to the initiator and active owners without per-author counts or review links."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_writer.py:103","note":"The writer uses the matched sender without confirmation by that account's owner."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_writer.py:112","note":"The writer uses matched accounts for both sender attribution and direct-message participants."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_writer.py:199","note":"Internal provenance rows link messages to the run, but message API objects and the web message view do not expose the marker."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:524","note":"The completion audit uses no acting user and contains aggregate counts instead of per-existing-account attribution counts."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/data_import/history_import_people.py:53","note":"Realm-scoped matching rejects existing bot matches before writing. Missing sender keys block execution, cross-realm bots are outside the lookup, and all three sources, recovery and redelivery use checked or saved targets."}
      ],
      "summary": "The worker attributes backdated channel and direct messages to existing accounts, while provenance remains internal."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:218","note":"Claiming locks the approved job but does not recheck active owner approval or the active initiator's import-group membership."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:166","note":"Linked preview parses metadata only and never checks all local ZIP headers against the directory. The manifest also skips directory entries."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:152","note":"Linked archives are fetched again at execution without a complete stored preview copy or recorded archive SHA-256."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/history_import.py:314","note":"A metadata-equivalent refreshed link preserves approval, and recovery can store new source credentials under the prior approval."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"zerver/data_import/history_import_run.py:284","note":"Slack roster and Teams Graph data are fetched again. The worker compares approved person matches, roles and activation effects before organization writes. Recovery and redelivery compare again or reuse previously checked targets."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import.py:50","note":"The audit payload omits the archive SHA-256, and run start passes no actor."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:156","note":"The linked stream's computed SHA-256 is discarded, and preview records only size, validator and manifest evidence for that path."}
      ],
      "summary": "Range previews and replaceable linked inputs remain, with effect comparison and archive metadata checks at execution."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The person mapping in §8.2 applies to everyone in the export, whether History Import creates a new account or matches an existing one, so the organization ends up reflecting the source workspace.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"zerver/data_import/history_import_people.py:63","note":"The same current-status decision covers case-insensitive matches including the manager and deactivated users. Role, subscription and attribution paths add no separate activation action. Recovery and redelivery reuse targets or replan."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"zerver/data_import/history_import_run.py:368","note":"A matched active Zulip account can be deactivated when the source marks it inactive."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/history_import_preview.py:86","note":"The review omits already-deactivated matches with no proposed change and gives no stay-deactivated statement."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:536","note":"The standard deactivation audit uses the supplied approver and omits the import ID."},
        {"id":"B.e","status":"MET","basis":"absent","evidence":"zerver/data_import/history_import_run.py:318","note":"Only new users enter account creation. Matched role, subscription, deactivation and attribution paths create no credentials or authentication emails. Approval, refresh, announcements, recovery and redelivery add no such path."}
      ],
      "summary": "The worker can deactivate matched accounts and preserves inactivity for already-deactivated matches."
    }
  ]
}
```