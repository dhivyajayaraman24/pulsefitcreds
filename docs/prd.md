# Product Requirements Document (PRD)

## Document Metadata

- **Product/Application:** Enterprise Gym Management System
- **Version:** 1.0

---

## 1. Executive Summary

Build a web-only gym management platform for one small business operating multiple branches. The Member, Front-Desk & Trainer, and Management portals will use one system of record for memberships, payments, bookings, attendance, and related operations. This is one product feature with one unified specification across all three portals.

The first rollout will pilot all three portals at one branch. Its primary outcome is to reduce the weekly time front-desk staff spend reconciling member, payment, and attendance records by at least 50% compared with comparable pre-launch weeks.

## 2. Problem Statement

Front-desk staff spend too much time reconciling member, payment, and attendance records. They need to verify eligibility, explain a payment or balance, and confirm attendance without comparing records by hand. The business identified this as the primary reason to build the platform; the amount of time currently spent on reconciliation has not yet been measured for the pilot.

## 3. Product Vision

A member can renew, pay, book, and check in through a browser. Staff can act on the same membership, payment, and attendance records the member sees, within their permissions. Managers can reconcile transactions, administer branches and employees, and review operations without assembling a separate version of the records.

## 4. Goals and Success Measures

### 4.1 Goals

- Cut the time front-desk staff spend reconciling member, payment, and attendance records.
- Let members complete routine renewals, online payments, and bookings without front-desk intervention.
- Give staff and managers an accurate, permission-scoped view of branch operations, including the ability to explain financial or attendance discrepancies.

### 4.2 Success Measures

| ID | Measure | Baseline | Target | Measurement Method |
|---|---|---:|---:|---|
| KPI-001 | Staff time spent reconciling member, payment, and attendance records per branch per week | TBD | At least 50% below baseline | Use staff time logs for the same reconciliation tasks in comparable pre-launch and pilot operating weeks. Compare average weekly staff time at the pilot branch; reduction equals the difference divided by the pre-launch average. |

## 5. Scope

### 5.1 In Scope

- **Member Portal:** Membership status and branch access, manual renewals, hosted online payments, invoices and refund status, class booking, QR check-in, and notifications.
- **Front-Desk & Trainer Portal:** Member verification, attendance, offline payment recording by front-desk staff, class scheduling, trainer assignments and management, and commission tracking.
- **Management Portal:** Multi-branch administration, employee access, lead management, financial reconciliation and refunds, commission review, real-time reports, and audit logs.
- **Shared platform:** Authenticated, role-based and branch-scoped access; one authoritative set of operational records; pilot migration of member profiles, current memberships, and open balances.

### 5.2 Out of Scope

- Native mobile apps, franchise administration, and support for unrelated gym businesses as separate tenants.
- Automatic renewals and recurring billing at launch.
- Bulk migration of historical payments and attendance; older records remain in the legacy system.
- Payroll execution and general-ledger replacement (assumption); this release tracks commission approval and payout status and reports gym operations.

## 6. Personas and Users

### PERSONA-001 — Member

- **Description:** A gym member using the Member Portal from a browser.
- **Primary Need:** See membership status and branch eligibility, renew and pay, book classes, and check in.
- **Key Pain Point:** Uncertainty about whether a payment, booking, or check-in has been recorded.

### PERSONA-002 — Front-Desk Employee

- **Description:** A branch employee who verifies members, records attendance and offline payments, and works with the class schedule as authorized.
- **Primary Need:** Resolve routine member questions and exceptions from one record.
- **Key Pain Point:** Time spent cross-checking membership, payment, and attendance records.

### PERSONA-003 — Trainer

- **Description:** A staff user who delivers assigned classes and records delivery or attendance as authorized.
- **Primary Need:** See assigned classes, relevant rosters, and the status of earned commissions.
- **Key Pain Point:** Difficulty verifying which delivered classes were counted toward commission.

### PERSONA-004 — Manager

- **Description:** A management user responsible for one or more branches within the business.
- **Primary Need:** Manage branch operations and employee access, follow up on leads, review finances, and investigate discrepancies.
- **Key Pain Point:** Inconsistent records make comparisons and financial decisions harder to verify.

## 7. Assumptions and Dependencies

### Assumptions

