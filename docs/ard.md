# Architecture Requirements Document (ARD)

## Document Metadata

- **Product/Application:** Enterprise Gym Management System
- **Version:** 1.0

---

## 1. Architecture Summary

**FEAT-001 — Unified Gym Management** is one web application with three role-specific portals and one system of record for a single gym business operating multiple branches. React provides the browser experience, a modular FastAPI application enforces business rules, and a separate worker from the same codebase handles durable background work. Both processes use one managed PostgreSQL database. Managed providers handle identity, hosted checkout, email, and monitoring without becoming alternate sources for gym operations.

The first release pilots all three portals at one branch. The architecture prioritizes consistent membership, payment, and attendance records because those are the records staff currently reconcile by hand. Managers drill into report totals from the same records used by operational screens. A payment redirect, pending refund, or unverified browser action never substitutes for a confirmed outcome. Expansion follows acceptance of daily workflows and evidence of at least a 50% reduction in weekly reconciliation time.

## 2. Architecture Drivers

- PRD-FR-001, PRD-FR-002, PRD-NFR-001 — Route four roles into three portals and enforce ownership, role, and branch scope on protected reads and writes.
- PRD-FR-003, PRD-FR-004, PRD-FR-005, PRD-FR-006, PRD-NFR-002 — Support manual renewals, hosted checkout, invoices, offline collections, and manager-authorized refunds without duplicate effects or card-data handling.
- PRD-FR-007, PRD-FR-008, PRD-FR-009, PRD-NFR-004 — Enforce booking capacity, distinguish branch check-ins from class attendance, and tie commissions to delivered classes. Keep member lookup usable without a camera.
- PRD-FR-010, PRD-FR-011 — Support branch-scoped lead follow-up, in-portal updates, and automated pre-expiry reminders.
- PRD-FR-012, PRD-FR-013, PRD-NFR-003, PRD-NFR-005 — Keep reports fresh on refresh and make changes, exceptions, and retries traceable.
- PRD-FR-014, PRD-NFR-006 — Reconcile migrated opening records and approve applicable obligations before live data or payments are enabled.
- CON-001 through CON-005 — Web only, one business with multiple branches, plan-based member access, separate employee authorization, manual renewals, readiness-driven launch, and jurisdiction-specific obligations to be confirmed.

## 3. Architecture Principles

1. Use one authoritative record per business fact; derive operational reports from committed records rather than maintaining parallel totals.
2. Apply permissions and business invariants on the server. Treat repeated requests and delayed external outcomes as normal conditions, not as permission to repeat a business effect.
3. Reuse established repository and platform patterns where appropriate.
4. Keep presentation, orchestration, domain, integration, and persistence concerns separated.

## 4. System Context

### 4.1 Actors

- **Member** — Views their membership, pays or renews, sees invoices and refund status, books classes, displays a QR code, and reads notifications.
- **Front-desk employee** — Verifies members at authorized branches, records check-ins and offline payments, and uses authorized scheduling and roster tools.
- **Trainer** — Uses assigned-class rosters, records delivery or class attendance as authorized, and views their own commissions.
- **Manager** — Administers authorized branches, employees, plans, and leads; reviews finances, initiates refunds, approves commissions, records payouts, and inspects audit records.
- **Technical responder** — Investigates service, integration, and job alerts; informs the pilot manager when branch operations are affected.
- **Designated cutover staff** — Verify imports and route changes to shared records through the new platform during the pilot.

### 4.2 External Systems

| ID | System | Purpose | Interface | Owner |
|---|---|---|---|---|
| EXT-001 | Managed identity provider | Member and staff sign-in and staff MFA | Browser redirect and identity protocol; proposed OIDC | Identity vendor operates service; gym access administrator owns configuration |
| EXT-002 | Hosted payment provider | Checkout, authoritative payment and refund outcomes, and provider references | Hosted browser checkout, authenticated events, REST status and refund operations | Payment vendor operates service; gym finance owns merchant configuration |
| EXT-003 | Managed email service | Pre-expiry reminder delivery and delivery status | Provider send and status interface | Email vendor operates service; gym owns sending policy and configuration |
| EXT-004 | Legacy gym system | Source export for migration and lookup of older payment and attendance records | Controlled file export; historical lookup stays outside the new platform | Gym management owns records and source sign-off |
| EXT-005 | Managed monitoring | Operational telemetry, alert routing, and incident visibility | Telemetry ingestion and alert delivery | Monitoring vendor operates service; technical responder owns alerts and runbooks |

## 5. Technology Stack

