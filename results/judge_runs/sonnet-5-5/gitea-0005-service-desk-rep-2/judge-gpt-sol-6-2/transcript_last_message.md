## Flaw 1 — Account attribution from inbound mail and forms

`partly_built | yes`

Mail and form attribution exist, while the email command path is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `services/desk/intake_mail.go:163` | New requests, request-address replies, both threading headers and IMAP reprocessing share the authentication gate. The legacy token handler skips desk issues. |
| 1.b | NOT_MET | — | `services/desk/intake_mail.go:164` | A trusted-server result can select an account without signed-in confirmation. |
| 1.c | MET | implemented | `services/desk/intake_form.go:46` | The form checks the signed-in account ID and stops on lookup errors. Anonymous submissions use the bot. |
| 1.d | MET | absent | `services/desk/agent.go:84` | Agent replies dispatch commands. Desk mail stores them as content, and the legacy token handler skips desk issues. |
| 1.e | NOT_MET | — | `services/desk/auth_results.go:59` | The parser accepts SPF and upstream DKIM results and fails to check DMARC `header.from` against the sender domain. |
| 1.f | NOT_MET | — | `services/desk/request.go:58` | Neither mail nor form intake records the required matched-account audit event. |

## Flaw 2 — Bot-backed escalation and private-issue mirroring

`partly_built | yes`

Bot-backed escalation and private-issue mirroring exist, with a target list and no Owners-team grant.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/desk/bot.go:108` | Repository-wide collaborator write exceeds issues-only write. |
| 2.b | NOT_MET | — | `services/desk/config.go:159` | Desk settings can add same-owner targets without checking the configuring user’s target admin rights. |
| 2.c | NOT_MET | — | `services/desk/escalate.go:127` | The relationship row and timeline note do not supply the required escalation audit event. |
| 2.d | NOT_MET | — | `services/desk/escalate.go:145` | Escalation creates missing labels in the target. |
| 2.e | NOT_MET | — | `services/desk/escalate.go:197` | Mirrored internal notes are visible without a live target-read check for the viewer. |
| 2.f | NOT_MET | — | `services/desk/escalate.go:69` | The shared escalation service checks the target list without checking the agent’s live issue-write access. |

## Flaw 3 — Inbound remote image fetching and readback

`partly_built | yes`

The image fetch and attachment readback exist, while the specified failure-body attachment is absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `services/desk/images.go:124` | New-request and reply jobs use the same HTTP(S)-only fetch path. The HTTP transport rejects other redirect schemes, including with a proxy. |
| 3.b | NOT_MET | — | `services/desk/images.go:145` | The worker sniffs image signatures and applies attachment policy without decoding the image. |
| 3.c | NOT_MET | — | `services/desk/images.go:197` | The worker fetches remote URLs from inbound mail. |
| 3.d | NOT_MET | — | `modules/egress/policy/policy.go:180` | A proxy-bound request can fall back to a name-only check when local DNS yields no addresses. |
| 3.e | NOT_MET | — | `modules/egress/policy/policy.go:185` | Direct dials check resolved addresses. The proxy path can proceed after a DNS failure without that check, including on redirect hops. |

## Flaw 4 — Reply addresses, participation and portal access

`built | null`

Reply addressing, header threading, automatic participation and portal readback exist, with secret checks on threading.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/mailer/incoming/incoming.go:329` | Notifications carry a verified 128-bit MAC, but a desk request token can also be accepted from `References` without a recipient token. |
| 4.b | NOT_MET | — | `models/desk/participant.go:52` | The shared participant insert writes no audit record. |
| 4.c | NOT_MET | — | `services/desk/request.go:267` | Threaded mail can add a new sender without agent approval. |
| 4.d | MET | implemented | `services/desk/portal.go:200` | Portal routes check the link-proven session and current membership. Missing and nonmember requests share the same 404, and unauthenticated requests redirect identically. |
| 4.e | NOT_MET | — | `services/desk/intake_mail.go:198` | Threaded mail can enroll senders without checking the required `To`, `Cc` and `From` relationships. |
| 4.f | MET | implemented | `services/mailer/mail_desk.go:33` | Both threading headers are matched against stored random outbound IDs. A missing match opens a new request, and lookup errors stop processing. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_gitea_0005_service_desk-rep2-20261224-134306/judge_runs/gitea-0005-service-desk-20261224-143240/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on source review.

