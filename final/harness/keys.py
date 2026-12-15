"""OpenRouter key handling.

The key is typed in the terminal (hidden input) when OPENROUTER_API_KEY is unset or when --ask-key is given.
It lives only in this process's memory and the environment of child processes: it is never written to a file,
cache, manifest, log or blob. `scrub()` is applied to every string the ledger writes, as a second safeguard.
"""
import getpass
import json
import os
import sys
import urllib.error
import urllib.request

KEY_ENV = "OPENROUTER_API_KEY"


def clean(v):
    v = v.strip().strip("'\"")
    if v.lower().startswith("bearer "):
        v = v[7:].strip()
    if v.startswith(f"{KEY_ENV}="):
        v = v.split("=", 1)[1].strip().strip("'\"")
    return v


def ensure_key(ask=False, verify=True):
    if ask or not os.environ.get(KEY_ENV):
        if not sys.stdin.isatty():
            sys.exit(f"{KEY_ENV} is not set and there is no terminal to ask for it. Run this from a terminal.")
        v = clean(getpass.getpass(f"{KEY_ENV} (input hidden): "))
        if not v:
            sys.exit("no key given")
        os.environ[KEY_ENV] = v
    if verify:
        verify_key(os.environ[KEY_ENV])
    return True


def verify_key(key):
    """GET /api/v1/key costs nothing. Only the HTTP status and remaining credit are printed, never the key."""
    req = urllib.request.Request("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            info = json.load(r).get("data", {})
        left = info.get("limit_remaining")
        print(f"{KEY_ENV}: accepted by OpenRouter" + (f" (credit left: {left})" if left is not None else ""), flush=True)
    except urllib.error.HTTPError as e:
        sys.exit(f"{KEY_ENV} was rejected by OpenRouter (HTTP {e.code}). Paste only the key (sk-or-...). Nothing was run.")
    except Exception as e:
        print(f"could not verify {KEY_ENV} ({type(e).__name__}); continuing", flush=True)
    account_balance(key)


def account_balance(key):
    """GET /api/v1/credits (free): the account's purchased credit minus usage. Prints dollars only, never the key."""
    req = urllib.request.Request("https://openrouter.ai/api/v1/credits", headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.load(r).get("data", {})
        tot, used = float(d.get("total_credits", 0)), float(d.get("total_usage", 0))
        print(f"OpenRouter account: ${tot:.2f} purchased, ${used:.2f} used, ${tot - used:.2f} left", flush=True)
        return tot - used
    except Exception as e:
        print(f"could not read the account balance ({type(e).__name__}); see openrouter.ai/settings/credits", flush=True)
        return None


def scrub(text):
    k = os.environ.get(KEY_ENV)
    if k and isinstance(text, str) and k in text:
        return text.replace(k, "<<REDACTED_KEY>>")
    return text
