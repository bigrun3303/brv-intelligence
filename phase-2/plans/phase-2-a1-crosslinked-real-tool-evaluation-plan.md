# Phase 2-A1 — CrossLinked Real Tool Evaluation Plan

> **For Hermes:** This is a planning/evaluation task, not production integration. Do not modify URL Manager, `leads.db`, or real business data.

**Goal:** evaluate whether CrossLinked is worth integrating as a real `PEOPLE_DISCOVERY` tool after BRV Phase 1 fixture-first E2E completion.

**Architecture:** CrossLinked remains a specialized external tool. BRV owns the evaluation harness, inputs, outputs, adapter contract, evidence rules, and pass/fail decision. Real tool output must be normalized into existing BRV AdapterOutput shape before any future production integration.

**Tech Stack:** Python stdlib, BRV Phase 1 contracts, subprocess evaluation, local files under `BRV/phase-2/`.

---

## 0. Scope

### Allowed

- Clone/install CrossLinked only under:
  `BRV/phase-2/external-tools/crosslinked/`
- Run limited test commands against controlled sample companies.
- Store raw evaluation outputs under:
  `BRV/phase-2/evaluations/crosslinked/`
- Create evaluation notes and logs.

### Not allowed

- Do not log into LinkedIn.
- Do not use stealth browser.
- Do not call LinkedIn private/internal APIs.
- Do not run bulk scraping.
- Do not modify URL Manager.
- Do not write `leads.db`.
- Do not treat CrossLinked output as verified person/contact data.

---

## 1. Evaluation Questions

CrossLinked must answer these before integration:

1. Can it install locally in this WSL/container environment?
2. Does it require login or credentials?
3. What exact CLI arguments does it support?
4. Can it run in dry/public mode only?
5. Does it return parseable output: CSV, JSON, or stable text?
6. Can it find person names and titles for known company samples?
7. Can it infer email patterns without claiming verification?
8. What is the noise rate for B2B/steel-related companies?
9. Does it respect rate limits and bounded execution?
10. Can its output map cleanly into BRV AdapterOutput:
    - `PERSON_CANDIDATE`
    - `EMAIL_PATTERN` signal
    - `LINKEDIN_PUBLIC_SNIPPET` evidence

---

## 2. Sample Set

Use 3–5 sample companies only. Start with fixture-safe examples:

```json
[
  {
    "sampleId": "sample_abcsteel_fixture",
    "companyName": "ABC Building Materials LLC",
    "domain": "abcsteel.com",
    "country": "UAE",
    "expectedUse": "fixture sanity only"
  },
  {
    "sampleId": "sample_public_large_steel",
    "companyName": "EMSTEEL",
    "domain": "emsteel.com",
    "country": "UAE",
    "expectedUse": "public large company sanity"
  }
]
```

Do not expand beyond 5 companies in A1.

---

## 3. Evaluation Output Contract

Every run writes one JSON file:

`BRV/phase-2/evaluations/crosslinked/<sampleId>/evaluation.json`

Shape:

```json
{
  "toolName": "crosslinked",
  "phase": "phase-2-a1-evaluation",
  "sampleId": "sample_abcsteel_fixture",
  "status": "NOT_RUN|INSTALL_FAILED|RUN_FAILED|PARSE_FAILED|COMPLETED",
  "requiresLogin": false,
  "networkAccess": true,
  "realToolsCalled": true,
  "leadsDbWritten": false,
  "command": [],
  "rawOutputPath": "raw.txt",
  "parsed": {
    "people": [],
    "emailPatterns": [],
    "evidence": []
  },
  "quality": {
    "personCount": 0,
    "procurementTitleCount": 0,
    "noiseNotes": []
  },
  "decision": "KEEP|DEFER|REJECT|UNKNOWN"
}
```

---

## 4. Medium Tasks

### A1.1 — Repo/Install Recon

Goal: determine installability and CLI surface.

Steps:

1. Create `BRV/phase-2/external-tools/crosslinked/`.
2. Clone the repo there only if user approves implementation.
3. Inspect README and CLI entrypoint.
4. Record install requirements.
5. Do not run against LinkedIn yet.

Checkpoint evidence:

- repo path exists;
- README/CLI file found;
- install command documented;
- login requirement noted.

### A1.2 — Local Help Command Evaluation

Goal: run only local help/version command.

Allowed examples:

```bash
python3 crosslinked.py --help
python3 crosslinked.py -h
```

Checkpoint evidence:

- exit code;
- first 80 lines of help output;
- supported args;
- whether company/domain can be passed without login.

### A1.3 — Single Sample Dry Run

Goal: if safe and public-only, run exactly one sample.

Rules:

- one company only;
- timeout <= 120 seconds;
- no login;
- no stealth;
- no retry loop;
- raw output saved.

Checkpoint evidence:

- command array;
- exit code;
- output path;
- whether names/titles are present.

### A1.4 — Parser Spike

Goal: write a parser for whatever CrossLinked returns.

Parser output must map to BRV-like structures:

```json
{
  "people": [
    {"name": "...", "title": "...", "company": "...", "source": "crosslinked"}
  ],
  "emailPatterns": ["first.last"],
  "evidence": []
}
```

No final scoring. No verification claims.

### A1.5 — Decision Report

Goal: decide whether CrossLinked moves to real-runner integration.

Decision criteria:

- KEEP: installs, public-only run possible, output parseable, useful person/title data.
- DEFER: installs but unstable/noisy or needs more samples.
- REJECT: requires login, private API, stealth, or produces unusable output.

---

## 5. Acceptance Criteria

Phase 2-A1 passes only if:

1. No URL Manager files changed.
2. No `leads.db` write occurred.
3. CrossLinked evaluation outputs are stored only under `BRV/phase-2/evaluations/crosslinked/`.
4. Every real tool command is recorded as argv array.
5. Every result has explicit status and error notes.
6. Decision is `KEEP`, `DEFER`, or `REJECT` with evidence.

---

## 6. Next Step After Plan Approval

Recommended execution sequence:

```text
A1.1 Repo/Install Recon
A1.2 Help Command Evaluation
A1.3 One Sample Dry Run
A1.4 Parser Spike
A1.5 Decision Report
```

Stop after every subtask for checkpoint review.
