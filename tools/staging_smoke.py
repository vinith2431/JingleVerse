"""Interactive two-user check for the JingleVerse staging stack only."""
import argparse
from getpass import getpass
import re
import time
from uuid import uuid4

import boto3
from botocore.exceptions import ClientError
import requests
from pycognito.aws_srp import AWSSRP


def login(client, outputs, label):
    email = input(f"{label} test email: ").strip()
    mode = input("Enter to sign in, 'new' to register or 'resend' for a new code: ").strip()
    if mode not in ("", "new", "resend"):
        raise SystemExit("Unknown sign-in choice.")
    password = getpass("Test account password: ")
    args = dict(ClientId=outputs["UserPoolClientId"], Username=email)
    confirm = mode == "resend"
    if mode == "new":
        result = client.sign_up(**args, Password=password,
                                UserAttributes=[{"Name": "email", "Value": email}])
        confirm = not result["UserConfirmed"]
    if mode == "resend":
        client.resend_confirmation_code(**args)
    if confirm:
        client.confirm_sign_up(**args, ConfirmationCode=getpass("Email confirmation code: ").strip())
    srp = AWSSRP(username=email, password=password, pool_id=outputs["UserPoolId"],
                 client_id=args["ClientId"], client=client)
    return srp.authenticate_user()["AuthenticationResult"]["AccessToken"]


def play(call, required_source=None):
    created = call(0, "/rooms", {"name": "Staging check", "displayName": "Host"})
    path = "/rooms/" + created["room"]["roomId"]
    guest = call(1, path + "/join", {"displayName": "Guest", "inviteToken": created["inviteToken"]})["room"]
    if guest["selfId"] == guest["hostId"] or len(guest["members"]) != 2:
        raise SystemExit("Use two distinct accounts.")
    view = call(0, path)["room"]

    def act(player, kind, **data):
        return call(player, path + "/actions", {
            "actionId": str(uuid4()), "phaseId": view["phaseId"], "type": kind, "data": data
        })["room"]

    act(0, "set_vibe", vibe="cozy")
    act(1, "set_vibe", vibe="playful")
    view = act(0, "start", duration="short")
    for _ in range(12):
        phase = view["phase"]
        print(phase, "version", view["version"])
        if phase == "COMPLETE":
            other = call(1, path)["room"]
            if (other["phase"] != phase or other["scores"] != view["scores"]
                    or len(view["ornaments"]) != 2 or other["ornaments"] != view["ornaments"]):
                raise SystemExit("Final views disagree or ornaments missing.")
            source = view["plan"]["source"]
            print("Planner source:", source)
            if required_source and source != required_source:
                raise SystemExit(f"Expected {required_source}, got {source}")
            return view
        if phase in ("WARMUP", "QUIZ_QUESTION"):
            act(0, "respond", optionIndex=0)
            act(1, "respond", optionIndex=1)
        elif phase == "ORNAMENTS":
            act(0, "add_ornament", color="red", shareText=False)
            act(1, "add_ornament", color="gold", shareText=False)
        elif phase not in ("QUIZ_REVEAL", "PLANNING"):
            raise SystemExit("Unexpected phase.")
        for _ in range(22):
            view = call(0, path)["room"]
            if view["canAdvance"]:
                break
            time.sleep(1)
        else:
            raise SystemExit("Host could not advance.")
        view = act(0, "advance")
    raise SystemExit("Party did not finish.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--require-bedrock", action="store_true")
    group.add_argument("--require-groq", action="store_true")
    args = parser.parse_args()
    session = boto3.Session(profile_name="jingleverse", region_name="ap-southeast-2")
    stack = session.client("cloudformation").describe_stacks(StackName="jingleverse-staging")["Stacks"][0]
    outputs = {item["OutputKey"]: item["OutputValue"] for item in stack["Outputs"]}
    url = outputs["ApiBaseUrl"]
    if not re.fullmatch(r"https://[a-z0-9]+\.execute-api\.ap-southeast-2\.amazonaws\.com", url):
        raise SystemExit("Unexpected staging endpoint.")
    print("Staging endpoint", url, "AI enabled", outputs["AiEnabled"])
    required = "groq" if args.require_groq else "bedrock" if args.require_bedrock else None
    if required and outputs["AiEnabled"] != "true":
        raise SystemExit("Enable the planner in staging first.")
    client = session.client("cognito-idp")
    tokens = [login(client, outputs, label) for label in ("Host", "Guest")]

    def call(user, path, body=None):
        r = requests.request("GET" if body is None else "POST", url + path, json=body,
                             headers={"Authorization": "Bearer " + tokens[user]},
                             timeout=35, allow_redirects=False)
        if r.status_code not in (200, 201):
            raise SystemExit(f"API failed: HTTP {r.status_code}, request {r.headers.get('x-request-id', r.headers.get('apigw-requestid'))}")
        return r.json()

    final = play(call, required)
    table = session.resource("dynamodb").Table(outputs["RoomTableName"])
    row = table.get_item(Key={"roomId": final["roomId"]}, ConsistentRead=True,
                         ProjectionExpression="#p, #v", ExpressionAttributeNames={
                             "#p": "phase", "#v": "version"})["Item"]
    if row["phase"] != "COMPLETE" or row["version"] != final["version"]:
        raise SystemExit("Stored room differs from API response.")
    print("PASS: two users, shared scores, ornaments and DynamoDB persistence.")


if __name__ == "__main__":
    try:
        main()
    except ClientError as exc:
        raise SystemExit(exc.response["Error"]["Code"]) from None
    except Exception as exc:
        raise SystemExit(f"Check failed: {type(exc).__name__}") from None
