# Contract: Inbound email

Background: [research.md](../research.md) R9 and R11–R14.

## Endpoints

All accept `POST` only and live under `/api/webhooks/inbound-email/`.

| Path | Body | Proof |
|---|---|---|
| `postmark` | JSON | `Authorization: Basic …` |
| `mailgun/json` | JSON | `X-Mailgun-Timestamp`, `X-Mailgun-Signature` |
| `sendgrid` | multipart, raw MIME in the `email` field | `X-Twilio-Email-Event-Webhook-Timestamp`, `X-Twilio-Email-Event-Webhook-Signature` |
| `mail-server` | `message/rfc822` | headers below |

## Responses

| Status | Meaning | Stored |
|---|---|---|
| 200 `{"status":"accepted"}` | Saved and queued | Yes |
| 200 `{"status":"duplicate"}` | Seen before, including a replay. Not stored or processed again | No |
| 400 | Proof is valid but the content cannot be read | No |
| 401 | Proof missing, wrong or expired, **or** method not configured | No |
| 413 (Mailgun: 406) | Larger than 40 MB | No |
| 500 | Could not be saved; the sender should retry | No |

Rules:

- An unconfigured method answers exactly like a wrong credential, so it does not reveal the instance's setup.
- The response never says whether a booking or address was matched.
- Order: configured → size → proof → parse → store → queue. Postmark's credentials are checked before the body is read.
- If a duplicate is still `QUEUED` but has no task (an earlier failure between the two steps), the task is created again.

## Mail server signature

| Header | Value |
|---|---|
| `X-Cal-Inbound-Timestamp` | Unix seconds; accepted within 5 minutes |
| `X-Cal-Inbound-Nonce` | 32 hex characters, new for each attempt |
| `X-Cal-Inbound-Sender` | envelope sender; empty for bounces |
| `X-Cal-Inbound-Recipients` | envelope recipients, comma-separated |
| `X-Cal-Inbound-Signature` | `v1=` + hex HMAC-SHA256 |

Signed string, joined by line feeds: `v1`, timestamp, nonce, sender, recipients, hex SHA-256 of the body.

## Normalised email

Every method produces this shape before anything is stored:

```ts
type NormalizedInboundEmail = {
  provider: "POSTMARK" | "MAILGUN" | "SENDGRID" | "MAIL_SERVER";
  deliveryKey: string;
  envelopeFrom: string | null;
  envelopeRecipients: string[];
  from: { email: string; name: string | null }[];
  headerRecipients: string[];
  subject: string;
  messageId: string | null;
  references: string[];
  text: string | null;
  html: string | null;
  attachmentCount: number;
  automaticReplyHeaders: Record<string, string>;
  authResults: { spf?: string; dkim?: string; dmarc?: string } | null;
};
```

`deliveryKey` is a hash of the provider name plus Postmark's `MessageID`, or, for the others, the Message-ID, envelope recipients and content hash.

## Delivery script

`scripts/inbound-email/deliver.mjs --url <endpoint> --secret-file <path> --sender <address> --recipient <address>…`

Without `--sender` or `--recipient`, the environment variables `SENDER` and `RECIPIENT` are used, which Exim sets.

| Exit code | When | Effect in Postfix and Exim |
|---|---|---|
| 0 | 200 | Delivered |
| 75 | network error, 401, 429, 5xx | Queued and retried |
| 69 | 400, 413 | Bounced |
| 78 | secret file missing or readable by everyone | Configuration error |

The script never prints the secret or message content.
