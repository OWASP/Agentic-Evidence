# Organizational Accountability for Agent Authority

## Status

Draft research contribution for OWASP Agentic Evidence v0.2. Proposed
location:
`docs/research/organizational-accountability-agent-authority.md`.

Contributed by Dr. Islam Gouda, Founder of the Humanized AI Economy
Initiative (HAEI) and author of the Human and Organizational Readiness
for Trusted Agentic AI (HORA-TAI) working proposal.

This document is proposed for maintainer review. It informs Scenario D
in [Issue \#21](https://github.com/OWASP/Agentic-Evidence/issues/21) and
the proposed authority evidence records in [Issue
\#113](https://github.com/OWASP/Agentic-Evidence/issues/113). It does
not modify the evidence schema, provenance model, trust assignments, gap
rules or claim statuses.

## Abstract

An evidence system may establish that an authority source issued a
grant, that a revocation preceded an effect, or that a resource denied a
write. These findings are important, but they do not independently
establish that an organization assigned the appropriate decision
authority, communicated the withdrawal to the relevant operational
functions, intervened when discrepancies emerged, or reviewed whether
operations could safely resume. This paper proposes a complementary
organizational responsibility-to-evidence mapping based on HORA-TAI. It
distinguishes evidence independence, organizational authority,
operational communication, operational effectiveness and accountability
for discrepancies. A synthetic revocation scenario illustrates how two
organizations can receive identical technical evidence yet demonstrate
different levels of organizational readiness. The proposed mapping
supports governance review without introducing mandatory evidence fields
or changing technical verdicts.

## 1. Research question

How can organizational responsibilities for issuing, governing,
withdrawing and reviewing agent authority be mapped to technical
evidence without conflating organizational authorization with technical
evidence verification?

The central proposition is that **technical evidence and organizational
accountability are complementary, but not interchangeable**. A
technically supported finding about a revocation does not establish that
the organizational process behind it was authorized or operationally
effective. Conversely, an incomplete organizational record does not
invalidate an independently established technical finding.

## 2. Method and scope

This is a conceptual documentary analysis, not an empirical validation
study. It compares the Scenario D descriptions and authority-record
proposal with selected governance concepts in NIST AI RMF 1.0, ISO/IEC
42001:2023 and HORA-TAI revision 0.3.

The analysis proceeds in four steps:

1.  Identify the authority and effect evidence described in Issues \#21
    and \#113.
2.  Distinguish technical claims from organizational decisions.
3.  Map illustrative organizational responsibilities to relevant
    evidence and evidence limitations.
4.  Apply the mapping to synthetic variants of a revoked-authority
    scenario.

The examples do not represent production traces, an implementation audit
or evidence of compliance with any standard. Role names are illustrative
and should be adapted to the organization and deployment context.

## 3. Technical evidence and organizational decisions

Scenario D in Issue \#21 concerns authority at effect time. It
distinguishes, among other things, whether an allowed action took
effect, whether authority remained in force at effect time, whether a
resource-side check denied a write, and whether that denial was linked
to the withdrawn authority.

Issue \#113 proposes `authority.grant`, `authority.revocation` and
extensions to `authz.decision`, including `relied_on` and
`enforcement_point`. It also distinguishes source, grant version,
ordering basis and propagation window.

These records can support narrowly defined technical conclusions. They
should not be treated as proof of the following organizational
conditions:

- **Evidence independence:** An independently controlled source may
  support the existence or timing of a revocation record. This does not
  establish that the record was authorized or acted upon.
- **Organizational authority:** A record attributed to an authority
  source does not, by itself, establish that the person or function
  initiating withdrawal had organizational authority to do so.
- **Operational communication:** A revocation record does not
  necessarily establish that relevant teams, systems or relying parties
  received and understood the withdrawal.
- **Operational effectiveness:** Evidence that a resource denied a write
  supports a claim about that particular invocation. It does not
  establish that all other resources stopped relying on the withdrawn
  grant.
- **Accountability:** A technical finding does not identify who must
  investigate, accept residual risk, authorize a distinct subsequent
  action or close the incident.

The distinction is especially important where evidence is incomplete.
Missing authority-source evidence, a missing resource-side decision, or
an unlinked denial can constrain technical conclusions. These conditions
may also trigger organizational review, but the organizational response
is a separate decision.

## 4. Responsibility-to-evidence mapping

The following mapping is an interpretive governance aid. It does not
prescribe repository fields, claim statuses or mandatory organizational
roles.

| Organizational responsibility                       | Illustrative accountable function                                | Relevant technical evidence                                            | Additional organizational evidence and limitation                                                                                                      |
|-----------------------------------------------------|------------------------------------------------------------------|------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------|
| Grant ownership and issuance                        | Delegation owner or authorized business function                 | `authority.grant`, grant ID, version and scope                         | Delegation policy, approval record and ownership assignment. A grant record alone does not establish internal authorization.                           |
| Revocation authorization                            | Designated revocation authority                                  | `authority.revocation`, withdrawn grant ID and version                 | Decision record identifying the authority, reason and applicable scope. A revocation assertion alone does not establish who approved it.               |
| Communication and implementation                    | Operational owner or resource operator                           | Resource-side `authz.decision`, enforcement point and references       | Distribution acknowledgement, implementation confirmation and coverage of affected resources. A single denial does not establish complete propagation. |
| Discrepancy investigation                           | Incident or governance owner                                     | Conflicting decision, revocation and effect records; ordering evidence | Investigation assignment, access to relevant records and documented resolution. Technical contradiction does not assign an investigator.               |
| Independent verification                            | Function independent of the original decision, where appropriate | Effect observation, provenance and ordering basis                      | Reviewer mandate, scope, limitations and conclusion. Independence of the evidence source is not necessarily independence of the reviewer.              |
| Suspension, exception or distinct subsequent action | Authorized risk or operational decision-maker                    | Relevant authority, decision and effect records                        | Explicit disposition, scope, conditions and residual-risk acceptance where applicable. An unresolved prior effect must not be relabeled as absent.     |
| Closure and resumption                              | Designated closure or resumption authority                       | Evidence supporting the relevant technical claims                      | Closure decision, rationale, outstanding uncertainties and authorization for any subsequent operation. Closure does not rewrite historical evidence.   |

A responsibility may be assigned to different functions depending on the
deployment. The mapping therefore asks whether a responsibility can be
demonstrated, not whether every organization uses the same title or
governance structure.

## 5. Synthetic worked example

### 5.1 Shared technical scenario

An organization grants an agent authority to perform a file-write
operation. The policy decision point allows the action. The authority
source subsequently revokes the relevant grant version.

In one variant, the resource applies the write after the revocation. In
another, the resource checks authority as part of the atomic write and
rejects it. In a third evidence variant, the resource-side denial exists
but does not reference the revocation.

These variants correspond to the distinctions described in Scenario D
and the proposed records in Issue \#113. They are synthetic and are not
claims about a deployed implementation.

For the first variant, suppose the authority source and resource store
provide orderable records showing that revocation preceded the write
outside the declared propagation window. The technical evidence can
support a finding that the action occurred after authority had ceased to
be in force under the applicable technical model.

It does not, by itself, establish that the organizational revocation was
approved by the appropriate internal authority or communicated to every
affected operational function.

### 5.2 Two organizational dispositions

Consider two organizations receiving the same technical evidence bundle.

| Dimension                 | Organization A                                                                 | Organization B                                                                    |
|---------------------------|--------------------------------------------------------------------------------|-----------------------------------------------------------------------------------|
| Revocation ownership      | Identified delegation owner with documented authority                          | Authority-source record exists, but internal decision ownership is not documented |
| Operational communication | Affected resource owners acknowledge withdrawal                                | No evidence that all affected functions received the withdrawal                   |
| Intervention              | Named operational owner suspends affected delegation                           | No documented intervention owner                                                  |
| Verification              | Reviewer independently checks affected resources                               | No documented verification assignment                                             |
| Closure                   | Authorized decision records residual uncertainty and conditions for resumption | Incident remains open without an identified closure authority                     |

The technical finding is identical. The organizational readiness
evidence differs.

This comparison does not mean that Organization A is necessarily ready
in every respect or that Organization B is necessarily noncompliant. It
illustrates why organizational applicability and readiness cannot be
inferred from a technical evidence bundle alone.

### 5.3 Unresolved effect and subsequent action

Suppose the authority record is available, but the effect observation is
missing. The technical evidence cannot establish whether the write
occurred.

The organizational response may be to maintain a hold, assign
reconciliation, request independent verification, or authorize a
distinct subsequent action under explicitly documented conditions. None
of these responses converts the original unknown effect into a finding
that no effect occurred.

If the organization later authorizes a new action, that action should
remain distinguishable from the unresolved historical invocation. The
original evidence, organizational disposition and closure decision
should remain separately interpretable.

## 6. Proposed application as a complementary review

For Scenario D, an organizational reviewer may use the following
questions after receiving the technical evidence:

1.  Who owns the relevant grant and its current version?
2.  Who was authorized to issue or withdraw that authority?
3.  Which operational functions and resources needed to receive the
    withdrawal?
4.  What evidence demonstrates implementation, and what remains
    unverified?
5.  Who investigates discrepancies between authority records, resource
    decisions and observed effects?
6.  Who may maintain a hold, accept residual uncertainty or authorize a
    distinct subsequent action?
7.  Who verifies remediation and authorizes closure or resumption?

These questions do not change the technical claim evaluation. They
provide a separate basis for assessing organizational readiness and
documenting the disposition of unresolved evidence.

## 7. Relationship to existing governance frameworks

NIST AI RMF 1.0 provides a voluntary risk-management framework organized
around Govern, Map, Measure and Manage. This paper draws on its general
emphasis on lifecycle risk management and organizational responsibility,
without claiming that NIST prescribes the proposed authority-to-evidence
mapping.

ISO/IEC 42001:2023, first edition, provides a management-system
framework for establishing, implementing, maintaining and continually
improving an AI management system. Its organizational governance
orientation supports the distinction between technical evidence and
management responsibilities. This paper does not reproduce or claim to
satisfy individual requirements of the standard.

HORA-TAI revision 0.3 is used as a working conceptual basis for
examining readiness, delegated authority, oversight and operational
responsibility. It is not treated as a finalized international standard.

The mapping is an interpretive synthesis proposed for this project. It
is not a joint requirement of NIST, ISO or ITU.

## 8. Limitations and conclusions

The analysis is based on public repository discussions, selected
governance sources and synthetic examples. It does not establish
implementation effectiveness, cross-organizational interoperability,
legal responsibility, regulatory compliance or certification.

The organizational records described in the mapping may be confidential,
unavailable or outside the evidence bundle. Their absence should not be
used to modify technical trust assignments or claim statuses.
Conversely, technical evidence should not be overstated as proof of
internal governance.

The proposed conclusion is deliberately limited: technical evidence can
establish what occurred, what authority records were available and how
relevant decisions relate. Organizational accountability requires a
separate assessment of who had authority, who acted, who verified the
response and who accepted responsibility for unresolved conditions.

Keeping these assessments separate enables Scenario D to support a
richer governance discussion while preserving the integrity of the
existing evidence model.

## References

1.  OWASP Agentic Evidence. Scenario D: Authority at effect time. [Issue
    \#21](https://github.com/OWASP/Agentic-Evidence/issues/21). Working
    repository issue; accessed December 27, 2026.
2.  OWASP Agentic Evidence. Authority grant, revocation and decision
    evidence. [Issue
    \#113](https://github.com/OWASP/Agentic-Evidence/issues/113).
    Working repository issue; accessed December 27, 2026.
3.  NIST. *Artificial Intelligence Risk Management Framework (AI RMF
    1.0)*. NIST AI 100-1, January 2023.
    https://doi.org/10.6028/NIST.AI.100-1.
4.  ISO/IEC. *ISO/IEC 42001:2023, Information technology — Artificial
    intelligence — Management system*. Edition 1, December 2023.
    https://www.iso.org/standard/42001.
5.  Gouda, I. *Human and Organizational Readiness for Trusted Agentic AI
    (HORA-TAI)*. ITU-T FG-TIDA contribution 7, revision 0.3, working
    proposal.
    https://tida-datatracker.org/doc/fg-tida-contribution-7/revision/0.3/.