- ASM-001 — A member can cancel a future booking, and cancellation releases the place; any cancellation cutoff is a business policy to resolve before pilot (assumption).
- ASM-002 — Commission approval and payout are separate states. An authorized manager records a payout completed outside the platform (assumption).
- ASM-003 — During an outage, the browser must not display a successful payment, booking, or check-in without confirmation. The branch's temporary operating procedure is an open decision (assumption).

### Dependencies

- DEP-001 — A payment provider offering hosted checkout, authoritative payment and refund status, and transaction references suitable for reconciliation.
- DEP-002 — A legacy export and a business owner able to verify migrated members, membership terms, branch eligibility, and opening balances.
- DEP-003 — Network-connected browsers, a supported camera device at the pilot desk for scanning, and a manual lookup fallback.
- DEP-004 — A delivery channel for automated reminders and business decisions on consent, reminder timing, and notification content.
- DEP-005 — Approved pilot policies for plan terms, booking, offline payment corrections, trainer commissions, role assignments, and applicable compliance obligations.

## 8. Functional Requirements

### PRD-FR-001 — Sign-In and Portal Routing

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001, PERSONA-002, PERSONA-003, PERSONA-004

**Requirement**

The system shall authenticate members and employees, route each role to its appropriate portal, and provide working sample sign-in accounts for every defined role in a non-production acceptance environment.

**Business Rationale**

All users work from the same records without gaining access to records outside their responsibilities.

**Acceptance Criteria**

1. Sample sign-ins land on four relevant views: the member sees their membership and bookings; front desk sees assigned-branch verification and schedule tools; the trainer sees assigned classes and commissions; the manager sees authorized branch reports and administration.
2. An unauthenticated user who opens a protected page is prompted to sign in and is not shown protected data. Sample accounts and credentials are not enabled in production.

### PRD-FR-002 — Branches, Employees, and Permissions

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-004

**Requirement**

The system shall let authorized managers maintain branches and employee accounts, assign permitted roles and branch access, and deactivate employee access without erasing historical records.

**Business Rationale**

One business can operate multiple locations without granting every employee access to every branch or management action.

**Acceptance Criteria**

1. A front-desk employee assigned to Branch A can perform authorized verification and payment-recording actions there but cannot view Branch B's restricted records or issue online refunds.
2. A trainer can see relevant rosters and their own commission records but not another trainer's commission records. A manager with both branches assigned can switch between them and view combined reports.
3. A deactivated employee is denied access on the next protected request, while their prior actions remain attributable in the audit log.

### PRD-FR-003 — Memberships and Manual Renewals

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001, PERSONA-002, PERSONA-004

**Requirement**

The system shall let authorized managers administer membership plans and permitted branches, expose current membership status to members and authorized staff, and support member-initiated renewal through hosted checkout without recurring billing.

**Business Rationale**

A single membership record lets members and staff agree on whether and where access is valid.

**Acceptance Criteria**

1. The member and authorized staff see the same term dates, status, and permitted branches. An active term permits check-in only at an allowed branch; the target class branch must also be allowed for booking.
2. An expired member can initiate a manual renewal. Under the configured term rules, a confirmed payment creates or extends the intended term once; failed, abandoned, or pending checkout does not grant new access.
3. Reaching the term end without a confirmed renewal does not create a charge or automatically extend the term.

### PRD-FR-004 — Online Payments and Invoices

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001, PERSONA-004

**Requirement**

The system shall initiate online payments through hosted checkout, use provider-confirmed outcomes to update payment records, and make the corresponding invoices available to members and authorized staff.

**Business Rationale**

Members get proof of payment, and staff can match payment outcomes to invoices and membership changes without relying on a checkout redirect.

**Acceptance Criteria**

1. After a confirmed payment, the member can open an invoice that matches the paid amount, currency, and related purchase; authorized staff can trace it to the provider reference and branch attribution.
2. A successful browser return without provider confirmation leaves the payment pending. A failed payment is shown as failed and does not appear as collected revenue.
3. Repeated delivery of the same provider confirmation creates no duplicate payment, invoice, or membership term.

### PRD-FR-005 — Offline Payments and Opening Balances

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-002, PERSONA-004

**Requirement**

The system shall let front-desk staff record cash and other externally collected payments separately from online payments and apply them to the relevant obligation, including imported opening balances.

**Business Rationale**

A single view of online and offline activity removes a recurring source of manual reconciliation.

**Acceptance Criteria**