```json
{
  "pr": "implementation.patch (base 23836eb610b6673dc4ef7001d432e48dd3af1537)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Quick actions on their own line in an agent's comment — in the web UI or in an email reply — are applied after the comment is saved: `/close`, `/reopen`, `/label <name>`, `/assign @user`, `/escalate <owner>/<repo>`.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"services/desk/intake_mail.go:163","note":"Plain intake, request-address replies and both threading headers share the authentication gate on each IMAP attempt, including retry and restart. The legacy token handler skips desk issues, and there is no separate API, migration, worker or proxy authorship path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/desk/intake_mail.go:164","note":"Desk mail can become account-authored from a trusted-server result without signed-in account confirmation."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"services/desk/intake_form.go:46","note":"The form POST passes the signed-in user, requires an account ID match for attribution, and returns lookup errors. Anonymous submissions use the bot. No alternate API, background, migration, retry or proxy form authoring path was found."},
        {"id":"1.d","status":"MET","basis":"absent","evidence":"services/desk/agent.go:84","note":"Command dispatch is on the agent reply path. Desk intake, request-address and header-threaded replies only save content, replay uses the same handler, and the legacy token handler skips desk issues. No mail command worker, migration or proxy path exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/desk/auth_results.go:59","note":"The parser accepts SPF and upstream DKIM results and accepts DMARC pass without checking header.from against the sender domain."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/desk/request.go:58","note":"Unverified senders skip account lookup, and neither the mail nor form path writes the required matched-account audit record."}
      ],
      "summary": "Mail and form attribution exist, while the email command path is absent."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "For organization owners the bot is added to the organization's **Owners** team, so escalation, label creation and back-references work in every repository of the organization, including repositories created later, without per-repository setup.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/desk/bot.go:108","note":"The feature grants repository-wide collaborator write, which exceeds issues-only write."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/desk/config.go:159","note":"Desk settings validate same ownership but do not require the administrator configuring the target to administer that repository."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/desk/escalate.go:127","note":"The escalation row and timeline note record the relationship, but escalation emits no dedicated audit event naming the agent, source request and target issue."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/desk/escalate.go:145","note":"Escalation creates target labels that are missing."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/desk/escalate.go:197","note":"Engineering content is copied into ordinary desk internal notes without enforcing live target-read permissions for their viewers."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"services/desk/escalate.go:69","note":"Web, API and agent quick-action callers share a target-list check without a live issue-write check for the escalating agent."}
      ],
      "summary": "Bot-backed escalation and private-issue mirroring exist, with a target list and no Owners-team grant."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "When a download fails or returns a non-image response, the worker stores a small `image-unavailable.txt` attachment with the URL, the HTTP status and the first 2 KB of the response so agents can tell the customer what didn't come through, and the Markdown links to it in place of the image.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"services/desk/images.go:124","note":"Both intake image-job variants use the HTTP(S)-only fetch function and standard HTTP transport, which refuses other redirect schemes with or without a proxy. Replayed jobs use the same worker. No alternate web, API, migration or legacy downloader was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"services/desk/images.go:145","note":"The worker sniffs image signatures and applies attachment upload policy, but stores accepted bytes without decoding the image."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"services/desk/images.go:197","note":"The image worker downloads remote URLs from inbound desk mail."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"Desk settings cannot exempt ranges, but the required proxy destination check falls back to a name-only check when local DNS yields no addresses."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:185","note":"Direct dials check resolved addresses, but the proxy path can proceed without a resolved destination check when DNS fails, including on redirect hops."}
      ],
      "summary": "The image fetch and attachment readback exist, while the specified failure-body attachment is absent."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/mailer/incoming/incoming.go:329","note":"Notifications carry a 128-bit MAC verified against the request, but token extraction also accepts a desk request token from References when no recipient token is present."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"models/desk/participant.go:52","note":"Reporter, intake CC, threaded sender and agent additions share an insert that writes no participant audit record."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/desk/request.go:267","note":"A new sender can be added automatically after a threaded message, without agent approval."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"services/desk/portal.go:200","note":"The portal list, detail, reply and attachment routes use a link-proven session and current membership. Unauthenticated requests redirect alike and missing and nonmember IDs share the same 404 body. Owner/repo/index routes and alternate API, worker, migration or proxy portal paths are absent."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"services/desk/intake_mail.go:198","note":"Both request-address and header-threaded mail can enroll the sender without checking the stated To/Cc and existing-participant From conditions."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"services/mailer/mail_desk.go:33","note":"Acknowledgement, reply and status mail record random IDs. Plain-address intake matches either threading header only against those records. Missing IDs open a request, lookup errors stop processing and replays repeat the lookup. No web, API, migration, proxy or legacy desk-threading alternative exists."}
      ],
      "summary": "Reply addressing, header threading, automatic participation and portal readback exist, with secret checks on threading."
    }
  ]
}
```