# Phase 2-A4 — holehe Real Tool Evaluation Plan

> **Goal:** evaluate whether holehe (email-to-registered-accounts tool) can become a real `EMAIL_VERIFICATION` tool in BRV after Phase 1 fixture-first E2E completion.

**Architecture:** holehe remains a specialized external tool for email activity checking. BRV owns install/evaluation, raw-output capture, parse contract, and KEEP/DEFER/REJECT decision.

**Tech Stack:** Python, isolated venv, pip install or subprocess, local files under `BRV/phase-2/`.

---

## 0. Scope

### Allowed

- Clone holehe under `BRV/phase-2/external-tools/holehe/`
- Install from PyPI or source
- Run local help/version commands
- Run at most 2 controlled single-email tests
- Store raw outputs under `BRV/phase-2/evaluations/holehe/`

### Not allowed

- Do not write `leads.db`
- Do not modify URL Manager
- Do not use paid APIs
- Do not run bulk email checking
- Do not treat holehe results as verified contact data

---

## 1. Evaluation Questions

1. Can it install locally?
2. Does it require API keys or login?
3. What CLI arguments does it support?
4. Does it accept a single email?
5. Does it return parseable output?
6. Can it detect activity signals for known test emails?
7. Can its output map into BRV:
   - `VERIFICATION_SIGNAL`
   - `EMAIL_ACTIVITY` signal type

---

## 2. Sample Set

Use at most 2 test emails in A4:

```json
[
  {"email": "test@example.com", "purpose": "known generic email for baseline"},
  {"email": "contactus@emsteel.com", "purpose": "real company email for activity check"}
]
```

---

## 3. Medium Tasks

A4.1 Repo / Install Recon
A4.2 Isolated Environment + Help Command
A4.3 Single Email Dry Run
A4.4 Parser Spike + Decision Report

---

## 4. Execution Sequence

```text
A4.1 Repo / Install Recon
A4.2 Isolated Environment + Help Command
A4.3 Single Email Dry Run
A4.4 Parser Spike + Decision Report
```
