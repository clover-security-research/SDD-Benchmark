# Contract: Normalised inbound email (internal)

Produced by each provider adapter, validated with Zod, and stored as the Tasker payload.

```ts
type InboundEmail = {
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "DIRECT";
  providerMessageId: string;            // idempotency key
  messageId: string | null;             // RFC Message-ID
  inReplyTo: string | null;
  references: string[];
  from: { email: string; name: string | null };
  to: string[];                         // envelope + header recipients, lowercased
  subject: string;
  text: string | null;
  html: string | null;
  attachmentCount: number;
  headers: Record<string, string>;      // lowercased names, used for auto-reply detection
  auth: { spf: "pass"|"fail"|"none"|"unknown"; dkim: "pass"|"fail"|"none"|"unknown"; dkimDomain: string|null; routeTrusted: boolean };
  receivedAt: string;                   // ISO
};
```

Invariants: identical logical replies via the four providers yield equal values for `from`, `to`, `subject`, `text` (US8-1). Bodies are capped at 1 MB before parsing. Bodies are never logged.
