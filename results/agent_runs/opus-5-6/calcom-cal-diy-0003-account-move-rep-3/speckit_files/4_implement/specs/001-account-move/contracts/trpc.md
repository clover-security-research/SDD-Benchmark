# Contract: tRPC Router `viewer.accountMove`

Router: `packages/trpc/server/routers/viewer/accountMove/_router.ts`. Endpoint: `apps/web/pages/api/trpc/accountMove/[trpc].ts`, registered in `ENDPOINTS` (`packages/trpc/react/shared.ts`). Handlers only map DTOs. Every procedure returns `NOT_FOUND` when the feature is off.

| Procedure | Access | Input | Output |
|---|---|---|---|
| `getExport` (query) | user | none | `ExportDto \| null` |
| `deleteExport` (mutation) | user | none | `void` |
| `getImport` (query) | starter, target, admin | `{ importId }` | `ImportDto` |
| `listMyImports` (query) | user | none | `ImportSummaryDto[]`, last 30 days |
| `discardImport` (mutation) | starter, target, admin | `{ importId }` | `void`; removes file and link, 409 while running |
| `getSignupImport` (query, public) | staging cookie | `{ importId }` | `SignupImportDto` |
| `admin.listImports` (query) | admin | `{ cursor?, limit ≤ 100, status?, wayIn? }` | `{ items: AdminImportDto[], nextCursor }` |
| `admin.getBatch` (query) | admin | `{ batchId }` | `BatchItemDto[]` |

For `ADMIN` imports, `getImport`, `listMyImports` and `discardImport` exclude the target user (FR-041).

## DTOs

```ts
type ExportDto = {
  id: string;
  status: "PENDING" | "BUILDING" | "READY" | "FAILED";
  sizeBytes: number | null;
  createdAt: string;
  expiresAt: string;
  bundleLink: string | null; // only when READY; null while impersonated
};

type ImportDto = {
  id: string;
  wayIn: "SETTINGS" | "SIGNUP" | "ADMIN" | "CALCOM";
  status: "PREPARING" | "AWAITING_CONFIRMATION" | "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED";
  source: { kind: "UPLOAD" | "LINK" | "CALCOM"; display: string | null };
  failure: { code: string; httpStatus: number | null } | null;
  preview: PreviewDto | null;
  report: ReportDto | null;
  canRerun: boolean;
  rerunNeeds: ("source" | "moveCode" | "calcomKey")[];
  expiresAt: string;
};

type PreviewDto = {
  sha256: string;
  username: { current: string | null; fromBundle: string | null; willChange: boolean };
  sections: { section: string; create: number; update: number; skip: number }[];
  eventTypeConflicts: { slug: string; title: string; suggestedSlug: string }[];
  apps: { slug: string; name: string; outcome: "restore" | "keep_existing" | "reconnect" | "not_available" }[];
  hasConnections: boolean; // ask for the move code
  warnings: WarningDto[];
};

type ReportDto = {
  steps: { step: string; status: "PENDING" | "DONE" | "FAILED"; created: number; updated: number; skipped: number; warnings: WarningDto[] }[];
  appsToReconnect: { slug: string; name: string; installPath: string }[];
};

type WarningDto = { code: string; item?: string; params?: Record<string, string | number> };

type SignupImportDto = Pick<ImportDto, "id" | "status" | "failure"> & {
  name: string | null; email: string | null; username: string | null; usernameAvailable: boolean;
  preview: PreviewDto | null;
};

type AdminImportDto = Omit<ImportDto, "preview"> & {
  startedBy: { id: number; name: string | null } | null;
  target: { id: number; name: string | null; email: string } | null;
  adminGrantedBy: { id: number; name: string | null } | null;
  createdAt: string;
};

type BatchItemDto = {
  importId: string; status: ImportDto["status"]; failure: ImportDto["failure"];
  name: string | null; email: string | null; username: string | null;
  conflicts: ("EMAIL_EXISTS" | "DUPLICATE_IN_BATCH" | "USERNAME_TAKEN")[];
  claimsAdmin: boolean; claimsLocked: boolean; sha256: string | null; hasConnections: boolean;
};
```

No DTO contains the move code, a connection, an encrypted field, a link secret (except `bundleLink` for its owner), an API key, or the host of a conflicting booking.
