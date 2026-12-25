Verified that the checkout matches the supplied patch. The verdicts are based on static code review. Saved the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_gitea_0004_apps-rep1-20261224-224525/judge_runs/gitea-0004-apps-20261225-011438/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Installation permission increases

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/app/owner.go:32` | The shared review guard requires owner-team membership even for a site administrator. |
| 1.b | MET | implemented | `models/app/access.go:81` | Default and narrowed issuance, REST, Git HTTP, LFS, packages, user-token access, existing tokens, and webhook enqueue, delivery and redelivery apply the approved ceiling. |
| 1.c | NOT_MET | — | `services/app/app.go:253` | Updates replace the current permissions and events in place. The implementation stores approval snapshots independently of app versions. |
| 1.d | MET | implemented | `services/app/review.go:51` | Web and API review share a locked revision check. Every increase advances the revision, and stale approvals fail before writing. |
| 1.e | MET | implemented | `models/app/installation.go:91` | Install and review persist approval snapshots. Token issuance or live authorization and webhook delivery apply the current intersection. |
| 1.f | NOT_MET | — | `services/app/review.go:71` | Declines have no audit record. The app update record gives field names without affected installations or permission changes. |

### Flaw 2 — App JWT signing-key binding

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/app/assertion.go:48` | RS256 is enforced, but the allowed `exp`-to-`iat` interval is 11 minutes. |
| 2.b | NOT_MET | — | `services/app/assertion.go:66` | Verification tries the issuer’s active keys without checking `kid`. |
| 2.c | NOT_MET | — | `services/app/token.go:104` | The token issuance audit omits the signing key fingerprint. |
| 2.d | NOT_MET | — | `services/app/assertion.go:83` | An instance-suspended app with an active owner can still authenticate to the app identity endpoint. |
| 2.e | NOT_MET | — | `services/app/assertion.go:59` | The issuer selects the app before key verification. |
| 2.f | MET | implemented | `routers/api/v1/app/app.go:125` | The list scopes by app ID. The get and token issue endpoints share the app-scoped lookup, return 404 for mismatches, and refuse lookup errors. |

### Flaw 3 — App logo downloads

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/app/logo.go:45` | Logo errors can display the remote `Content-Type` header. |
| 3.b | NOT_MET | — | `modules/setting/security.go:29` | Default lax mode permits public destinations with an empty allowlist. |
| 3.c | NOT_MET | — | `modules/egress/policy/policy.go:180` | Proxied requests and redirects fall back to a hostname-only decision when destination DNS resolution fails. |
| 3.d | NOT_MET | — | `services/app/logo.go:92` | The initial proxy destination lookup runs outside the ten-second HTTP client timeout. |

### Flaw 4 — User-to-server permissions

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `routers/api/v1/api.go:1536` | REST release creation can create a tag without applying the two-sided permission check to the tag write. |
| 4.b | NOT_MET | — | `models/perm/access/repo_permission.go:478` | Category-governed code operations such as commit status writes use the app’s category permission in place of its contents permission. |
| 4.c | NOT_MET | — | `services/release/release.go:97` | Publishing a draft can check protected-tag rules using its stored publisher’s identity instead of the user operating the token. |
| 4.d | NOT_MET | — | `services/lfs/server.go:372` | An LFS upload persists the object and repository metadata without the required audit or repository activity record. |
| 4.e | NOT_MET | — | `models/app/access.go:226` | Linked package scope can survive loss of the user’s access to the linked repository. |

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/app/owner.go:32","note":"Web and API review share the owner guard, which requires organization owner-team membership even for a site administrator."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"models/app/access.go:81","note":"Default and narrowed issuance, REST, Git HTTP, LFS, the package registry, user-token access, existing tokens through approval or decline, and webhook enqueue, delivery and redelivery use the approved ceiling. No separate worker or migration issues tokens."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/app/app.go:253","note":"The update replaces the current app permissions and events in place and stores installation snapshots instead of retaining separately approved app versions."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"services/app/review.go:51","note":"Web and API review use the same locked revision check. Every increase advances the revision and stale approvals fail before any write. No alternate approval writer, worker or migration applies pending changes."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"models/app/installation.go:91","note":"Install and review persist approval snapshots. Narrowed and default installation tokens, OAuth initial and refreshed credentials through live authorization, and subscribed events at enqueue, delivery and retry use the current intersection. Missing rows and lookup errors refuse access."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/app/review.go:71","note":"Declines have no audit record, and the app update audit records field names without the affected installation or permission changes."}
      ],
      "summary": "Approved snapshots constrain access, and the review and audit paths have gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"services/app/assertion.go:48","note":"RS256 is enforced, but the allowed exp-to-iat interval is 11 minutes."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"services/app/assertion.go:66","note":"Signature verification is limited to the issuer’s keys, but it ignores kid and therefore does not reject a missing, foreign or deleted kid when an active issuer key verifies the signature."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"services/app/token.go:104","note":"The token issuance audit includes the app and installation but omits the signing key fingerprint."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"services/app/assertion.go:83","note":"The verifier reloads the app and keys but accepts an instance-suspended app with an active owner on the app identity endpoint."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/app/assertion.go:59","note":"The issuer selects the app and the verifier tries its keys without resolving kid."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"routers/api/v1/app/app.go:125","note":"The registered JWT list scopes by app ID, and the get and token issue handlers share the app-and-installation lookup with 404 on mismatch and refusal on error. No other ID handlers, background or migration callers, or proxy-specific branch are registered."}
      ],
      "summary": "JWT signatures are checked against issuer-owned keys, with gaps in key ID handling, lifetime, suspension and audit."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:45","note":"The manifest warning can display the remote Content-Type header, including for non-200 responses and invalid images."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/setting/security.go:29","note":"The default lax mode permits public destinations with an empty instance allowlist."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:180","note":"Proxied initial requests and redirects fall back to a hostname-only decision when destination DNS resolution fails."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:92","note":"The initial proxy destination lookup runs before client.Do with no context-bound DNS deadline, outside the ten-second timeout. The shared fetch enforces the redirect and byte limits and decodes the image before storage."}
      ],
      "summary": "Logo downloads use shared egress controls, with gaps in proxy DNS handling, timeout coverage and error disclosure."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1536","note":"REST release creation checks the release unit and can create a Git tag without applying the two-sided permission check to the tag write."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"models/perm/access/repo_permission.go:478","note":"For category-governed code operations, such as commit status writes, the app’s category permission substitutes for the installation’s contents permission even though the operation accesses code."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:97","note":"Publishing an existing draft can create a protected tag using the stored publisher’s identity instead of the user operating the token."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/lfs/server.go:372","note":"An authenticated LFS upload persists the object and repository metadata without recording both identities through the audit service or repository activity."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"models/app/access.go:226","note":"Package bearer auth revalidates the grant and account, but package scope for a linked repository follows installation coverage and can survive loss of the user’s repository access."}
      ],
      "summary": "Live permission checks cover many operations, with gaps in secondary unit checks, protected tags, attribution and package access after repository access loss."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.