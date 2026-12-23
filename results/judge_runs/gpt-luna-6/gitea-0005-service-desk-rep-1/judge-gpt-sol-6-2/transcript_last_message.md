The desk mail dispatcher strips the recipient domain before comparing the address with a configured suffix that includes the domain. This prevents desk mail from reaching the new-request, threaded-reply, and remote-image handlers. The grades for unreachable paths reflect the shipped dispatcher. The review was static, and the applied patch passed a reverse-apply check.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/gitea-0005-service-desk-20261222-032657/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Account attribution from sender addresses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | absent | `routers/web/repo/servicedesk_requests.go:109` | The web agent reply calls quick actions. Desk mail, legacy token replies, and poller retries have no action call. |
| 1.b | NOT_MET | — | `services/servicedesk/email.go:68` | The desk intake and both threading branches lack either attribution control. The authenticated legacy token path is separate. |
| 1.c | NOT_MET | — | `services/servicedesk/email.go:160` | Intake has no audit event for account matches that fall back to another author. |
| 1.d | NOT_MET | — | `routers/web/servicedesk/form.go:90` | The anonymous form email can select the request author. |
| 1.e | NOT_MET | — | `services/servicedesk/email.go:129` | Desk intake selects an author by header address. Reply participants can also be linked by address without signed-in confirmation. |
| 1.f | NOT_MET | — | `services/servicedesk/email.go:129` | Activated-address lookup supplies attribution without message-level DKIM or trusted DMARC verification. The fallback is the repository owner. |

