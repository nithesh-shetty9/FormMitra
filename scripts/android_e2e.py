#!/usr/bin/env python3
"""End-to-end check of the APK on a device or emulator against a running backend.

Needs: adb, the APK installed, a backend on localhost:8000 with account
E2E_USER / E2E_PASSWORD on a DISPOSABLE database, and E2E_SERVER_LOG.
The database-file check needs `adb root` (emulator images without Google APIs).
"""
import json
import os
import re
import subprocess
import time
import urllib.request
import xml.etree.ElementTree as ET

APP = "in.formmitra.app"
USER, PASSWORD = os.environ["E2E_USER"], os.environ["E2E_PASSWORD"]


def adb(*args: str, check: bool = True) -> str:
    result = subprocess.run(["adb", *args], capture_output=True, text=True, errors="replace", timeout=180)
    if check and result.returncode:
        raise RuntimeError(f"adb {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout


def nodes() -> list[ET.Element]:
    for _ in range(5):
        adb("shell", "rm", "-f", "/sdcard/ui.xml", check=False)
        adb("shell", "uiautomator", "dump", "/sdcard/ui.xml", check=False)
        xml = adb("shell", "cat", "/sdcard/ui.xml", check=False)
        if xml.startswith("<?xml"):
            return list(ET.fromstring(xml.encode()).iter("node"))
        time.sleep(1)
    return []


def lookup(test_id: str):
    return next((n for n in nodes() if n.get("resource-id", "").split("/")[-1] == test_id), None)


def find(test_id: str, timeout: float = 60):
    """Wait for an element, scrolling down and then up to reach it."""
    end, turn = time.time() + timeout, 0
    while time.time() < end:
        node = lookup(test_id)
        if node is not None:
            return node
        turn += 1
        start, stop = ("1500", "700") if (turn // 8) % 2 == 0 else ("700", "1500")
        adb("shell", "input", "swipe", "540", start, "540", stop, "300")
        time.sleep(0.7)
    visible = [n.get("resource-id") or n.get("text") for n in nodes() if n.get("resource-id") or n.get("text")]
    raise AssertionError(f"'{test_id}' not found. On screen: {visible}")


def tap(test_id: str) -> None:
    left, top, right, bottom = map(int, re.findall(r"\d+", find(test_id).get("bounds")))
    adb("shell", "input", "tap", str((left + right) // 2), str((top + bottom) // 2))
    time.sleep(1)


def type_into(test_id: str, text: str) -> None:
    tap(test_id)
    adb("shell", "input", "text", text.replace(" ", "%s"))
    if "mInputShown=true" in adb("shell", "dumpsys", "input_method"):
        adb("shell", "input", "keyevent", "4")  # close the keyboard
    time.sleep(1)


def api(path: str, body=None, token: str = ""):
    request = urllib.request.Request(
        f"http://127.0.0.1:8000/api/v1{path}", data=json.dumps(body).encode() if body else None,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


def saved_names() -> list[str]:
    token = api("/auth/login", {"username": USER, "password": PASSWORD})["token"]
    return sorted(item["full_name"] for item in api("/submissions?limit=100", token=token)["items"])


def launch() -> None:
    adb("shell", "am", "start", "-W", "-n", f"{APP}/.MainActivity")


def fill_and_send(name: str) -> str:
    type_into("full_name", name)
    tap("confirm")
    tap("submit")
    return find("done-status").get("text")


def step(text: str) -> None:
    print(f"PASS {text}", flush=True)


def main() -> None:
    adb("shell", "pm", "grant", APP, "android.permission.RECORD_AUDIO")
    adb("logcat", "-c")
    adb("reverse", "tcp:8000", "tcp:8000")
    launch()
    tap("start")
    tap("language-kn")
    type_into("username", USER)
    type_into("password", PASSWORD)
    tap("sign-in")
    find("new-form")
    step("launches, selects a language and signs in")

    tap("new-form")
    tap("record")
    find("stop")
    time.sleep(3)
    tap("stop")
    find("message", timeout=90)  # no models in CI, so the server must refuse
    with open(os.environ["E2E_SERVER_LOG"], encoding="utf-8") as log:
        assert "POST /api/v1/voice/process" in log.read(), "the recording never reached the server"
    step("records with the microphone and uploads the audio")

    assert "received" in fill_and_send("Online Person")
    assert saved_names() == ["Online Person"]
    step("sends a confirmed form")

    adb("reverse", "--remove", "tcp:8000")  # server unreachable
    tap("home")
    tap("new-form")
    assert "Not sent" in fill_and_send("Offline Person")
    adb("shell", "am", "force-stop", APP)
    assert saved_names() == ["Online Person"]
    step("keeps a form while the server is unreachable")

    adb("root")
    adb("wait-for-device")
    files = adb("shell", "find", f"/data/data/{APP}", "-name", "formmitra.db*").split()
    assert files, "database file not found"
    for path in files:
        data = subprocess.run(["adb", "exec-out", "cat", path], capture_output=True, check=True, timeout=60).stdout
        assert not data.startswith(b"SQLite format 3"), f"{path} is not encrypted"
        assert b"Offline Person" not in data, f"{path} holds readable personal data"
    step("stores the database encrypted")

    adb("reverse", "tcp:8000", "tcp:8000")
    launch()
    find("new-form")
    end = time.time() + 150
    while saved_names() != ["Offline Person", "Online Person"]:
        assert time.time() < end, f"not synchronised: {saved_names()}"
        time.sleep(5)
    time.sleep(35)  # one more sync cycle must not create a duplicate
    assert saved_names() == ["Offline Person", "Online Person"]
    step("synchronises after restart without duplicates")

    logs = adb("logcat", "-d")
    assert "FATAL EXCEPTION" not in logs, "the app crashed"
    assert "Offline Person" not in "\n".join(l for l in logs.splitlines() if "ReactNativeJS" in l)
    step("no crash and no personal data in app logs")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print(adb("logcat", "-d", "-t", "300", "AndroidRuntime:E", "ReactNativeJS:V", "*:S", check=False))
        raise
