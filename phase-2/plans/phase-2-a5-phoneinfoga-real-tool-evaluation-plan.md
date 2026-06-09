# Phase 2-A5 — PhoneInfoga Real Tool Evaluation Plan

> **Goal:** evaluate whether PhoneInfoga can become a real `PHONE_VERIFICATION` tool in BRV after Phase 1 fixture-first E2E completion.

**Architecture:** PhoneInfoga remains a specialized external phone number OSINT tool. BRV owns install/evaluation, raw-output capture, parse contract, and KEEP/DEFER/REJECT decision.

**Tech Stack:** Go binary or Python; isolated execution under `BRV/phase-2/`.

---

## 0. Scope

### Allowed

- Clone / download PhoneInfoga under `BRV/phase-2/external-tools/phoneinfoga/`
- Run local help/version commands
- Run at most 2 controlled single-phone tests
- Store raw outputs under `BRV/phase-2/evaluations/phoneinfoga/`

### Not allowed

- Do not write `leads.db`
- Do not modify URL Manager
- Do not use paid APIs
- Do not run bulk phone scanning

---

## 1. Evaluation Questions

1. Can it install / run locally?
2. Is it a Go binary, Python package, or Docker image?
3. What CLI arguments does it support?
4. Can it accept a single phone number?
5. Does it require API keys?
6. Does it return parseable output (JSON)?
7. Can it validate country/format/carrier?
8. Can its output map into BRV:
   - `VERIFICATION_SIGNAL`
   - `PHONE_COUNTRY_MATCH`, `PHONE_FORMAT_VALID`, `PHONE_CARRIER_FOUND`

---

## 2. Sample Set

Use at most 2 phone numbers:

```json
[
  {"phone": "+971 50 123 4567", "purpose": "known UAE mobile number"},
  {"phone": "+971 2 5511187", "purpose": "EMSTEEL landline from Phase 1 fixture"}
]
```

---

## 3. Medium Tasks

A5.1 Repo / Install Recon
A5.2 Isolated Environment + Help Command
A5.3 Single Phone Dry Run
A5.4 Parser Spike + Decision Report

---

## 4. Execution Sequence

```text
A5.1 Repo / Install Recon
A5.2 Isolated Environment + Help Command
A5.3 Single Phone Dry Run
A5.4 Parser Spike + Decision Report
```