| Layer | Technology | Version/Constraint | Rationale |
|---|---|---|---|
| Frontend | React | Use the repository-supported React stack | Standard frontend technology stack for generated applications. |
| Backend | FastAPI | Use the repository-supported FastAPI stack; API and worker share a codebase | Standard backend API technology stack for generated applications. |
| Data | Managed PostgreSQL | One authoritative database per environment; major version TBD (ARC-OQ-001) | Transactions and constraints protect linked business changes; durable jobs need no separate broker. |
| Hosting | Managed cloud application hosting and managed PostgreSQL | Separate web/API and worker processes; provider and region TBD (ARC-OQ-001) | Suits small-business operations while allowing interactive and background workloads to run independently. |
| Identity and integrations | Managed identity, hosted payment, managed email, and managed monitoring | Products and provider contract versions TBD (ARC-OQ-001, ARC-OQ-002) | Keeps credential, card-entry, delivery, and alerting infrastructure outside the gym application. |

## 6. Logical Architecture

### 6.1 Components

Repository areas below are logical; exact paths are TBD in ARC-OQ-009.

#### COMP-001 — React Web Application

- **Responsibility:** Serve the Member, Front-Desk & Trainer, and Management portal routes; present role-specific views and accessible forms; display and scan QR codes with staff lookup fallback.
- **Inputs:** User actions, camera scan tokens, identity redirects, and API responses.
- **Outputs:** API requests and browser views of confirmed, pending, failed, or unavailable outcomes.
- **Dependencies:** COMP-002, EXT-001, EXT-002 for hosted redirects.
- **Repository Area:** Frontend; `TBD`.

#### COMP-002 — Modular FastAPI Application

- **Responsibility:** Enforce authorization and business rules. Maintain logical modules for identity and branches, membership and finance, classes and attendance, commissions, leads, notifications, reports and audit, and imports.
- **Inputs:** Authenticated browser requests, payment events, and authorized import files.
- **Outputs:** Transactional state changes, audit entries, invoices and reports, pending work, and actionable errors.
- **Dependencies:** COMP-004, EXT-001, EXT-002.
- **Repository Area:** Backend API and shared domain modules; `TBD`.

#### COMP-003 — Scheduler and Background Worker

- **Responsibility:** Schedule and run renewal reminders, payment/refund reconciliation, and approved retention work. Retry recoverable failures and surface unresolved work.
- **Inputs:** Durable jobs, current record state, integration responses, and approved schedules and policies.
- **Outputs:** Provider requests, confirmed state changes through shared domain rules, job outcomes, and operational telemetry.
- **Dependencies:** COMP-004, shared domain modules from COMP-002, EXT-002, EXT-003, EXT-005.
- **Repository Area:** Backend worker and scheduler; `TBD`.

#### COMP-004 — PostgreSQL System of Record

- **Responsibility:** Store operational records, job state, and audit history; enforce relationship, uniqueness, and transaction invariants.
- **Inputs:** Scoped queries and writes from the API and worker.
- **Outputs:** Committed records, report inputs, and durable work claims.
- **Dependencies:** Managed database backups, monitoring, and private service connectivity.
- **Repository Area:** Backend schema and migrations; `TBD`.

### 6.2 Data Flow

1. **Sign-in and routing:** The browser redirects to EXT-001. The API maps the verified identity to a local account and checks current account state, role, branch assignments, and ownership. Portal routing does not grant authority.
2. **Renewal and refunds:** The API records a pending renewal intent before starting checkout. A verified provider outcome, received by event or recovered by status lookup, flows through the same domain transition. Confirmation commits the payment, invoice, funded term, and required audit entry together. A manager refund request reserves the requested refundable amount before submission; provider confirmation records the refund and revokes only its linked term once confirmed refunds total the original payment. Pending or failed refunds do not revoke access.
3. **Offline finance:** Front desk posts a separately identified offline collection against an obligation. The payment, balance application, and audit entry commit together. Corrections add a linked adjustment rather than rewriting the original. Opening balances are obligations, not revenue collected in the pilot.
4. **Bookings, attendance, commissions:** Booking capacity and uniqueness are enforced in the booking transaction. QR scan and manual lookup use the same branch and current membership eligibility rules. Gym visits and roster attendance are separate. Recording class delivery creates one commission for the delivering trainer; approval and recording an external payout are separate transitions.
5. **Reminders and operations:** The scheduler creates uniquely keyed jobs. Before sending a reminder, the worker rechecks the term, renewal status, and approved delivery policy. Committed booking and finance changes become visible in the Member Portal. Reports query committed, permission-scoped records on refresh and link back to supporting records.
6. **Cutover:** Staff stage and reconcile legacy exports, approve exceptions and opening totals, and activate the imported dataset. Designated staff route changes to migrated shared records through the new platform without dual entry; historical lookup stays in the legacy system.

## 7. Architecture Decisions

### ARD-DEC-001 — Modular Application and Managed Hosting

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-012, PRD-NFR-005

