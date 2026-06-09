# Phase 2-A3 — theHarvester Real Tool Evaluation Plan

> **For Hermes:** This is an evaluation plan, not production integration. Do not modify URL Manager, `leads.db`, or real business data.

**Goal:** evaluate whether theHarvester (a multi-source email/domain OSINT tool) can become a real `DOMAIN_OSINT` tool in BRV after Phase 1 fixture-first E2E completion.

**Architecture:** theHarvester remains a specialized external tool. BRV owns install/evaluation, raw-output capture, parse contract, and KEEP/DEFER/REJECT decision.

**Tech Stack:** Python stdlib, isolated venv, subprocess evaluation, local files under `BRV/phase-2/`.

---

## 0. Scope

### Allowed

- Clone theHarvester under:
  `BRV/phase-2/external-tools/theharvester/`
- Run local help/version commands.
- Run at most 2 controlled domain samples via public sources.
- Restrict to `-b` (source) flags that are free/public.
- Store raw outputs under:
  `BRV/phase-2/evaluations/theharvester/`

### Not allowed

- Do not write `leads.db`.
- Do not modify URL Manager.
- Do not use API keys requiring paid services.
- Do not run aggressive bulk scans.
- Do not bypass CAPTCHA.

---

## 1. Evaluation Questions

1. Can it install locally?
2. Does it require API keys?
3. What are the `-b` (source) flags available?
4. Can it accept a domain directly?
5. Can it output stable CSV / JSON / text?
6. Does it find emails or hosts for known sample domains?
7. What is the noise level?
8. Can results map into BRV AdapterOutput:
   - `EMAIL_CONTACT_CANDIDATE`
   - `HOST_CANDIDATE` if applicable
   - `PUBLIC_OSINT_EVIDENCE`

---

## 2. Sample Set

Use at most 2 samples in A3:

```json
[
  { "domain": "emsteel.com", "purpose": "large public company" },
  { "domain": "scaffoldingrental.ae", "purpose": "small target-style company" }
]
```

---

## 3. Evaluation Output Contract

`BRV/phase-2/evaluations/theharvester/<sampleId>/evaluation.json`

---

## 4. Medium Tasks

A3.1 Repo / Install Recon
A3.2 Isolated Environment + Help Command
A3.3 Single Domain Dry Run (emsteel.com)
A3.4 Second Domain Dry Run (if first yields results)
A3.5 Parser Spike
A3.6 Decision Report

---

## 5. Execution Sequence

```text
A3.1 Repo / Install Recon
A3.2 Isolated Environment + Help Command
A3.3 Single Domain Dry Run
A3.4 Second Domain Dry Run
A3.5 Parser Spike
A3.6 Decision Report
```
