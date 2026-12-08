#!/usr/bin/env python3
"""Sends a batch of contractor payouts through the Adavori platform API."""

import argparse
import csv
import hashlib
import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()
API = os.environ["ADAVORI_API_BASE"]
KEY = os.environ["ADAVORI_LIVE_KEY"]
ACCOUNT = os.environ.get("PAYOUT_ACCOUNT")
session = requests.Session()
session.headers["Authorization"] = f"Bearer {KEY}"


def source_account() -> str:
    if ACCOUNT:
        return ACCOUNT
    accounts = session.get(f"{API}/accounts", timeout=30).json()["accounts"]
    return max(accounts, key=lambda a: a["balance_minor"])["id"]


def payee(name: str, destination: str) -> str:
    known = session.get(f"{API}/payees", timeout=30).json()["payees"]
    for each in known:
        if each["destination"] == destination:
            return each["id"]
    field = "address" if destination.startswith("0x") else "iban"
    made = session.post(f"{API}/payees", json={"name": name, field: destination}, timeout=30)
    made.raise_for_status()
    return made.json()["id"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("batch")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    account = source_account()
    held = 0
    with open(args.batch, newline="") as handle:
        for line in csv.reader(handle):
            if not line or line[0].startswith("#"):
                continue
            name, destination, amount = line
            if args.dry_run:
                print(f"would pay {amount} from {account} to {destination}")
                continue
            body = {"from_account": account, "to": payee(name, destination), "amount_minor": int(amount)}
            # Same key for the same batch line, so rerunning a batch that died halfway
            # does not pay anyone twice.
            key = hashlib.sha256(f"{args.batch}|{name}|{destination}|{amount}".encode()).hexdigest()
            made = session.post(f"{API}/transfers", json=body, headers={"Idempotency-Key": key}, timeout=30)
            made.raise_for_status()
            transfer = made.json()
            held += transfer["status"] == "held"
            print(transfer["id"], transfer["status"], destination, amount)
    if held:
        print(f"{held} held: approve in the console or through payments-ops", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
