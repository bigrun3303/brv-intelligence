# Phase 2-A2 — EmailFinder Real Tool Evaluation Plan

> **For Hermes:** This is an evaluation plan, not production integration. Do not modify URL Manager, `leads.db`, or real business data.

**Goal:** evaluate whether EmailFinder can become a real `EMAIL_DISCOVERY` tool in BRV after Phase 1 fixture-first E2E completion.

**Architecture:** EmailFinder remains a specialized external tool for domain-based public email discovery. BRV owns install/evaluation, raw-output capture, parse contract, quality judgment, and KEEP/DEFER/REJECT decision.

**Tech Stack:** Python stdlib, isolated venv, subprocess evaluation, local files under `BRV/phase-2/`.

---

## 0. Scope

### Allowed

- Clone/install EmailFinder only under:
  `BRV/phase-2/external-tools/emailfinder/`
- Run local help/version commands.
- Run at most 2–3 controlled domain samples.
- Store raw outputs under:
  `BRV/phase-2/evaluations/emailfinder/`
- Parse outputs into BRV-like email candidates and evidence.

### Not allowed

- Do not write `leads.db`.
- Do not modify URL Manager.
- Do not treat discovered emails as verified people.
- Do not run bulk domain scans.
- Do not use paid APIs.
- Do not bypass CAPTCHA or search engine restrictions.

---

## 1. Evaluation Questions

EmailFinder must answer:

1. Can it install locally in this WSL/container environment?
2. Does it require API keys, login, or paid services?
3. What exact CLI arguments does it support?
4. Does it accept a domain directly?
5. Which search engines does it query?
6. Does it return parseable output?
7. Can it find public company-domain emails?
8. Can it distinguish company-domain emails from external/free emails?
9. Can results map into BRV AdapterOutput:
   - `EMAIL_CONTACT_CANDIDATE`
   - `EMAIL_PATTERN` signal if pattern inferable
   - `PUBLIC_WEB_SNIPPET` or `SEARCH_RESULT_SNIPPET` evidence

---

## 2. Sample Set

Use at most 3 samples in A2:

```json
[
  {
    "sampleId": "sample_emsteel",
    "domain": "emsteel.com",
    "country": "UAE",
    "purpose": "large public company domain"
  },
  {
    "sampleId": "sample_lucky_star_scaffold",
    "domain": "scaffoldingrental.ae",
    "country": "UAE",
    "purpose": "small target-style company domain"
  }
]
```

---

## 3. Evaluation Output Contract

Every sample run writes:

`BRV/phase-2/evaluations/emailfinder/<sampleId>/evaluation.json`

Shape:

```json
{
  "toolName": "emailfinder",
  "phase": "phase-2-a2-evaluation",
  "sampleId": "sample_emsteel",
  "domain": "emsteel.com",
  "status": "NOT_RUN|INSTALL_FAILED|RUN_FAILED|PARSE_FAILED|COMPLETED",
  "requiresLogin": false,
  "requiresPaidApi": false,
  "networkAccess": true,
  "realToolsCalled": true,
  "leadsDbWritten": false,
  "command": [],
  "rawOutputPath": "raw.txt",
  "parsed": {
    "emails": [],
    "companyDomainEmails": [],
    "externalEmails": [],
    "emailPatterns": [],
    "evidence": []
  },
  "quality": {
    "emailCount": 0,
    "companyDomainEmailCount": 0,
    "genericEmailCount": 0,
    "personLikeEmailCount": 0,
    "noiseNotes": []
  },
  "decision": "KEEP|DEFER|REJECT|UNKNOWN"
}
```

---

## 4. Medium Tasks

### A2.1 — Repo / Install Recon

Goal: determine installability and CLI surface.

Steps:

1. Clone EmailFinder under `BRV/phase-2/external-tools/emailfinder/`.
2. Inspect README, setup, requirements, and CLI entrypoints.
3. Record whether it can be installed by pip/source.
4. Do not run searches yet.

Checkpoint evidence:

- repo exists;
- README/setup/requirements found;
- install command documented;
- login/API requirements noted.

### A2.2 — Isolated Environment + Help Command

Goal: create venv and run help/version only.

Steps:

1. Create `.venv` under EmailFinder repo.
2. Install dependencies into that venv only.
3. Run help/version command.
4. Save raw help output.

Checkpoint evidence:

- venv exists;
- install exit code;
- help exit code;
- supported args.

### A2.3 — Single Domain Dry Run

Goal: run exactly one safe domain sample.

Rules:

- one domain only;
- timeout <= 120 seconds;
- no retry loop;
- raw output saved;
- do not write `leads.db`.

Preferred first sample:

```text
emsteel.com
```

Checkpoint evidence:

- command argv array;
- exit code;
- raw output path;
- parsed email count;
- company-domain email count.

### A2.4 — Parser Spike

Goal: parse EmailFinder output into BRV-like structures.

Expected parsed form:

```json
{
  "emails": ["sales@example.com"],
  "companyDomainEmails": ["sales@example.com"],
  "externalEmails": [],
  "emailPatterns": ["first.last"],
  "evidence": []
}
```

No final verification claims. No person binding unless source explicitly supports it.

### A2.5 — Decision Report

Decision criteria:

- KEEP: installs, runs, outputs parseable company-domain emails with manageable noise.
- DEFER: installs but output is sparse/noisy or search engine access is unstable.
- REJECT: requires login/paid API/bulk scraping, cannot run, or output unusable.

---

## 5. Acceptance Criteria

Phase 2-A2 passes only if:

1. No URL Manager files changed.
2. No `leads.db` write occurred.
3. All outputs stored under `BRV/phase-2/evaluations/emailfinder/`.
4. Every command is recorded as argv array.
5. Every result has explicit status/error notes.
6. Decision is `KEEP`, `DEFER`, or `REJECT` with evidence.

---

## 6. Execution Sequence

```text
A2.1 Repo / Install Recon
A2.2 Isolated Environment + Help Command
A2.3 Single Domain Dry Run
A2.4 Parser Spike
A2.5 Decision Report
```

Stop after every subtask for checkpoint review.
