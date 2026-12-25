# Contract: Import and Export Files

UTF-8 CSV, comma-separated, header row first. Every text cell in an export passes through `sanitize_csv_value`.

## Timesheet import

At most 1 MB and 500 lines. Header names are case-insensitive.

| Column | Required | Content |
|---|---|---|
| `date` | yes | `YYYY-MM-DD` within the selected week |
| `work_item` | yes | Link, identifier or ID |
| `duration` | yes | Same grammar as the app |
| `description` | no | ≤ 2,000 characters |
| `billable` | no | `true`/`false`/`yes`/`no`; blank uses the project default |

Response: `{"created", "skipped", "failed", "lines": [{"line", "status": "created" | "duplicate" | "failed", "code"?, "message"?}]}`. Lines are independent. An approved week refuses the whole file.

## Billing export

One file per currency: `billing-{scope}-{YYYY-MM}-{CUR}.csv`. Only approved, billable entries dated in the month.

**CSV**: `Date, Person, Project, Work item, Title, Description, Hours, Rate, Amount, Currency, Approved by, Self-approved`

**Xero** (sales invoice import): `*ContactName, *InvoiceNumber, *InvoiceDate, *DueDate, *Description, *Quantity, *UnitAmount, *AccountCode, *TaxType`
- Contact = client, or the project name if it has none. Invoice number = `PLANE-{YYYYMM}-{first 8 characters of export ID}-{CUR}`. Both dates = last day of the month. Description = date, person, work item, description, approver (and "self-approved"). Account code and tax type are blank.

## Payout export

One file per currency: `payout-{YYYY-MM}-{CUR}.csv`. Approved entries, billable or not, of people paid by the hour.

`Person, Email, Date, Project, Work item, Hours, Cost rate, Amount, Currency, Approved by, Self-approved`, followed by one subtotal line per person.

## Shared rules

- Hours have 4 decimals. Amount = `minutes × rate / 60`, rounded half-up to 2 decimals per line; totals are sums of lines.
- Entries without a rate go to `…-missing-rate.csv` with blank rate and amount. They are counted, and never marked sent.
- Entries already in a sent export of the same kind are left out and counted.
