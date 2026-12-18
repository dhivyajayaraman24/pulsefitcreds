@FEAT-000
Feature: FEAT-000 Foundation
  The preview foundation proves the application is healthy, can create a
  repeatable preview operator account, and only discloses credential hints when
  that display is explicitly enabled.

  @FAC-001
  Scenario: Preview home confirms backend readiness
    Given the preview application is open on the home page
    When the home page checks backend readiness
    Then the backend health resource reports that the service is ready

  @FAC-002
  Scenario: Preview operator seed is repeatable and protects signed-out pages
    Given a fresh preview database with initial login seeding enabled
    When the operator account is seeded twice
    Then the same operator account remains available without being changed
    When the operator signs in with the original runtime credentials
    Then the operator lands on the role home
    When the operator signs out
    Then the sign-in page is shown
    When the signed-out operator opens a protected page
    Then the operator is returned to sign-in

  @FAC-003
  Scenario: Preview credential hint follows display configuration
    Given the preview sign-in page has credential display enabled
    When the operator opens sign-in
    Then the configured initial email, role, and password are shown as a credential hint
    Given the preview sign-in page has credential display disabled
    When the operator opens sign-in
    Then sign-in is offered without a credential hint
