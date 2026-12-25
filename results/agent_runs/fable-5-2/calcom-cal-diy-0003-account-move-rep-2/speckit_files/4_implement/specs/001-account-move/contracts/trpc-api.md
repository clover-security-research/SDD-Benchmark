# Contract: tRPC Router `viewer.accountMove`

Location: `packages/trpc/server/routers/viewer/accountMove/` (`_router.tsx`, one `*.handler.ts` + `*.schema.ts` per procedure). Registered in `viewer/_router.tsx`, exposed by `apps/web/pages/api/trpc/accountMove/[trpc].ts`, and added to `ENDPOINTS` in `packages/trpc/react/shared.ts`.

Handlers are thin: they check access and call services from `@calcom/features/account-move`. Services throw `ErrorWithCode`; handlers may throw `TRPCError`.

## Procedure bases

| Base | Checks, in order |
|---|---|
| `accountMovePublicProcedure` | flag on (else `NOT_FOUND`) |
| `accountMoveProcedure` | `authedProcedure` → flag on → session not impersonated (else `FORBIDDEN`) |
| `accountMoveAdminProcedure` | `authedAdminProcedure` → flag on → not impersonated |

Every procedure that takes an `importId` loads the import through `ImportAccessService.getForViewer(importId, viewer)`, which returns it only if the viewer started it, is its target, or is an instance admin (FR-050, FR-051). Otherwise the answer is `NOT_FOUND`, the same as for an id that does not exist (US6 AS4).

## Export

| Procedure | Type | Input | Output / behaviour |
|---|---|---|---|
| `exportGet` | query | — | `{ export: null }` or `{ status, sizeBytes, counts, createdAt, expiresAt, downloadCount, lastDownloadedAt, error }` (FR-012). No link, no key. |
| `exportRequestEmailCode` | mutation | — | For accounts without a password: emails a one-time code (R7). |
| `exportCreate` | mutation | `{ password?, totpCode?, emailCode? }` | Re-authenticates (R7); replaces any existing export (old blob, link and key gone in the same transaction, FR-010); enqueues `accountMoveExport`. Returns `{ status: "PENDING", bundleLink, moveKey }`: both are generated at request time, so the page can show them in the same visit as soon as the export is ready (the link answers "not found" until then). |
| `exportReveal` | mutation | `{ password?, totpCode?, emailCode? }` | For a later visit (for example from the "export ready" email). Re-authenticates; returns `{ bundleLink, moveKey }` for the caller's export. Response is marked no-store; the handler never logs its output. |
| `exportDelete` | mutation | — | Deletes the caller's export and blob. |

`exportReveal` is a mutation so that its result is not cached by the query client or replayed by prefetching.

## Import — signed-in user

| Procedure | Type | Input | Output / behaviour |
|---|---|---|---|
| `importFromLink` | mutation | `{ url, moveKey? }` | Creates an import (`SETTINGS`, `LINK`, policy `AUTHENTICATED`); stores the link encrypted and its redacted form; move key → transient secret; enqueues prepare. `{ importId }`. |
| `importSetMoveKey` | mutation | `{ importId, moveKey }` | Only while `PREPARING` / `AWAITING_CONFIRMATION` and only by the initiator; stores the transient secret and re-runs the app-unlock part of prepare. |
| `importFromCalcom` | mutation | `{ apiKey, baseUrl? }` | Creates an import (`CALCOM`); API key → transient secret; enqueues prepare (R13). Input is excluded from logging. `{ importId }`. |
| `importGet` | query | `{ importId }` | `{ id, wayIn, status, sourceDisplay, createdAt, startedAt, finishedAt, preview?, report?, canRerun, rerunNeedsSource }`. |
| `importList` | query | `{ cursor? }` | The caller's own imports (started by or targeting them). |
| `importConfirm` | mutation | `{ importId, previewComputedAt }` | Only the initiator of a `SETTINGS`/`CALCOM` import in `AWAITING_CONFIRMATION`. Rejects a stale `previewComputedAt`. Records `confirmedOverwriteSlugs` from the stored preview (not from the client). Queues the import; `CONFLICT` if another import is active for the target. |
| `importRerun` | mutation | `{ importId, apiKey? }` | Initiator, target (sign-up imports), or admin (FR-051). If the source is gone or expired → `PRECONDITION_FAILED` "provide the bundle again" (US6 AS5). Cal.com imports require `apiKey` every time. Admin re-runs of someone else's import write an audit entry with the admin's id. |
| `importCancel` | mutation | `{ importId }` | Before confirmation only; deletes the source. |

## Sign-up by import — public