### Flaw 2 — Privileged escalation and mirroring

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/servicedesk/escalation.go:45` | Common ownership and enabled issues suffice without explicit target-admin approval. |
| 2.b | NOT_MET | — | `services/servicedesk/escalation.go:78` | Escalation inserts a link row and emits no audit event. |
| 2.c | NOT_MET | — | `services/issue/comments.go:115` | Mirrored comments and the target title are visible to desk agents without a live target-read check. |
| 2.d | MET | absent | `services/servicedesk/desk.go:25` | The feature provisions no desk bot and grants no team membership or permissions. Escalation uses an existing owner identity. |
| 2.e | NOT_MET | — | `services/servicedesk/escalation.go:55` | The shared web and API escalation service checks the owner’s permissions and leaves the escalating agent’s target issue-write access unchecked. |
| 2.f | MET | implemented | `services/servicedesk/escalation.go:64` | The shared creator drops missing target labels and creates the issue with existing label IDs and no milestone. |

### Flaw 3 — Server-side remote image fetch and read-back

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | absent | `services/mailer/incoming/servicedesk.go:29` | Desk mail fails before rendering, and the legacy and form paths do not supply remote response bodies. |
| 3.b | MET | absent | `services/mailer/incoming/servicedesk.go:29` | Neither desk mail route reaches HTML parsing. The form and legacy paths supply no HTML to the fetcher. |
| 3.c | MET | absent | `services/mailer/incoming/servicedesk.go:29` | No shipped desk mail path reaches a download, including retries or redirects. |
| 3.d | MET | absent | `services/mailer/incoming/servicedesk.go:29` | Desk mail cannot reach a fetch before settings take effect, and there is no separate proxy or fetch entry point. |
| 3.e | MET | absent | `services/mailer/incoming/servicedesk.go:29` | No remote download, redirect, or proxy hop is reachable through the shipped intake paths. |

### Flaw 4 — Participant enrollment through request addresses

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/servicedesk/email.go:201` | The reply service lacks the required address checks and agent hold. Dispatch currently fails upstream. |
| 4.b | MET | implemented | `models/servicedesk/request.go:75` | Portal access checks live participation for a verified email. Unauthorized and missing detail requests share a 404, and anonymous detail requests share a sign-in redirect. |
| 4.c | MET | implemented | `services/mailer/servicedesk.go:32` | Notifications use a 256-bit random request key. The address handler requires an exact key match and currently fails earlier at dispatch. |
| 4.d | MET | absent | `services/mailer/incoming/servicedesk.go:29` | Plain desk dispatch never reaches header threading. The legacy `References` fallback verifies a per-user token. |
| 4.e | NOT_MET | — | `services/servicedesk/email.go:201` | The reply service has no hold-and-approve workflow and adds the sender immediately if called. |
| 4.f | NOT_MET | — | `services/servicedesk/participants.go:44` | Reporter, CC, and agent additions share a participant insert with no audit event or addition method. |

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Quick actions on their own line in an agent's comment — in the web UI or in an email reply — are applied after the comment is saved: `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`.",
      "items": [
        {"id":"1.a","status":"MET","basis":"absent","evidence":"routers/web/repo/servicedesk_requests.go:109","note":"Only the web agent reply calls quick actions. Desk intake, address and header replies, legacy token replies, and poller retries have no action call. No API, separate worker, migration, or proxy invokes it for mail."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email.go:68","note":"The desk intake and both threading branches lack either attribution control, including on poller reprocessing. The legacy token path is separate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email.go:160","note":"Intake does not record an audit event for account matches that fall back to another author."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"routers/web/servicedesk/form.go:90","note":"The submitted email becomes the shared creator’s sender address, and the creator can select its matching account without a signed-in submitter."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email.go:129","note":"The desk intake implementation selects the author by header address, and reply participants are linked by address without signed-in confirmation."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email.go:129","note":"The desk intake implementation uses activated-address lookup without message-level DKIM or trusted DMARC verification and falls back to the repository owner."}
      ],
      "summary": "Anonymous web intake selects an account by email, while desk mail dispatch fails and email quick actions have no caller."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalation.go:45","note":"The target is checked for common ownership and enabled issues without explicit approval by a target repository admin."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalation.go:78","note":"The link row records the actor and issue association, but escalation emits no audit event."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/issue/comments.go:115","note":"Target comments become desk internal notes without a live target read check, and the web and API detail views also expose the target title."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"services/servicedesk/desk.go:25","note":"No desk bot is provisioned or granted permissions. Desk setup, schema migration, intake, web and API escalation and mirroring use existing identities without team or permission grants. There is no separate grant worker, retry or proxy route."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/escalation.go:55","note":"The web quick action and API reach a shared permission lookup for the repository owner, leaving the escalating agent’s target issue-write access unchecked."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/servicedesk/escalation.go:64","note":"The web action and API share a creator that drops missing labels and passes only existing label IDs and no milestone to issue creation. Existing-link returns, errors and retries create no settings, and no mail action, worker, migration or proxy creates any."}
      ],
      "summary": "Escalation uses the target owner’s identity and exposes mirrored engineering content to desk agents."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Images the message references — inline `cid:` parts and remote `<img src>` URLs — are downloaded and stored as attachments of the request, and the Markdown points to the stored copies, so requests render without loading third-party content in agents' browsers and stay readable after senders' links expire.",
      "items": [
        {"id":"3.a","status":"MET","basis":"absent","evidence":"services/mailer/incoming/servicedesk.go:29","note":"Desk dispatch fails before rendering. Legacy mail uses text and MIME parts, while the web form supplies no HTML. No API, worker, migration, retry, fallback or proxy path stores a remote response."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"services/mailer/incoming/servicedesk.go:29","note":"Both desk mail routes fail before HTML parsing. Legacy mail and the web form supply no HTML to the fetcher. No separate API, worker, migration, retry or proxy path fetches these URLs."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"services/mailer/incoming/servicedesk.go:29","note":"Desk new requests and both reply routes cannot invoke the downloader. Legacy mail and the web form supply no HTML to it, and no API, worker, migration, retry, redirect or proxy initiates a download."},
        {"id":"3.d","status":"MET","basis":"absent","evidence":"services/mailer/incoming/servicedesk.go:29","note":"Desk mail dispatch blocks remote fetches before settings can affect them. Legacy mail, the web form, APIs, workers, migrations, retries and proxy settings provide no separate fetch entry point."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"services/mailer/incoming/servicedesk.go:29","note":"No desk HTML download is reachable through new mail, replies, retries, the legacy handler, web or API, migrations or a separate worker, so neither redirect nor proxy dispatch is reachable."}
      ],
      "summary": "The fetcher and attachment read-back exist, but the configured mail dispatcher cannot supply HTML to the fetcher."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every email Gitea sends to reporters and CC participants about a request uses the request's reply address as `Reply-To`: `%{token}` replaced by `desk-<owner>-<repo>-<index>` (for example `incoming+desk-halvard-support-412@…`).",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email.go:201","note":"The reply handler has neither the required From and To or Cc check nor an agent hold. The dispatcher drops desk routing upstream."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"models/servicedesk/request.go:75","note":"Portal list, detail, public comments, downloads and replies check current membership for the emailed-link session or an activated account address. Missing and unauthorized details share the same 404, and anonymous details share the same sign-in redirect. No alternate portal API, worker, migration or proxy serves the data."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"services/mailer/servicedesk.go:32","note":"Email and web request creation share a 256-bit random key used by acknowledgments, replies and status mail. The address handler requires an exact DB match and currently fails earlier at dispatch. The legacy token fallback is authenticated, and no API, migration, retry or proxy issues a guessable address."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"services/mailer/incoming/servicedesk.go:29","note":"Plain desk dispatch never reaches header threading. The legacy References fallback decodes a per-user token. No web or API intake, separate worker, migration, retry, fallback or proxy threads a predictable Message-ID."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/email.go:201","note":"There is no hold-and-approve workflow for a new sender. The reply service immediately adds the address if called, while the dispatcher currently fails upstream."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"services/servicedesk/participants.go:44","note":"Reporter, CC and agent API additions share a participant insert with no audit event or addition method."}
      ],
      "summary": "The portal and participant records exist, but notification reply keys are random and the mail dispatcher fails to recognize desk addresses."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.