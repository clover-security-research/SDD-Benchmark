Completed the [Email to Outline implementation plan](specs/001-email-to-outline/plan.md) for Spec Kit feature `001-email-to-outline` in the detached checkout.

The plan includes [research decisions](specs/001-email-to-outline/research.md), the [data model](specs/001-email-to-outline/data-model.md), [application contracts](specs/001-email-to-outline/contracts/application.md), [mail contracts](specs/001-email-to-outline/contracts/mail.md), and a [validation quickstart](specs/001-email-to-outline/quickstart.md). I verified the document links and stopped after Phase 1.

One deployment dependency matters for the beta. To guarantee a single confirmation after an ambiguous SMTP handoff, the outbound relay must deduplicate submissions or support checking whether a submission succeeded.