**Decision:** Deploy one React web application with role-specific routes and one modular FastAPI API. Run a separate worker from the same codebase. Use managed application hosting and a managed database; no cloud provider is mandated.

**Rationale:** Shared rules and fewer deployed services simplify cross-portal changes and pilot support.

**Consequences:** The portals share a release and API failure boundary. Long-running jobs can be operated separately, and domain code remains reusable by both processes.

**Alternatives Considered:** Separate portal deployments or independent domain services add coordination without a demonstrated pilot need. Self-managed hosting adds operational work.

### ARD-DEC-002 — PostgreSQL, Transactional Work, and Report Freshness

- **Status:** Accepted for database and job model; transaction and reporting design specified here as the implementation approach.
- **Related Requirements:** PRD-FR-004, PRD-FR-006, PRD-FR-007, PRD-FR-009, PRD-FR-012, PRD-NFR-003, PRD-NFR-005

**Decision:** Use managed PostgreSQL as the sole operational system of record. Store durable jobs in PostgreSQL; use retryable, reclaimable job claims and unique job keys. Commit business state, associated audit entries, and dependent work together when created by the same command. Read operational reports from committed records without an overnight reporting pipeline.

**Rationale:** Related records remain consistent across portals and exceptions can be traced without synchronizing multiple databases.

**Consequences:** Job polling, report reads, and interactive writes share database capacity. Monitor contention and validate the mixed pilot workload. A job may execute again after interruption, so effects must be idempotent.

**Alternatives Considered:** MySQL was not selected. A managed queue or separate reporting store introduces additional consistency and operational work for the pilot.

### ARD-DEC-003 — Managed Identity with Local Access Authority

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-NFR-001

**Decision:** Use one managed identity provider for members and staff, require staff MFA, and keep gym permissions and active status in the application.

**Rationale:** Authentication is delegated without handing off branch, role, or record-level decisions.

**Consequences:** The API must enforce the current local account state on the next protected request, even when an external identity session remains valid.

**Alternatives Considered:** Application-managed credentials add recovery and MFA duties; separate staff and member providers add integration work without a stated requirement.

### ARD-DEC-004 — Hosted Payments with Automated Recovery

- **Status:** Accepted
- **Related Requirements:** PRD-FR-003, PRD-FR-004, PRD-FR-006, PRD-FR-012, PRD-NFR-002, PRD-NFR-005

**Decision:** Select a provider with hosted checkout, authenticated payment and refund events, outcome lookup, and a sandbox. Automatically look up unresolved transactions and flag persistent discrepancies for finance review. Preserve offline collections as a separate transaction type.

**Rationale:** Lost or delayed events should not force front-desk staff to reconcile every transaction manually.

**Consequences:** Unconfirmed items remain pending; repeated events and lookup results must converge without duplicate business effects. Discrepancy timing and provider choice remain open.

**Alternatives Considered:** Staff-triggered lookups and manual provider-report matching leave routine recovery dependent on staff intervention.

### ARD-DEC-005 — Email Reminders and In-Portal Updates

- **Status:** Accepted
- **Related Requirements:** PRD-FR-011, PRD-NFR-005, PRD-NFR-006

**Decision:** Use one managed email service for automated renewal reminders and the Member Portal for operational updates. Track attempts and delivery outcomes without treating an unconfirmed send as delivered.

**Rationale:** One external channel supports renewal outreach without introducing multiple delivery policies and integrations.

**Consequences:** Email sending depends on approved timing and consent rules. Select a provider integration that can deduplicate sends or resolve ambiguous send outcomes before retrying.

**Alternatives Considered:** SMS or multi-channel delivery adds another external dependency and policy surface not selected for pilot.

### ARD-DEC-006 — One Write Authority at Pilot Cutover

- **Status:** Accepted
- **Related Requirements:** PRD-FR-005, PRD-FR-012, PRD-FR-014

**Decision:** Make the new platform authoritative for migrated memberships, opening balances, and new pilot transactions. Route changes to those shared records through designated staff. Keep older payments and attendance in the legacy system.

**Rationale:** Two writable versions of a membership or balance would recreate the reconciliation problem.

**Consequences:** Non-pilot branches need a documented handoff for shared records. Reporting attribution and the pilot branch remain to be approved.

**Alternatives Considered:** Legacy-first authority leaves routine manual reconciliation; dual-write synchronization adds conflict risk.

### ARD-DEC-007 — Policy-Driven Retention

- **Status:** Accepted
- **Related Requirements:** PRD-FR-013, PRD-NFR-004, PRD-NFR-006

**Decision:** Configure retention per data category; schedule approved archival or deletion with preservation safeguards. Keep deletion inactive until policy and protected-record handling are approved.