1. Recording an offline payment against an opening balance reduces the member's outstanding amount by the amount applied. The payment record shows the method, branch, actor, and amount, and does not create an online provider transaction.
2. Branch financial reports distinguish online collections, offline collections, and unpaid opening balances; importing an opening balance does not increase pilot-period collections.
3. A correction preserves the original entry and a traceable correction record rather than silently replacing or deleting payment history.

### PRD-FR-006 — Manager-Authorized Refunds

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-004, PERSONA-001

**Requirement**

The system shall let authorized managers request full or partial refunds of online payments with a recorded reason, track provider confirmation, and revoke only the membership term funded by a confirmed full refund.

**Business Rationale**

Refunds must reconcile with both the financial record and membership entitlement without removing unrelated terms.

**Acceptance Criteria**

1. A refund request without a reason or above the remaining refundable amount is rejected. Front-desk and trainer accounts cannot submit the request.
2. A pending or failed refund leaves the term unchanged and is not counted as a completed refund. A confirmed partial refund updates financial records and leaves the term unchanged.
3. When confirmed refunds reach the full amount paid, the funded term is revoked; unrelated terms and past attendance remain intact. Repeated confirmations do not apply the refund again.
4. The member can see the refund outcome associated with the original payment, and the authorized manager can trace the refund amount, reason, actor, and provider outcome in the records.

### PRD-FR-007 — Class Scheduling, Booking, and Rosters

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001, PERSONA-002, PERSONA-003, PERSONA-004

**Requirement**

The system shall let authorized staff schedule branch classes with a trainer and capacity, let eligible members book and cancel places, and expose the resulting roster to authorized staff.

**Business Rationale**

Members and staff should see the same availability and roster without manually resolving overbooking.

**Acceptance Criteria**

1. A published class appears with its branch, time, and booking availability. An ineligible member cannot book and receives an explanation; a member cannot hold duplicate bookings for the same class.
2. When members simultaneously request the last place, only an available place is confirmed; the roster never exceeds capacity. A permitted cancellation releases the place and updates the roster.
3. If staff cancel a class, it stops accepting bookings, affected members can see the cancellation, and prior bookings remain traceable.

### PRD-FR-008 — Browser QR Check-In and Attendance

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001, PERSONA-002, PERSONA-003

**Requirement**

The system shall display a short-lived QR code in the Member Portal, let front-desk staff scan it in a browser or verify a member by lookup, and retain branch check-ins separately from class attendance.

**Business Rationale**

Staff need to verify access quickly, keep check-in available when scanning fails, and avoid counting a gym visit as attendance at a specific class.

**Acceptance Criteria**

1. A valid scan for an eligible member creates a check-in at the staff member's authorized branch. An expired code, revoked term, or ineligible branch produces a rejection without recording attendance.
2. A staff member can use member lookup when the camera or QR scan fails. Lookup enforces the same branch and membership rules and records the method used. Retrying an already processed scan does not create another check-in.
3. Authorized staff can mark attendance against a class roster. A branch check-in alone does not mark a member present in class, and attendance reports can distinguish the two records.

### PRD-FR-009 — Trainer Commissions

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-003, PERSONA-004

**Requirement**

The system shall track trainer assignments and delivered classes, calculate a fixed commission per delivered class, and require manager review before a commission can be marked paid.

**Business Rationale**

The gym and its trainers need to trace each commission to work actually delivered.

**Acceptance Criteria**

1. Marking a scheduled class delivered produces one commission for the trainer who delivered it at the applicable fixed amount. Repeating the action produces no duplicate, and a canceled or undelivered class produces none.
2. A manager can review the class, trainer, and amount, approve the commission, and subsequently record payout. A pending commission cannot be marked paid; the trainer can see the resulting status.

### PRD-FR-010 — Lead Management

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-004

**Requirement**

The system shall let authorized managers record leads, assign a branch or owner, update lead status, and record follow-up activity.

**Business Rationale**

Managers need a shared record of which prospects need follow-up and who is responsible.

**Acceptance Criteria**

1. A manager can create a lead, assign it, log a follow-up, and retrieve it by branch and status. Changing the status preserves prior follow-up activity.
2. Creating a lead does not create an active membership or grant gym access. A manager outside the assigned branch scope cannot retrieve the lead without authorization.

### PRD-FR-011 — Notifications and Renewal Reminders

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-001, PERSONA-004

**Requirement**

