"""Run two live catalog checks. Save a new staging key only on explicit request."""
import argparse
import getpass
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from domain import groq_provider as provider
from domain.catalog import load_catalog
from domain.planner import generate_plan, deterministic_plan

parser = argparse.ArgumentParser()
parser.add_argument("--save-staging", action="store_true")
args = parser.parse_args()
os.environ.pop("GROQ_PARAMETER", None)
key = os.getenv("GROQ_API_KEY", "").strip()
if not key:
    sys.exit("GROQ_API_KEY environment variable is missing.")
if not key.startswith("gsk_"):
    sys.exit("Expected a Groq API key starting with gsk_")
os.environ["GROQ_API_KEY"] = key
catalog = load_catalog()
print("Model", provider.MODEL)
passed = 0
for label, counts, duration in [
    ("Cozy Short", (2, 1, 0), "short"),
    ("Competitive Standard", (0, 1, 2), "standard"),
]:
    agg = dict(zip(("cozy", "playful", "competitive"), counts))
    print(label, "fallback comparison", json.dumps(deterministic_plan(agg, duration, catalog)))
    try:
        plan = generate_plan(agg, duration, catalog, provider)
    except HTTPError as exc:
        print("FAIL Groq HTTP", exc.code)
        break
    except Exception as exc:
        print("FAIL", type(exc).__name__, getattr(exc, "message", ""))
    else:
        print("PASS groq", json.dumps(plan))
        passed += 1
if passed != 2:
    sys.exit("Live verification incomplete. No key saved.")
print("PASS 2/2")
if args.save_staging:
    import boto3
    session = boto3.Session(profile_name="jingleverse", region_name="ap-southeast-2")
    if session.client("sts").get_caller_identity()["Account"] != "545863790885":
        sys.exit("Wrong AWS account. No key saved.")
    session.client("ssm").put_parameter(Name="/jingleverse-staging/groq-api-key",
        Type="SecureString", Value=key, Overwrite=False)
    print("Created staging SecureString.")