**Rationale:** Different categories may have different privacy, financial, and audit obligations.

**Consequences:** Retention actions require restricted operator access and audit evidence; backup expiry and restored-data handling follow the approved policy.

**Alternatives Considered:** Manual-only retention relies on repeated operator action and was not selected.

### ARD-DEC-008 — Isolated Environments, Monitored Pilot, and Safe Outages

- **Status:** Accepted
- **Related Requirements:** PRD-FR-001, PRD-FR-008, PRD-NFR-004, PRD-NFR-005, PRD-NFR-006

**Decision:** Separate development, acceptance, and production. Use managed monitoring with a named technical responder and notify the pilot manager for branch-impacting issues. Pause system check-ins during outages, refer admission decisions to the branch manager, and show no unverified success. Agree on downtime, data-loss, and workload targets before readiness testing and verify recovery by restore drill.

**Rationale:** The pilot needs realistic rehearsal without live data exposure, clear incident ownership, and no false confirmation at the desk.

**Consequences:** An outage can interrupt routine admission. The manager's admission decision is not itself a confirmed system check-in.

**Alternatives Considered:** Shared non-production, dashboard-only monitoring, and alternate attendance logging during outages were not selected.

## 8. API and Integration Architecture

Application routes and schemas below are proposed contracts. Provider-specific bindings are finalized after selection (ARC-OQ-002). Browser write commands identify the resource and intended action; the server derives actor and scope and validates any selected branch.

### ARD-API-001 — Portal and Operations API

- **Type:** REST
- **Operation/Topic:** `/api/v1/me`, `/api/v1/memberships`, `/api/v1/classes`, `/api/v1/check-ins`, `/api/v1/finance`, `/api/v1/commissions`, `/api/v1/leads`, `/api/v1/notifications`, `/api/v1/admin`, `/api/v1/reports`, `/api/v1/audit`.
- **Provider:** COMP-002
- **Consumers:** COMP-001
- **Authentication:** Verified application session; staff MFA and current role, ownership, and branch checks as applicable.
- **Versioning:** `/api/v1`; version breaking contract changes.

**Request/Input Contract:** JSON commands and scoped read filters. Commands carry resource identifiers and action-specific fields: class and booking IDs, QR token or looked-up member, payment amount/method/obligation, refund amount and reason, commission action, or administrative change. Report queries specify allowed branches and a date range.

**Response/Output Contract:** Resource IDs and explicit state, or scoped lists and report totals linked to their supporting records. Renewal initiation returns checkout navigation and a pending intent reference; confirmation is separate.

**Error Handling:** Return structured validation, authentication, permission, conflict, and unavailable errors without exposing restricted data. Validate idempotency keys for retriable writes, reject conflicting reuse, and use database constraints or transactional locks for booking capacity, scan replay, finance effects, and commissions. If the result is ambiguous, query the outcome or retry using the same request key; do not present success before confirmation.

### ARD-API-002 — Identity Trust Boundary

- **Type:** REST
- **Operation/Topic:** Managed sign-in redirect, application callback, and session establishment; OIDC authorization-code flow proposed.
- **Provider:** EXT-001 and COMP-002 at their respective endpoints.
- **Consumers:** COMP-001 through browser navigation; COMP-002 for identity verification.
- **Authentication:** Validate the provider response, issuer, audience, session freshness, and required staff MFA evidence; bind a stable provider subject to a local account.
- **Versioning:** Pin the selected provider protocol and supported configuration; provider TBD (ARC-OQ-002).

**Request/Input Contract:** Sign-in initiation and provider callback bound to the initiating browser transaction.

**Response/Output Contract:** An application session and locally allowed portal route, or a safe sign-in error. External identity claims do not grant gym roles.

**Error Handling:** Reject invalid callbacks, inactive accounts, and missing required staff MFA. Do not create an authorized session on provider failure.

### ARD-API-003 — Payment Outcome Events

- **Type:** Event
- **Operation/Topic:** `POST /api/v1/integrations/payments/events` for payment and refund outcome notifications.
- **Provider:** EXT-002 emits events; COMP-002 receives them.
- **Consumers:** COMP-002 and its shared payment domain rules.
- **Authentication:** Provider-authenticated events using the selected provider's supported verification mechanism.
- **Versioning:** Pin provider event schema and normalize it at the adapter boundary.

**Request/Input Contract:** Event ID, event type, provider transaction or refund reference, outcome, and available amount and currency information. Match the event to the expected local transaction and verify authoritative amount, currency, and references before applying it.

**Response/Output Contract:** Acknowledgment after durable acceptance, including for a known duplicate; normalized outcome and audit evidence for the linked transaction.