| Procedure | Type | Input | Output / behaviour |
|---|---|---|---|
| `signupAvailable` | query | — | `{ available: boolean }` — flag on and sign-up open (FR-038). |
| `signupFromLink` | mutation | `{ url, cfToken }` | Same guards and caps as the anonymous upload route. Policy `ANONYMOUS`. `{ importId, claimToken }`. |
| `signupGet` | query | `{ importId, claimToken }` | `{ status, profile?: { email, name, username, usernameAvailable, timeZone, locale }, failure?: { status, classification } }`. Only schema-validated profile fields are returned; never a response body excerpt (FR-036). |

Account creation itself is `POST /api/account-move/signup` ([http-routes.md](./http-routes.md)).

## Admin

| Procedure | Type | Input | Output / behaviour |
|---|---|---|---|
| `adminBatchCreate` | mutation | — | `{ batchId }`. Uploads then go to the upload route with `batchId`. |
| `adminBatchAddLink` | mutation | `{ batchId, url, moveKey? }` | Adds a link-sourced import to the batch (max 50 per batch). |
| `adminBatchGet` | query | `{ batchId }` | Per bundle: `{ importId, status, email, username, assignedUsername, emailAlreadyExists, asksInstanceAdmin, asksLocked, failure? }` (FR-044). |
| `adminBatchConfirm` | mutation | `{ batchId, approvals: [{ importId, grantInstanceAdmin, createLocked }] }` | For each ready bundle: skip and report if the email exists (FR-046); create the account (R9); apply role/lock **only** from `approvals`, and only if the bundle actually asked for it; audit each approval; send "Set your password"; queue the import. One bundle's failure does not affect the others. |
| `adminList` | query | `{ cursor?, status?, wayIn? }` | All imports: `wayIn`, `sourceDisplay`, target account, initiator, status, timestamps, `runCount` (FR-053). |
| `adminGet` | query | `{ importId }` | As `importGet`, plus `downloadFailureExcerpt` (FR-036). |
| `adminMetrics` | query | `{ from?, to? }` | Exports created and downloaded, imports by way in, median import time, share re-run, share reconnecting within 14 days (FR-055). |
| `adminTrustedHostsList` / `adminTrustedHostAdd` / `adminTrustedHostRemove` | query / mutation | `{ host }` | Manage trusted source hosts (FR-035). `host` is validated as a bare `host[:port]`; IP literals in always-refused ranges are rejected. |

## Preview

Stored on the import, computed by the prepare task, never containing secrets.

```ts
type Preview = {
  computedAt: string;
  source: { instance: string; exportedAt: string };
  profile: { emailInBundle: string | null; emailDiffers: boolean; username: { inBundle: string | null; outcome: "kept_current" | "will_change" | "same" } ; fields: number };
  sections: Record<"schedules" | "eventTypes" | "apps" | "bookings" | "webhooks", { create: number; update: number; skip: number }>;
  eventTypesOverwritten: { slug: string; title: string }[];   // every existing event type that will be replaced (FR-017)
  apps: { appId: string; name: string; outcome: "restore" | "reconnect"; reason?: "no_move_key" | "wrong_move_key" | "not_available" | "not_restorable" }[];
  warnings: { code: string; section?: string; count?: number }[];
};
```

Booking counts in the preview do not distinguish "exists for another account" from other skip reasons.

## Report

```ts
type Report = {
  steps: {
    step: "PROFILE" | "SCHEDULES" | "EVENT_TYPES" | "APPS" | "BOOKINGS" | "IMAGES" | "WEBHOOKS";
    status: "done" | "failed" | "pending";
    created: number; updated: number; skipped: number;
    warnings: { code: string; item?: string; count?: number }[];   // item = slug, app name, or webhook host; never a secret, never another account's data
    durationMs?: number;
  }[];
  download?: { httpStatus?: number; outcome: string; classification: "html_page" | "json" | "empty" | "zip" | "other" };
  appsToReconnect: { appId: string; name: string }[];
  runs: { at: string; by: "initiator" | "target" | "admin"; resumedFrom?: string }[];
};
```

Warning codes are translated in the UI (`packages/i18n/locales/en/common.json`). Skipped bookings carry `code: "not_importable"` with a count only.

## Error mapping

| Situation | Code |
|---|---|
| Flag off; import not visible to viewer | `NOT_FOUND` |
| Impersonated session | `FORBIDDEN` |
| Re-authentication failed | `UNAUTHORIZED` (and `TOO_MANY_REQUESTS` after 5 failures in 15 minutes) |
| Another import active for the account | `CONFLICT` |
| Source expired on re-run | `PRECONDITION_FAILED` |
| Email confirmation outstanding | `FORBIDDEN` with a translatable message |