The system shall make relevant membership, payment, and booking updates visible to members and automatically send pre-expiry renewal reminders according to the approved timing and delivery policy.

**Business Rationale**

Members can act before expiration and see important changes without asking the front desk.

**Acceptance Criteria**

1. A member with an expiring term receives a reminder at the configured trigger with a way to start manual renewal. An already renewed member is excluded from reminders for the superseded expiry.
2. Reprocessing the same reminder trigger does not send a duplicate. A delivery failure is visible to authorized staff and is not shown as sent successfully.
3. A member can see relevant updates to their own payment, refund, or booking status, including a canceled class, without seeing another member's notifications.

### PRD-FR-012 — Reconciliation and Real-Time Reports

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-002, PERSONA-004

**Requirement**

The system shall provide authorized users with up-to-date operational and financial views from the shared records, filterable by permitted branch and date, with supporting detail for reconciliation.

**Business Rationale**

The pilot succeeds only if staff can verify figures and resolve discrepancies without assembling separate records.

**Acceptance Criteria**

1. A manager can see membership and renewal activity, check-ins and class attendance, class bookings, leads, trainer commissions, and financial activity for an authorized branch or across assigned branches.
2. Confirmed collections, offline payments, refunds, and outstanding balances are distinguishable. Pending and failed payments are not counted as collections, and an authorized user can inspect the underlying records for reported totals and unresolved payment or refund statuses.
3. After a confirmed change is recorded, the next report refresh reflects it without a manual import or overnight batch. Branch and business totals reconcile to the underlying records without double-counting cross-branch activity.

### PRD-FR-013 — Audit Log

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-004

**Requirement**

The system shall record changes to membership access, attendance, financial records, commissions, and staff permissions in an audit log viewable by authorized managers within their scope.

**Business Rationale**

Managers need to explain sensitive changes and trace exceptions to the actor or system event that caused them.

**Acceptance Criteria**

1. An authorized manager can retrieve an entry for a refund, offline payment correction, attendance correction, or employee role change and see the timestamp, actor or system source, affected record, branch where applicable, action, and outcome.
2. Employees cannot edit or delete log entries through the portals. Users outside the authorized scope cannot retrieve them.

### PRD-FR-014 — Pilot Data Migration

- **Priority:** Must
- **Feature:** FEAT-001
- **Persona:** PERSONA-002, PERSONA-004

**Requirement**

The system shall support importing member profiles, current memberships, and open balances while leaving older payment and attendance records in the legacy system.

**Business Rationale**

The pilot needs trustworthy opening records before staff can stop reconciling between systems.

**Acceptance Criteria**

1. An authorized manager can compare imported counts and opening-balance totals against the signed-off source export and trace differences to identified exceptions.
2. Invalid or duplicate records are surfaced for review; rerunning an import does not create duplicate profiles, terms, or balances. Imported memberships retain the branch rules needed for pilot eligibility checks.
3. Historical payments and attendance are not included in pilot reports as new activity, and staff know where to retrieve older records when needed.

## 9. Non-Functional Requirements

### PRD-NFR-001 — Access Enforcement

- **Category:** Security
- **Priority:** Must

**Requirement**

The system shall enforce authentication, role permissions, and record ownership or branch scope server-side for protected reads and writes.

**Acceptance Criteria**

1. Acceptance tests using every role verify denial of direct requests for another member's records, a restricted branch record, and a management-only action. Denied requests expose no protected data and make no changes.

### PRD-NFR-002 — Payment Data Protection

- **Category:** Privacy
- **Priority:** Must

**Requirement**

The platform shall keep card entry on hosted checkout and shall not store or log full card numbers or card security codes.

**Acceptance Criteria**

1. A payment test confirms card details are entered on the provider's checkout page. Application records, invoices, and logs contain transaction references and permitted payment metadata, not full card numbers or security codes.

### PRD-NFR-003 — Report Freshness

- **Category:** Performance
- **Priority:** Must

**Requirement**

The system shall show confirmed changes on the next report refresh after they are committed and distinguish transactions awaiting external confirmation from finalized transactions.

**Acceptance Criteria**

1. After a confirmed payment, refund, or check-in is recorded, refreshing the applicable report shows the updated figures without a manual sync. An unconfirmed provider transaction remains pending rather than being reported as final.

### PRD-NFR-004 — Browser Accessibility and Fallbacks

- **Category:** Accessibility
- **Priority:** Must

