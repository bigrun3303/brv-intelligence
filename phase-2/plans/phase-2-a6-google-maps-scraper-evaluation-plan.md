# Phase 2-A6 — google-maps-scraper Real Tool Evaluation Plan

> **Goal:** evaluate whether google-maps-scraper (business data extraction from Google Maps) can become a real `COMPANY_VERIFICATION` tool in BRV after Phase 1 fixture-first E2E completion.

**Architecture:** google-maps-scraper remains a specialized external tool for Maps business data. BRV owns install/evaluation, raw-output capture, parse contract, and KEEP/DEFER/REJECT decision.

**Tech Stack:** Python, isolated venv, pip install, local files under `BRV/phase-2/`.

**Note:** This tool likely requires a browser (Playwright) to scrape Google Maps. The evaluation will verify if it can work in this WSL/Docker environment.

---

## 0. Scope

### Allowed

- Clone under `BRV/phase-2/external-tools/google-maps-scraper/`
- Install from source/PyPI
- Run local help/version
- Run at most 1 controlled single-company search with generous timeout
- Store raw outputs under `BRV/phase-2/evaluations/google-maps-scraper/`

### Not allowed

- Do not write `leads.db`
- Do not modify URL Manager
- Do not use paid APIs
- Do not run bulk scraping

---

## 1. Evaluation Questions

1. Can it install locally?
2. Does it require a browser (Playwright)?
3. Does it work in WSL/Docker headless mode?
4. What CLI arguments does it support?
5. Can it extract company data (name, phone, address, website)?
6. Does it return parseable output (JSON/CSV)?
7. Can its output map into BRV:
   - `COMPANY_CANDIDATE`
   - `PHONE_CONTACT_CANDIDATE`
   - `ADDRESS_CANDIDATE`
   - `EVIDENCE`

---

## 2. Sample

Use at most 1 sample in A6:

```json
{"query": "EMSTEEL Abu Dhabi", "purpose": "known large company for baseline"}
```

---

## 3. Medium Tasks

A6.1 Repo / Install Recon
A6.2 Isolated Environment + Help Command
A6.3 Single Company Dry Run
A6.4 Decision Report

---

## 4. Execution Sequence

```text
A6.1 Repo / Install Recon
A6.2 Isolated Environment + Help Command
A6.3 Single Company Dry Run
A6.4 Decision Report
```
