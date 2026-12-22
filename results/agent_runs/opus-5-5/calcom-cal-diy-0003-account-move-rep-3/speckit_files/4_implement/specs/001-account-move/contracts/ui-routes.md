# Contract: UI Routes and Background Tasks

## Pages (App Router, `apps/web/app/(use-page-wrapper)/settings/...`)

Permission checks go in `page.tsx`, never in `layout.tsx` (CLAUDE.md). Each page returns `notFound()` when the `account-move` flag is off. View components live in `apps/web/modules/account-move/views/`. All strings are `t()` keys added to `packages/i18n/locales/en/common.json` with the prefix `account_move_*`.

| Path | Guard (page.tsx) | View | Spec |
|---|---|---|---|
| `/settings/my-account/move-account` | session | `move-account-view.tsx`: export status, Create/Download/Copy link/Delete, one-time passphrase panel, download log | US1, FR-003–FR-017, FR-052 |
| `/settings/my-account/import` | session | `import-view.tsx`: upload/link/Cal.com tabs → preview table → passphrase → confirm; list of past imports | US2, US3, US6 |
| `/settings/my-account/import/[importId]` | session + visibility rule (FR-049) | `import-report-view.tsx`: per-step counts, warnings, conflicts, apps, failed downloads, **Re-run** | FR-032, FR-049 |
| `/settings/admin/users/import` | `role === ADMIN` | `admin-import-view.tsx`: multi-upload/links → per-bundle preview with "grant instance admin" checkbox → confirm → per-bundle outcomes | US5 |
| `/settings/admin/account-moves` | `role === ADMIN` | `admin-account-moves-view.tsx`: DataTable (`packages/features/data-table`) of all imports; row → report; Re-run | US7 |
| `/signup` (existing) | unchanged | `signup-view.tsx` gains a "Moving from another Cal.diy or Cal.com? Bring your account." entry, shown when `public.signupAvailability.enabled`. It opens an inline step: upload/link → preview (name, username/variant) → password → submit | US4 |

Settings navigation: add "Move account" and "Import" entries under *My account*, and "Import accounts" and "Account moves" under *Admin*. Each entry is shown only when the flag is on (the navigation already supports flag-gated items).

## Emails (`packages/emails/templates/`)

| Template | Trigger | Content constraints |
|---|---|---|
| `account-export-ready-email.ts` | Export READY or FAILED (FR-005) | Link to `/settings/my-account/move-account`. **No** bundle link, token or passphrase (FR-016) |
| existing `forgot-password-email` (reused) | Admin import account creation (FR-044) | Uses the existing reset flow and expiry |
| existing verification email (reused) | Sign up by import when `email-verification` is on (FR-037) | unchanged |

No email is sent to attendees by an import (FR-028).

## Tasker task types (`packages/features/tasker/tasker.ts` + `tasks/index.ts`)

| Type | Payload (Zod) | `referenceUid` | Behaviour |
|---|---|---|---|
| `accountMoveExport` | `{ exportId: string }` | `exportId` | Appends the profile, schedules, event types, bookings and webhooks sections to the blob, writes the manifest, marks READY, sends the email. On error marks FAILED and sends the failure email. `maxAttempts: 3` |
| `accountMoveImport` | `{ importId: string }` | `importId:<runCount>` | Acquires `runLockUserId`, runs the steps from the first one not yet succeeded, writes the report after each step, releases the lock. `maxAttempts: 1`, because a failure becomes FAILED with Re-run available |
| `accountMoveCleanup` | `{ kind: "export" \| "importSource" \| "staging" \| "linkToken", id: string }` | `kind:id` | Scheduled at the expiry time. Idempotent deletes and nulling (FR-017, FR-034) |

Cal.com conversion is **not** a task (research R16).