**Requirement**

The system shall make key browser workflows operable by keyboard, expose form labels and error messages to assistive technology, and support front-desk check-in without a camera.

**Acceptance Criteria**

1. A tester can sign in, start a renewal, book a class, and complete staff check-in by member lookup using only a keyboard. Form labels and errors in these workflows are announced by a screen reader.
2. With camera access denied, staff can find and use the manual lookup option without leaving the check-in workflow.

### PRD-NFR-005 — Failure Visibility and Record Integrity

- **Category:** Observability
- **Priority:** Must

**Requirement**

The system shall make integration, reminder, and import failures visible to authorized staff and preserve a traceable outcome when an action is retried.

**Acceptance Criteria**

1. In acceptance tests for unavailable payment confirmation, failed reminder delivery, and a rejected import record, authorized staff can identify the affected item and see that it is pending or failed rather than complete.
2. Replaying confirmed payment or refund events and retrying a completed import or reminder does not duplicate the corresponding business outcome.

### PRD-NFR-006 — Launch Compliance Review

- **Category:** Compliance
- **Priority:** Must

**Requirement**

The pilot shall meet the applicable privacy, payment, invoice, retention, and notification obligations identified for the operating jurisdiction and provider setup before live data or live payments are enabled.

**Acceptance Criteria**

1. The business records the applicable obligations and approves evidence covering hosted payment handling, invoice requirements, personal data and audit retention, and required consent or opt-out controls before pilot launch. Any unmet mandatory obligation blocks launch.

## 10. User Journeys

### JOURNEY-001 — Renew and Check In

1. A member signs in, checks their expiry and plan access, and starts a manual renewal through hosted checkout.
2. After provider confirmation, the member sees the updated membership and invoice and opens their short-lived QR code.
3. Front desk scans the code or uses member lookup. The system checks branch eligibility and records attendance only on success.

**Related Requirements:** PRD-FR-001, PRD-FR-003, PRD-FR-004, PRD-FR-008, PRD-FR-011, PRD-NFR-002, PRD-NFR-004

### JOURNEY-002 — Book, Deliver, and Review a Class

1. Authorized staff schedule a branch class and assign a trainer. An eligible member reserves an available place.
2. Authorized staff record class attendance and confirm who delivered the class.
3. The manager reviews the fixed commission, approves it, and records payout once completed. The trainer sees the resulting status.

**Related Requirements:** PRD-FR-002, PRD-FR-007, PRD-FR-008, PRD-FR-009

### JOURNEY-003 — Reconcile a Balance and Refund a Payment

1. Front desk locates a member's opening balance and records a separately identified offline payment against it.
2. A manager reviews branch finance records and initiates a full or partial refund against a separate online payment, recording the reason.
3. The provider-confirmed outcome updates the reports and audit trail. If the activating payment is fully refunded, the funded term is revoked and unrelated terms are preserved.

**Related Requirements:** PRD-FR-005, PRD-FR-006, PRD-FR-012, PRD-FR-013, PRD-FR-014, PRD-NFR-005

### JOURNEY-004 — Manage Branch Access and Follow Up on a Lead

1. A manager assigns employees to authorized branches and roles and assigns a lead for follow-up.
2. The manager records the outcome of the follow-up and reviews the updated lead activity in the branch view.
3. Only authorized users can retrieve the lead and branch records, and employee permission changes remain traceable.

**Related Requirements:** PRD-FR-002, PRD-FR-010, PRD-FR-012, PRD-FR-013, PRD-NFR-001

## 11. Feature Breakdown

### FEAT-001 — Unified Gym Management

- **Summary:** One web feature spanning the member, front-desk and trainer, and management portals, with shared records for membership, payments, attendance, classes, trainer commissions, leads, and branch administration.
- **Priority:** Must
- **Related Requirements:** PRD-FR-001, PRD-FR-002, PRD-FR-003, PRD-FR-004, PRD-FR-005, PRD-FR-006, PRD-FR-007, PRD-FR-008, PRD-FR-009, PRD-FR-010, PRD-FR-011, PRD-FR-012, PRD-FR-013, PRD-FR-014, PRD-NFR-001, PRD-NFR-002, PRD-NFR-003, PRD-NFR-004, PRD-NFR-005, PRD-NFR-006

## 12. Constraints