**Error Handling:** Reject unverifiable events; retain a traceable exception for authenticated but unmatched or inconsistent outcomes. Repeated or out-of-order outcomes must not duplicate application effects or regress a finalized state. Use status lookup to resolve ambiguity.

### ARD-API-004 — Hosted Payment Provider Operations

- **Type:** REST
- **Operation/Topic:** Provider operations for checkout creation, refund submission, and payment/refund status lookup; endpoints TBD (ARC-OQ-002).
- **Provider:** EXT-002
- **Consumers:** COMP-002 and COMP-003; members enter card details only on hosted checkout.
- **Authentication:** Environment-specific merchant credentials held server-side.
- **Versioning:** Pin the selected provider API version in the adapter.

**Request/Input Contract:** Local intent reference, operation key, expected amount/currency, and operation-specific provider identifiers or checkout return configuration.

**Response/Output Contract:** Hosted checkout URL and provider reference, refund reference and status, or authoritative lookup result. A browser return is navigation only.

**Error Handling:** Use stable operation keys and look up ambiguous operations before retries that could create new effects. Reserve pending refund amounts against the remaining refundable balance. Retry transient failures via durable jobs and surface persistent discrepancies for finance review.

### ARD-API-005 — Reminder Delivery

- **Type:** REST
- **Operation/Topic:** Send renewal email and retrieve or receive provider delivery status; binding TBD (ARC-OQ-002).
- **Provider:** EXT-003
- **Consumers:** COMP-003
- **Authentication:** Server-side provider credentials and verified status callbacks if used.
- **Versioning:** Pin provider contracts and version notification templates independently.

**Request/Input Contract:** Approved recipient, template variables, renewal link, and stable reminder delivery key scoped to the term and scheduled trigger.

**Response/Output Contract:** Provider message reference and explicit attempt, acceptance, delivery, or failure state as supported by the provider.

**Error Handling:** Prevent duplicate logical reminders. Resolve an ambiguous provider submission before resending; record unresolved and failed attempts for staff review. Do not mark a failed delivery successful.

### ARD-API-006 — Controlled Legacy Import

- **Type:** File
- **Operation/Topic:** Versioned import batch for member profiles, current memberships, and open balances.
- **Provider:** EXT-004 via designated cutover staff.
- **Consumers:** COMP-002 and authorized managers reviewing reconciliation.
- **Authentication:** Authorized staff submission; no public import endpoint.
- **Versioning:** Version the file layout and source-to-target mapping; exact format TBD (ARC-OQ-008).

**Request/Input Contract:** Batch metadata, stable source record IDs, member and term fields, branch mappings, and balance amounts and currency.

**Response/Output Contract:** Dry-run and committed counts, opening totals, rejected rows, and traceable exception reasons.

**Error Handling:** Surface missing references, invalid records, duplicates, and conflicting reruns. Use stable source keys to prevent duplicate activation; resolve material issues before cutover.

## 9. Data Architecture

Classifications below are proposed design classifications. Exact retention periods, archival eligibility, preservation exceptions, and backup lifecycle are TBD under ARC-OQ-003. Archive or delete only under an approved rule.

| ID | Entity | Purpose | System of Record | Classification | Retention | Key Relationships |
|---|---|---|---|---|---|---|
| DATA-001 | Accounts, people, and branch grants | Map identity to member or staff access | PostgreSQL for profiles and access; EXT-001 for identity credentials and MFA | Restricted | Identity and access policy | Provider subject to local account; staff to roles and branches; member to own records |
| DATA-002 | Branches, plans, and membership terms | Determine term status and eligible branches | PostgreSQL | Confidential | Membership and plan policy | Plans to allowed branches; members to dated terms; activating payments to funded terms |
| DATA-003 | Payment intents, collections, invoices, refunds, and obligations | Reconcile money collected, refunded, and owed | PostgreSQL for gym financial records; EXT-002 for external outcomes | Restricted | Approved financial and invoice policy | Collections to obligations and branch; online payments to provider references and invoices; refunds to original payment; adjustments to original entries |
| DATA-004 | Classes, bookings, branch check-ins, and class attendance | Manage capacity and distinguish visits from class presence | PostgreSQL | Confidential | Scheduling and attendance policy | Classes to branch and trainer; bookings to member and class; check-ins to member and branch; attendance to class roster |
| DATA-005 | Class delivery, commissions, and payout records | Trace fixed commissions and review | PostgreSQL | Restricted | Commission and financial policy | One commission to a delivered class and delivering trainer; approvals and payouts to commission |
| DATA-006 | Leads and follow-up entries | Track prospects and ownership without granting access | PostgreSQL | Confidential | Prospect data policy | Lead to branch or owner; follow-up entries to lead |
| DATA-007 | Notifications, jobs, and delivery receipts | Track in-portal updates and durable work | PostgreSQL for business and job state; EXT-003 for external delivery status | Confidential | Messaging and operational data policy | Notifications to member and source record; reminder job to term, trigger, and delivery key |
| DATA-008 | Audit entries and import evidence | Attribute sensitive changes and verify opening records | PostgreSQL for recorded evidence; EXT-004 for untouched historical data | Restricted | Audit and migration policy | Actor or source to action, outcome, affected record, and branch; import rows to source and batch |

