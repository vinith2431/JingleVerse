"""Publish the channel build to staging after SAM deployment."""

import sys, time, zipfile, io, re, hashlib
from urllib.request import Request, urlopen
from urllib.error import URLError
import boto3

origin = "https://main.d3hj5avomc832d.amplifyapp.com"
api = "https://7ohpc8uuy4.execute-api.ap-southeast-2.amazonaws.com"
branch = dict(appId="d3hj5avomc832d", branchName="main")


def check(ok, message):
    if not ok:
        raise SystemExit(message)


def preflight():
    req = Request(
        api + "/rooms",
        method="OPTIONS",
        headers={
            "Origin": origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    with urlopen(req, timeout=15) as r:
        check(
            r.headers.get("Access-Control-Allow-Origin") == origin
            and "POST" in r.headers.get("Access-Control-Allow-Methods", "")
            and {"authorization", "content-type"}
            <= set(
                r.headers.get("Access-Control-Allow-Headers", "")
                .lower()
                .replace(" ", "")
                .split(",")
            ),
            "Amplify origin must be allowed on the staging API. Check CORS.",
        )


from pathlib import Path

data = Path("site.zip").read_bytes()
with zipfile.ZipFile(io.BytesIO(data)) as z:
    index = z.read("index.html")
    paths = re.findall(rb'["](/assets/[^"]+)["]', index)
    check(len(paths) >= 2, "Missing built assets")
    assets = {n: z.read(n) for n in z.namelist() if n.startswith("assets/")}
    js = b"".join(v for k, v in assets.items() if k.endswith(".js"))
    check(
        all(
            t in js
            for t in (
                api.encode(),
                b"ap-southeast-2_ZT4QshmQv",
                b"6cgq11tbi4gahtis24i0npcc71",
                b"Tic-tac-toe",
                b"Host controls",
                b"Secret Santa",
                b"Listen along",
                b"Generate recap",
            )
        ),
        "Unexpected frontend settings",
    )
print("Validated release", hashlib.sha256(data).hexdigest()[:16])
if sys.argv[1:] == ["--offline"]:
    sys.exit(0)
check(sys.argv[1:] in (["--check"], ["--publish"]), "Unexpected arguments")
s = boto3.Session(profile_name="jingleverse", region_name="ap-southeast-2")
check(
    s.client("sts").get_caller_identity()["Account"] == "545863790885",
    "Wrong AWS account",
)
am = s.client("amplify")
app = am.get_app(appId=branch["appId"])["app"]
check(
    "https://main." + app["defaultDomain"] == origin
    and not app.get("repository")
    and app["name"] == "jingleverse-staging-web",
    "Unexpected Amplify app",
)
am.get_branch(**branch)
stack = s.client("cloudformation").describe_stacks(StackName="jingleverse-staging")[
    "Stacks"
][0]
out = {o["OutputKey"]: o["OutputValue"] for o in stack["Outputs"]}
check(
    out["ApiBaseUrl"].rstrip("/") == api
    and out["UserPoolId"] == "ap-southeast-2_ZT4QshmQv"
    and out["UserPoolClientId"] == "6cgq11tbi4gahtis24i0npcc71",
    "Unexpected staging configuration",
)
check(
    {p["ParameterKey"]: p["ParameterValue"] for p in stack["Parameters"]}.get(
        "GroqEnabled"
    )
    == "true",
    "Check Groq settings before updating.",
)
if sys.argv[1:] == ["--check"]:
    sys.exit(0)
url = s.client("lambda").get_function(FunctionName="jingleverse-staging-api")["Code"][
    "Location"
]
with urlopen(url, timeout=60) as response:
    with zipfile.ZipFile(io.BytesIO(response.read())) as deployed:
        check(
            all(
                deployed.read(n) == Path("backend", n).read_bytes()
                for n in ("hub.py", "app.py", "festival.py", "club.py")
            ),
            "Backend update not confirmed. Frontend unchanged.",
        )
preflight()


def live():
    for path in ["/", "/login", "/create-room", "/join-room", "/room/ABCDEFGH/lounge"]:
        with urlopen(origin + path, timeout=12) as r:
            html = r.read()
            if not all(p in html for p in paths):
                return False
    for name, expected in assets.items():
        with urlopen(origin + "/" + name, timeout=12) as r:
            if r.read() != expected:
                return False
    return True


try:
    if live():
        print("Already deployed and verified", origin)
        sys.exit(0)
except URLError:
    pass
dep = am.create_deployment(**branch)
try:
    with urlopen(
        Request(
            dep["zipUploadUrl"],
            data=data,
            method="PUT",
            headers={"Content-Type": "application/zip"},
        ),
        timeout=90,
    ) as r:
        check(200 <= r.status < 300, "Upload failed")
except URLError:
    raise SystemExit("Amplify upload failed") from None
job = dict(**branch, jobId=dep["jobId"])
am.start_deployment(**job)
for _ in range(100):
    status = am.get_job(**job)["job"]["summary"]["status"]
    print("Amplify", dep["jobId"], status, flush=True)
    if status == "SUCCEED":
        break
    check(status not in ("FAILED", "CANCELLED"), "Review the Amplify job")
    time.sleep(6)
else:
    raise SystemExit("Job pending. Check Amplify before retrying.")
for _ in range(25):
    try:
        if live():
            preflight()
            print("VERIFIED hosted routes, assets and API CORS", origin)
            sys.exit(0)
    except URLError:
        pass
    time.sleep(5)
raise SystemExit(
    "Hosting job succeeded but live verification is incomplete. Check the CDN and rewrites."
)
