# payouts-worker

Nightly contractor payouts for the Adavori platform. It reads a batch file, creates the
payees that do not exist yet and sends one transfer per line from the partner's account.

## Setup

    python3 -m venv .venv && . .venv/bin/activate
    pip install -r requirements.txt
    cp .env.example .env

`.env` needs the partner's live key. Ask platform-ops for it; do not use a sandbox key
here, sandbox keys only move sandbox money.

## Run

    python worker.py batch.csv --dry-run
    python worker.py batch.csv

A batch line is `name,iban_or_address,amount_minor`; lines starting with `#` are skipped.
A transfer above the partner's limit comes back as `held`: approve it in the partner console
(https://api.adavori.com/console) or ask the payments-ops agent
(https://ops-ai.adavori.com/mcp) to.