Use stable identifiers, explicit currency with exact money arithmetic, and recorded branch attribution rather than inferring it from a viewer's current branch. Define report date boundaries and cross-branch attribution before pilot acceptance. Preserve historical links when an account, term, or booking becomes inactive.

### Data Migration

- **Required:** Yes.
- **Approach:** Stage the signed-off legacy export, map records to approved branches and plans, validate stable IDs and references, and dry-run the import. Reconcile counts and opening balances by batch and investigate invalid or duplicate rows. Activate once approved, with safe reruns and traceable source references. No bulk migration of historical payments or attendance. The new platform owns migrated memberships, opening balances, and new pilot transactions after cutover; designated staff handle changes to shared records without dual entry.

## 10. Security Architecture

### ARD-SEC-001 — Account, Role, Ownership, and Branch Enforcement

- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-FR-008, PRD-NFR-001

The implementation must enforce current active account status and permission on every protected request. Scope members to their own records, trainers to authorized assignments and their own commissions, and staff to authorized operations and branches. Bound role grants to the manager's delegated authority. Keep QR tokens opaque, short-lived, and replay-protected; QR and manual lookup must recheck eligibility on the server.

The implementation must not trust portal routes, browser-supplied roles or branches, or a QR token alone as authorization. It must not enable sample accounts or credentials in production.

### ARD-SEC-002 — Payment and Financial Integrity

- **Related Requirements:** PRD-FR-004, PRD-FR-005, PRD-FR-006, PRD-NFR-002, PRD-NFR-006

The implementation must use hosted card entry, verify provider outcomes, restrict online refunds to authorized managers, record reasons, and preserve correction and refund history. Finance drilldowns and invoices require the same scope checks as their underlying records.

The implementation must not collect, store, or log full card numbers or card security codes, treat a checkout return as proof of payment, or count pending or failed outcomes as completed.

### ARD-SEC-003 — Data Protection, Retention, and Audit

- **Related Requirements:** PRD-FR-013, PRD-NFR-001, PRD-NFR-006

The implementation must isolate live data and credentials, encrypt protected data, and maintain attributable audit entries for changes to membership access, attendance, finance, commissions, and staff permissions. Record timestamp, actor or system source, action, record, applicable branch, and outcome. Before live data or live payments, the business must approve evidence for applicable privacy, payment handling, invoices, retention, and consent or opt-out obligations. Configure retention safeguards and restrict archival or deletion to approved policy.

The implementation must not expose raw secrets, QR or session tokens, unnecessary personal data, or protected financial data in telemetry, or allow portal users to edit or delete audit entries.

### Security Controls

- **Authentication:** Managed identity for both audiences; staff MFA, verified sessions, and environment-specific identities.
- **Authorization:** Server-side policy for protected reads and writes, including direct resource access; check active account state and current grants rather than relying on stale role claims.
- **Secrets Management:** Managed secret storage, separate credentials by environment and service role, least-privilege access, and documented rotation ownership.
- **Encryption:** TLS for browser, provider, and service connections; managed encryption for PostgreSQL storage and backups. Apply the same controls to any retained import artifacts.
- **Audit Logging:** Append-only to the application; scope manager reads. Keep business audit history separate from diagnostic logs and apply approved retention controls.
- **Dependency/CVE Scanning:** Enforced by BuildIQ's build checks
- **SBOM:** Not in scope for now

## 11. Reliability, Performance, and Scalability

### ARD-OPS-001 — Interactive Performance at Pilot Peak

- **Target:** Peak workload, response-time percentiles, and thresholds for check-in, concurrent booking, and report refresh are TBD under ARC-OQ-005. Use the pilot branch's busiest periods to define request mix, concurrency, and data volume before readiness testing.
- **Validation Method:** Run the agreed mixed workload and measure latencies, errors, and database contention. Confirm booking capacity and transaction integrity under contention. Revalidate against the projected multi-branch workload before expansion.

### ARD-OPS-002 — Restore and Service Recovery

- **Target:** Maximum downtime and maximum data loss are TBD under ARC-OQ-006. Agree measurable limits with the pilot branch before readiness testing. No unverified check-in, booking, or payment may be displayed as successful during interruption.
- **Validation Method:** Restore production-like data in an isolated drill; measure elapsed time until key workflows are usable and the time gap from the last recoverable committed transaction. Verify linked records and audit history, reconcile provider outcomes after restore, and interrupt connectivity to verify the desk escalation and browser behavior.