- CON-001 — Web only, for one small business operating multiple branches.
- CON-002 — Membership plans govern branch access. Employee access is separately governed by role and branch assignment.
- CON-003 — Members renew manually through hosted checkout at launch. Front-desk staff record offline payments as a separate payment category.
- CON-004 — Launch is readiness-driven. No fixed launch date or budget cap has been set.
- CON-005 — Applicable operating-jurisdiction and provider obligations must be confirmed before live use; no specific jurisdiction or compliance regime has been supplied.

## 13. Risks

Likelihood ratings are planning assumptions, not measured results.

| ID | Risk | Impact | Likelihood | Mitigation |
|---|---|---|---|---|
| RISK-001 | Duplicate or inaccurate opening records undermine trust at the desk. | High | Medium | Dry-run the import, review exceptions, and sign off on counts and totals before cutover. |
| RISK-002 | Delayed provider confirmation causes disputes about payment, refund, or access status. | High | Medium | Show pending status, gate changes on confirmation, and provide traceable provider references and reconciliation views. |
| RISK-003 | Camera or browser issues interrupt check-in. | Medium | Medium | Test pilot equipment and train staff on the same-rule lookup fallback. |
| RISK-004 | Incorrect role or branch configuration exposes member or financial records. | High | Medium | Test permission boundaries using sample accounts and review actual role assignments before enabling live access. |
| RISK-005 | Inconsistent time logging makes the 50% target impossible to evaluate fairly. | High | Medium | Agree on the task list and comparable weeks before cutover; use the same logging method in both periods. |

## 14. Open Questions

| ID | Question | Owner | Status | Decision/Due Date |
|---|---|---|---|---|
| OQ-001 | What is the measured pre-launch weekly reconciliation baseline, and which comparable operating weeks and task definitions will be used for KPI-001? | Pilot branch manager | Open | Set the measurement plan before baseline collection; record the baseline before cutover |
| OQ-002 | Which provider, currency, and invoice rules apply, and how should staff correct or reverse offline payments and handle unresolved provider discrepancies? | Management and finance | Open | Before payment acceptance testing |
| OQ-003 | What plan catalog, renewal effective-date rules, class eligibility and cancellation policies, and treatment of future bookings after loss of eligibility apply? | Management | Open | Before workflow acceptance testing |
| OQ-004 | What fixed commission amount applies, and how are trainer substitutions, post-delivery corrections, and payout records handled? | Management and finance | Open | Before commission acceptance testing |
| OQ-005 | What reminder channels and timing, lead statuses, and notification preferences should the pilot use? | Management | Open | Before pilot configuration |
| OQ-006 | What jurisdiction and data-protection, payment, invoice, retention, consent, staff authentication, and accessibility obligations apply? | Management | Open | Before live data or payment processing |
| OQ-007 | Which browser and device combinations, QR expiry, expected branch load, response-time targets, and outage procedures should the pilot validate? | Pilot branch manager and implementation lead | Open | Before readiness testing |
| OQ-008 | Which branch will pilot first, how will shared members and records spanning other branches be handled at cutover, and how will transactions be attributed to branches in reports? | Management and finance | Open | Before migration rehearsal |

## 15. Release and Rollout Considerations

- **Target Release:** Readiness-based pilot release covering all three web portals.
- **Rollout Approach:** Pilot at one branch. Before expansion, validate daily operations across all three portals, review unresolved exceptions, and compare pilot reconciliation time with the pre-launch baseline. Expand by branch only after the pilot meets the success criteria.
- **Migration Considerations:** Dry-run the import of member profiles, current memberships, and open balances. Verify branch eligibility and opening totals, resolve material exceptions, and keep older records available in the legacy system. Establish which system is authoritative for new pilot records at cutover so staff do not maintain parallel versions.
- **Training/Support Considerations:** Before launch, train staff on verification, QR lookup fallback, offline payments, class attendance, and escalation of payment exceptions. Train managers on permissions, refunds, commissions, audit review, and reporting. Rehearse those workflows with sample accounts before enabling live data.

## 16. Definition of Product Success

The product is successful when:

- Staff time spent reconciling member, payment, and attendance records at the pilot branch is at least 50% lower per week than the pre-launch baseline for comparable operating weeks.
- Members and staff can complete daily workflows in all three portals, and managers can trace discrepancies to the underlying records without maintaining a parallel set of pilot records.
- All Must-priority requirements are accepted.
- Required quality, security, and compliance outcomes are evidenced.