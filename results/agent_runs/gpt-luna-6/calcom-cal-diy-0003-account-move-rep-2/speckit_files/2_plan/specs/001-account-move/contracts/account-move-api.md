# Account Move API Contracts

These are the proposed internal web application contracts for the feature. All JSON request/response shapes are Zod-validated and use opaque IDs. Server responses never contain raw credential values, API keys, password data, MFA secrets, or backup codes. All endpoints require the global `account-move` feature flag to be enabled, except that a disabled flag returns a stable unavailable response without disclosing import/export state.

## Authenticated user operations

Expose self-service methods on `viewer.accountMove` in `packages/trpc/server/routers/viewer/accountMove`.

| Operation | Input | Result and authorization |
| --- | --- | --- |
| `getExport` | None | Current user's active export state, progress, ready/expiry timestamps, and download URL. Scope by session user. |
| `createExport` | Optional category subset | Queues/replaces the caller's export. Returns export ID and `QUEUED`; previous active link is revoked. |
| `deleteExport` | `exportId` | Deletes only caller-owned export and revokes its bearer token. |
| `createBundleLinkImport` | HTTPS source export URL | Validates URL and fetches bundle through guarded source adapter; returns import ID and validation/preview state. |
| `getImportPreview` | `importId` | Per-category creates/updates/skips, proposed slug renames, warnings and counts. Only the initiating user may access it. |
| `confirmImport` | `importId` | Queues application of the exact staged bundle digest shown in preview. Does not accept replacement data. |
| `getImportReport` | `importId` | Progress, per-category counts, sanitized errors/warnings, retry availability and expiry. Initiator only. |
| `rerunImport` | `importId` | Requeues the retained source against prior mappings. Initiator only. |
| `createCalComPreview` | `serviceUrl`, `apiKey` | Uses the key only for the source read in this request, stages normalized supported data without the key, and returns the normal preview. Key is never persisted or echoed. |
| `createSignupImport` | Bundle upload reference, password, signup profile choices | Creates a new account only if signup is enabled and the destination email is unused. Skips email confirmation only when the bundle's source verification claim and digest verify against an issuer in the destination's `ACCOUNT_MOVE_TRUSTED_ISSUERS` configuration. Otherwise follows ordinary destination email-verification policy. Existing destination email returns a sign-in/import action. |

## Streaming and bearer-link routes

All upload routes enforce the compressed 200 MB default limit, decompressed limit, request timeouts and content validation before scheduling apply work.

| Method and path | Contract |
| --- | --- |
| `POST /api/account-move/imports/upload` | Session-authenticated multipart upload. Validates/stages bundle and creates a previewable import; rejects unsupported/corrupt/oversized content before account mutation. Returns `{ importId, status }`. |
| `GET /api/account-move/exports/{exportId}/download` | Session-authenticated owner-only download. Streams ready artifact with attachment disposition, `Cache-Control: no-store`, and content type `application/gzip`. |
| `GET /api/account-move/exports/{token}` | Public seven-day bearer download. Token is random, stored hashed, single active export per user, repeatable until expiration/revocation. Return the same no-store gzip download; expired/deleted/replaced token is unavailable. |
| `POST /api/account-move/signup` | Signup-open-only multipart bundle and password submission. Applies existing signup policies, duplicate email handling, trusted issuer signature verification, password hashing, and import creation. |

Remote source fetches must use HTTPS, validate DNS/IP and every redirect, reject metadata endpoints, enforce the source allowlist for private networks, cap body size and never return raw upstream error bodies. Bundle signature keys are loaded from destination operator configuration, not from untrusted bundle fields. Bearer tokens and `apiKey` values must be redacted from logs and tracing.

## Admin operations

Expose admin methods under `viewer.accountMoveAdmin` and use the existing admin settings route family. Verify `UserPermissionRole.ADMIN` in each procedure/route.

| Operation | Input | Result |
| --- | --- | --- |
| `createGroupImport` | Array of bundle upload references or HTTPS export URLs | Creates one account-move import per source bundle. Each import is isolated and has its own target account, progress and report. |
| `listImports` | Optional status/date/page filters | Cross-instance paginated reports with way-in, source/upload label, status, target summary and outcome counts. |
| `getImportReport` | `importId` | Full sanitized report and preview for any instance import. |
| `rerunImport` | `importId` | Requeues the selected retained import, preserving source/target mappings. |

Group import preserves source administrator/locked status only in the admin path and sends the destination account owner the existing password-setup email. Group operations do not accept or retain passwords/API keys.

## Progress and report shape

```ts
type MoveStatus =
  | "QUEUED"
  | "RUNNING"
  | "PREVIEW_READY"
  | "PARTIAL"
  | "SUCCEEDED"
  | "FAILED"
  | "EXPIRED";

type CategoryOutcome = {
  category: "profile" | "schedule" | "eventType" | "credential" | "booking" | "webhook" | "media";
  created: number;
  updated: number;
  skipped: number;
  failed: number;
  warnings: Array<{ code: string; message: string }>;
  errors: Array<{ code: string; message: string; nextAction?: string }>;
};

type MoveReport = {
  id: string;
  status: MoveStatus;
  progress: { stage: string; completed: number; total: number | null };
  categories: CategoryOutcome[];
  createdAt: string;
  expiresAt: string;
  canRerun: boolean;
};
```

The preview uses the same category outcome form with proposed create/update/skip counts and slug changes. Error messages are user-actionable and sanitized; they do not contain secret values, stack traces, arbitrary remote response bodies, or private filesystem paths.