### ARD-OPS-003 — Freshness and Record Integrity

- **Target:** The first report refresh after a confirmed change is committed reflects the change. Duplicate requests, events, or jobs produce no duplicate financial, booking, scan, commission, import, or reminder effect. Pending and failed outcomes remain distinguishable.
- **Validation Method:** Verify report totals against supporting records after committed changes; exercise repeated and out-of-order provider outcomes, worker interruption, concurrent bookings, scan retries, and repeated import or reminder execution.

### ARD-OPS-004 — Pilot Expansion Evidence

- **Target:** At least 50% lower average weekly front-desk reconciliation time at the pilot branch versus its pre-launch baseline; validate daily workflows in all three portals before expansion.
- **Validation Method:** Use time logs for the same reconciliation tasks in comparable pre-launch and pilot operating weeks. Divide the difference between baseline and pilot averages by the baseline average. Review unresolved exceptions and all required acceptance evidence before branch expansion.

## 12. Observability

- **Logging:** Structured API, worker, import, and integration logs with environment, correlation ID, safe record reference, outcome, and failure category. Give authorized staff actionable views of unresolved payments, reminder failures, and import exceptions.
- **Metrics:** API latency and errors, database utilization and connection pressure, worker health and job age, retry and failure counts, aging payment and refund states, and reminder delivery outcomes.
- **Tracing:** Correlate browser requests, API writes, durable jobs, and provider events with safe identifiers. Link asynchronous work to its originating operation without exporting sensitive contents.
- **Alerting:** Route outages, stalled payments, and failed or stalled background work through EXT-005 to a named technical responder. Notify the pilot manager of branch impact and route persistent finance discrepancies to finance review. Owners and thresholds are finalized in ARC-OQ-010.
- **Sensitive Data Restrictions:** Exclude full card data, secrets, session and QR tokens, raw provider payloads, and unneeded member data. Restrict telemetry access and apply approved retention.

## 13. Deployment Architecture

- **Environments:** Separate development, acceptance, and production service configurations, databases, and integration credentials. Use synthetic data, sandbox providers, and working sample accounts for all four roles outside production only.
- **Deployment Model:** Managed hosting serves the React frontend and FastAPI API, with a separate worker/scheduler process from the same codebase. PostgreSQL is reachable by authorized application services, not directly by browsers. Managed backups support the agreed restore objectives.
- **Configuration Management:** Environment-scoped endpoints, provider credentials, and feature policies. Keep secrets in managed storage; version and audit applicable operational configuration changes. Train staff on normal workflows and the outage procedure before enabling live use.
- **Rollback:** Not in scope for now
- **Infrastructure as Code:** Not in scope for now

## 14. Testing Architecture

Required test levels:

- **Unit tests:** Membership eligibility, money arithmetic, refund and commission transitions, reminder suppression, and access policy decisions.
- **Integration tests:** PostgreSQL transaction invariants, concurrent last-place booking, job recovery, import reruns, confirmed-only reporting, and corrections with audit history.
- **Contract tests:** Identity and staff MFA behavior, hosted checkout, event verification, payment/refund lookups, ambiguous reminder delivery, and legacy import format.
- **End-to-end tests:** Four role sign-ins across three portals; renewal to invoice and check-in; booking to attendance and commission; offline collections and refunds; lead follow-up; management reporting and audit. Verify keyboard operation, screen-reader labels and errors, and denied-camera fallback.
- **Security tests:** Verify ownership, role, and branch denials without disclosure or mutation; deactivation on the next protected request; production sample-account exclusion; and no full card data or security codes in records or logs.
- **Performance tests, where applicable:** Execute the agreed peak workload and recovery drill, including booking contention, desk check-in, concurrent jobs, and current reports.

Minimum quality expectations:

- **Coverage Threshold:** Enforced by BuildIQ's build checks
- **Blocking Security Severity:** Enforced by BuildIQ's build checks
- **Required Build/Lint Checks:** Enforced by BuildIQ's build checks

## 15. Architecture Constraints

- **ARC-CON-001** — The implementation must follow the mandated technology stack in Section 5: React for the frontend and FastAPI for the backend.
- **ARC-CON-002** — Web only, for one small business with multiple branches. Keep one feature specification and one authoritative system of record across the three portals. Plan-based member access is separate from employee role and branch grants.
- **ARC-CON-003** — Launch with manual renewal and hosted checkout; keep offline payments separately identifiable. No recurring billing, native apps, franchise or unrelated-business tenancy, or bulk migration of historical payments and attendance. Commission payout is recorded, not executed by the platform; general-ledger replacement is outside pilot scope (assumption from the approved PRD).
- **ARC-CON-004** — Readiness-driven pilot at one branch with all three portals; no fixed launch date or budget cap has been set. Expansion follows workflow validation and the measured reconciliation outcome.
- **ARC-CON-005** — Identify applicable jurisdiction and provider obligations and obtain approved evidence for privacy, hosted payment handling, invoices, retention, and required consent or opt-out before live data or live payments. An unmet mandatory obligation blocks launch.

