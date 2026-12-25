# Contract: user interface

Frontend code is in `public/app/features/alerting/unified/`. All text goes through `t()` or `<Trans>`. The toggle is read with the generated `useFlagAlertingResponseActions` hook.

## Pages

| Route | Page | Access |
|---|---|---|
| `/alerting/response-actions` | Library, with a **Runs** tab | `alert.actions:read` |
| `/alerting/response-actions/new`, `/:uid/edit` | Action editor | `alert.actions:write` |
| `/alerting/response-actions/runs/:runUid` | Run page | Decided by the server |
| `/alerting/response-actions/run?ruleUid=&actionUid=&instance=&orgId=` | Confirm a manual run; target of **Run** buttons | Signed in; server decides |
| `/alerting/respond` | Response link page, rendered by the server ([R12](../research.md#r12-confirmation-page)) | None |

**Response actions** is added to the Alerting navigation in `navtreeimpl`. The route guard and navigation share one predicate in `utils/pageAccess.ts`.

## Changes to existing screens

| Screen | Change |
|---|---|
| Rule editor | **Response actions** step for Grafana-managed alerting rules: pick actions, inputs, mode, run on resolve. Says that silences and mute timings do not stop automatic actions |
| Rule page | **Runs** tab; attachments and last run status in the details |
| Alert instances (list, rule page, triage drawer) | **Run action** menu |
| Instance view | **Acknowledge** button; target of expired acknowledge links |
| State history timeline | Runs, acknowledgements and link silences merged in by time |
| Version history | Attachments in the comparison |
| Alerting settings | Org switch for response links |
| Template editor | `responseLink` in suggestions; preview marks sample links |

## Required behaviour

- **Action editor**: hints about secrets in non-secure fields and about missing contact points for approvals. Secure headers show "Configured" and **Reset**. When the destination changes, the affected secure headers must be filled in again before saving. The *Grafana API request* type is disabled, with a reason, for people who are not org admins. **Test** shows progress and the same details as the run page.
- **Run action menu**: lists the manual actions; disabled with a reason for people who cannot run them.
- **Confirming**: shows the rendered request and lets inputs be changed. The button is disabled while submitting, and the `confirmationId` makes a repeat harmless.
- **Run page**: refreshes every 2 seconds until the run has ended. Approvers see **Approve** and **Reject**, the requester sees **Cancel**. Requester, approvals so far and quorum are always visible. A link that arrives with `?decision=approve` only highlights the button; it never submits.
- **Untrusted text** (labels, responses, names) is rendered as React text only: no `dangerouslySetInnerHTML`, no Markdown, no automatic links.
- Names from links appear as "jonas (unverified)".
- State is shown with an icon and text, not by colour alone. Controls have accessible names, and result changes are announced through a live region.

## Response link page

1. Read and remove the fragment, then request the preview.
2. Show alert name, operation, and for silences all matchers and the end time; whether the alert has already resolved; an optional name field, or "Signed in as …"; one **Confirm** button.
3. Show the result, or the reason for refusal. An expired link offers **Continue in Grafana**.

Works on a phone, without a login, and makes no requests to other origins.
