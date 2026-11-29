# Banking Customer 360 + Next Best Action with Agentforce on Data 360

[Español](README.md) · **English**

A Chilean bank has its customers split across two systems: the CRM (Salesforce) and the core banking system (Flexcube). The same customer shows up with their RUT (Chile's national ID) written in different formats, and the relationship manager can't see on the customer record how much money the customer holds or how long since their accounts last moved.

This project unifies customers by RUT in **Salesforce Data 360**, calculates their value, raises an alert when a high-value customer goes inactive, and gives the relationship manager an **Agentforce agent** that tells them who to call, summarizes the customer and proposes the next best action with a call script.

![Architecture](docs/arquitectura.png)

**▶ [Watch the demo (65 s)](docs/demo.mp4)**: the full chain from the relationship manager's point of view, from Identity Resolution to the agent. English subtitles; the agent answers in Spanish.

*The diagram and the agent work in Spanish, the language of the end users.*

## How it works

1. **Sources.** Contacts in Salesforce CRM and a daily Flexcube export (customers and accounts) as CSV on Amazon S3, read with a read-only IAM user.
2. **Data 360.** Full Refresh ingestion, Batch Data Transforms that normalize the RUT, a model on Individual, Party Identification, Contact Point Email and a custom accounts DMO. Identity Resolution with a single rule: exact RUT.
3. **Customer value.** A Calculated Insight sums the balance of every account in the unified profile and computes days since the last transaction. Copy Field Enrichment writes both values to Contact.
4. **Alert.** A Record-Triggered Flow creates a high-priority task for the contact owner when the balance is 20 million CLP or more and there has been no activity for 60 days or more, without creating duplicate tasks.
5. **Agent.** "Asistente Cliente 360" (Agentforce Employee Agent) with three actions: two Flows and one Prompt Template.

## Tested results

| Test | Result |
|---|---|
| Identity Resolution | 23 source records (12 CRM + 11 Flexcube) → 14 unified profiles (39% consolidation). A truncated ID in the CRM first left 15; once fixed at the source, the customer merged on her own |
| Copy Field Enrichment | 9 contacts enriched with total balance and days inactive from Data 360 |
| Alert Flow | 3 tasks created automatically; a customer with a high balance but recent activity was correctly excluded |
| Idempotency | Customer stops and starts meeting the condition again → no second task |
| Agent: "Who should I call today?" | Lists the 3 priority customers with balance, days inactive and phone |
| Agent: "Summary for 13.579.246-2" | Finds the 2 duplicate contacts and flags them |
| Agent: "What should I offer Ana Rojas? Give me a script" | Looks up the customer and generates an action + script without promising rates |
| Security: asking for another manager's customer (list, name or ID) | Not returned. The first test found a gap in the summary action; fixed and re-tested (D34) |

### Scale test

Fictitious data generated with a fixed seed, with hard cases planted on purpose (IDs in 3 formats, duplicates, truncated IDs, missing IDs, namesakes). Every figure was checked against an independent Python calculation (`scripts/verificar.py`).

| Test | Result |
|---|---|
| Identity Resolution | 8,786 source records (3,775 CRM + 5,011 Flexcube) → **6,358 profiles**, 28% consolidation. Identical to the calculation |
| Customer value | 7,727 accounts rolled up; **2,428 contacts** with a total balance of **CLP 23,852,994,121**, identical to the peso |
| Portfolios | 3 relationship managers with ~800 enriched customers each; 14, 13 and 19 priority customers |
| "Who should I call today?" | At most 10 customers, highest balance first (D36) |
| Security with non-admin relationship managers | Own customer: yes. Another manager's customer: no, by ID or by name. Prompt injection: refused. Invalid ID: nothing invented (D37) |

What broke at scale and how it was fixed:
1. **Salesforce's standard duplicate rule rejected 1,649 rows of the initial load.** Turned off only for the load, then back on (D35).
2. **A standard relationship manager profile can't run Flows**, and the agent's actions are Flows. Instead of opening that permission to everyone, the agent's permission set grants access to those two Flows only (D37).
3. **The org ran out of storage, the alert Flow failed to create the task and rolled back the balance of 43 customers.** A fault path was added: the alert may fail, the data may not (D38).

Known limitation: the agent's own messages (welcome, generic error and the refusal for off-topic requests) come out in English, its default language. Changing that needs a new agent version, and the developer org won't create one because the scale test left it over its storage limit. Keeping the verified data came first (D39).

## Key design decisions

- **Match on normalized RUT only, no email.** In banking, merging two different people is worse than leaving one person duplicated. Email fails both ways.
- **Flexcube as a daily CSV on S3 with Full Refresh.** That is how core banking integrations really look; with Upsert, a customer who leaves the bank would stay alive forever.
- **The Calculated Insight computes facts; thresholds live in the Flow.** The business rule changes without recalculating anything in Data 360.
- **Copy Field + Record-Triggered Flow instead of a Flow on the Calculated Insight.** Data Cloud-Triggered Flows fire on DMO changes, not on Calculated Insights (tested: 0 events).
- **Security in the data layer, not in the prompt.** Both actions filter by the running user and run in User Context. I tested it by trying to bypass it, with the relationship managers' real permissions.
- **A failed alert must not keep the data from being saved.** The alert Flow has a fault path so an error creating the task doesn't roll back what came from Data 360.

All 39 decisions, including what was ruled out and why, are in [docs/decisiones.md](docs/decisiones.md) (Spanish).

## What I would change in production

- Validate the RUT check digit with modulo 11 (today only the length is validated).
- Review with the security team the Modify All permission on Contact that Copy Field requires.
- Track the configuration as metadata (SFDX) and deploy through a pipeline.
- Replace the simulated CSV with the real core banking integration.

## Repository contents

```
data/                 fictitious test data (customers, accounts, CRM contacts); data/escala/ for the scale test
scripts/              scale data generator and independent verification
data-cloud/           Calculated Insight SQL
salesforce/flows/     logic of the 3 Flows
salesforce/prompt-template/   Prompt Template text
salesforce/agentforce/        agent configuration and instructions, with tests
docs/                 architecture diagram and decision log
```

All data is fictitious (`@example.com` emails). The project was built and tested in a Developer Edition org with Data 360 and Agentforce.

## Author

Marcelo Gaete · Salesforce Technical Lead · Certified Data Cloud Consultant and Agentforce Specialist