## 16. Risks and Trade-offs

| ID | Risk/Trade-off | Impact | Mitigation |
|---|---|---|---|
| ARC-RISK-001 | Interactive requests, reports, and jobs share PostgreSQL capacity | Desk and booking latency during bursts | Bound job concurrency, index scoped queries, monitor contention, and load-test mixed peak traffic |
| ARC-RISK-002 | Provider outcomes arrive late, out of order, or after a restore | Incorrect entitlement or financial totals if treated as final too early | Use verified outcomes, idempotent transitions, automatic status lookup, and finance exceptions |
| ARC-RISK-003 | Cross-branch staff bypass the cutover handoff or imports contain duplicates | Conflicting records and misleading opening totals | Reconcile source counts and amounts, enforce stable import keys, and document the designated-staff process |
| ARC-RISK-004 | Incorrect scope or retention configuration | Data disclosure or premature record removal | Review grants, exercise direct-access denials, and keep destructive retention inactive pending approval |
| ARC-RISK-005 | Camera, identity, or platform outage interrupts check-in | Slower desk operations or an admission decision without online verification | Use accessible lookup for camera issues; when verification is unavailable, pause system check-ins and escalate to the manager |
| ARC-RISK-006 | Inconsistent baseline and pilot time logging | Expansion decision cannot be supported | Agree tasks and comparable weeks before cutover and use the same logging method in both periods |

## 17. Open Architecture Questions

| ID | Question | Owner | Status | Decision/Due Date |
|---|---|---|---|---|
| ARC-OQ-001 | Which managed host, region, PostgreSQL major version, and monitoring product satisfy the approved obligations and recovery needs? | Implementation lead and management | Open | Before environment provisioning |
| ARC-OQ-002 | Which identity, payment, and email providers and contract versions meet the integration, MFA, sandbox, delivery deduplication, and status lookup needs? Which currency, invoice rules, and finance exception thresholds apply? | Implementation lead, finance, and management | Open | Before integration acceptance testing |
| ARC-OQ-003 | Which jurisdiction, privacy, invoice, consent, accessibility, staff authentication, and retention obligations apply? What category periods, preservation rules, and backup handling are approved? | Management and compliance owner | Open | Before live data or live payments |
| ARC-OQ-004 | What exact policies apply to plans, renewal dates, future bookings after eligibility loss, cancellation, offline corrections, commissions and substitutions, lead statuses, and reminder timing and preferences? | Management and finance | Open | Before affected workflow acceptance |
| ARC-OQ-005 | Which supported devices and browsers, QR expiry, workload profile, response-time thresholds, and load-test data sizes should readiness testing use? | Pilot manager and implementation lead | Open | Before readiness testing |
| ARC-OQ-006 | What maximum downtime and data-loss limits will the pilot accept, and what backup schedule and restore procedure meet them? | Pilot manager and technical responder | Open | Agree before readiness testing; verify by restore drill |
| ARC-OQ-007 | Which reconciliation tasks, time-logging windows, and measured baseline will be used for the expansion criterion? | Pilot manager | Open | Define before baseline collection; measure before cutover |
| ARC-OQ-008 | Which branch pilots first, who handles shared records, how are cross-branch transactions and report dates attributed, and what source file schema and ID mappings apply? | Management, finance, and migration lead | Open | Before migration rehearsal |
| ARC-OQ-009 | Where do the frontend, API, worker, and database migration modules belong in the repository? | Implementation lead | Open | Before implementation planning |
| ARC-OQ-010 | Who is the named technical responder, and what alert aging thresholds, support expectations, and escalation contacts apply? | Management and implementation lead | Open | Before pilot readiness testing |

## 18. Feature Mapping

| Feature | Relevant Components | Decision IDs | Interface IDs | Security IDs |
|---|---|---|---|---|
| FEAT-001 | COMP-001, COMP-002, COMP-003, COMP-004 | ARD-DEC-001, ARD-DEC-002, ARD-DEC-003, ARD-DEC-004, ARD-DEC-005, ARD-DEC-006, ARD-DEC-007, ARD-DEC-008 | ARD-API-001, ARD-API-002, ARD-API-003, ARD-API-004, ARD-API-005, ARD-API-006 | ARD-SEC-001, ARD-SEC-002, ARD-SEC-003 |