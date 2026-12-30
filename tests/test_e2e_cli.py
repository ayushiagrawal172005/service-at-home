"""End-to-end smoke test: the real server and the real `sah` program run the plan's example
session, from a provider signing up to the provider accepting a customer's booking."""

import json
import os
import shutil
import socket
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from datetime import datetime, timedelta
from pathlib import Path

import httpx
import pytest

from backend.core.config import Settings
from backend.modules.availability.domain import IST

type Sah = Callable[..., str]

PASSWORD = "StrongPass1"
EVERY_DAY_8_TO_8 = "08:00-20:00\n" * 7 + "\n\n"  # then keep the default booking policy


def program(name: str) -> str:
    """A console script installed next to this Python."""
    found = shutil.which(name, path=str(Path(sys.executable).parent))
    assert found, f"{name} is not installed; run pip install -e ."
    return found


def free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
        return port


@pytest.fixture
def server(settings: Settings) -> Iterator[str]:
    """A running server on an empty database, with the starting catalogue and an admin."""
    env = os.environ | {"DATABASE_URL": settings.database_url, "PYTHONIOENCODING": "utf-8"}
    admin = [
        "--full-name", "Asha Admin", "--email", "admin@example.com", "--phone", "9000000001",
        "--city", "Jaipur", "--password", PASSWORD,
    ]  # fmt: skip
    for command in (["migrate"], ["seed-categories"], ["create-admin", *admin]):
        subprocess.run([program("sah-server"), *command], env=env, check=True)
    url = f"http://127.0.0.1:{free_port()}"
    running = subprocess.Popen(
        [program("sah-server"), "run", "--port", url.rsplit(":", 1)[1]], env=env
    )
    try:
        wait_until_healthy(url)
        yield url
    finally:
        running.terminate()
        running.wait(timeout=10)


def wait_until_healthy(url: str) -> None:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            if httpx.get(f"{url}/api/health").status_code == 200:
                return
        except httpx.TransportError:
            time.sleep(0.2)
    pytest.fail("The server did not start within 30 seconds.")


@pytest.fixture
def sah(server: str, tmp_path: Path) -> Sah:
    """Runs `sah` as a person would, failing the test if a command fails."""
    env = os.environ | {"SAH_HOME": str(tmp_path / "sah"), "PYTHONIOENCODING": "utf-8"}
    env["COLUMNS"] = "200"  # wide enough that tables never wrap

    def run(*args: str, answers: str | None = None) -> str:
        result = subprocess.run(
            [program("sah"), *args],
            env=env,
            input=answers,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        assert result.returncode == 0, f"sah {' '.join(args)}\n{result.stdout}{result.stderr}"
        return result.stdout

    run("config", "--api-url", server)
    return run


def account(name: str, email: str, phone: str) -> list[str]:
    return [
        "--full-name", name, "--email", email, "--phone", phone, "--city", "Jaipur",
        "--password", PASSWORD,
    ]  # fmt: skip


def log_in_as(sah: Sah, email: str) -> None:
    sah("logout")
    sah("login", "--identifier", email, "--password", PASSWORD)


def next_week_at_eight() -> str:
    """08:00 in India a week from now, in this computer's time, as `sah book` takes it."""
    day = datetime.now(IST).date() + timedelta(days=7)
    start = datetime(day.year, day.month, day.day, 8, tzinfo=IST)
    return start.astimezone().strftime("%Y-%m-%d %H:%M")


def test_the_example_session_from_sign_up_to_accepted_booking(sah: Sah) -> None:
    # Provider
    sah("signup", *account("Meena Joshi", "meena@example.com", "9876500010"))
    sah(
        "provider", "setup", "--display-name", "Meena Joshi", "--title", "Registered nurse",
        "--years-experience", "8", "--city", "Jaipur",
        "--bio", "Caring for elderly patients at home for eight years.",
    )  # fmt: skip
    sah("provider", "hours", "set", answers=EVERY_DAY_8_TO_8)
    catalogue = json.loads(sah("categories", "--json"))
    nurses = next(
        child["id"]
        for parent in catalogue
        for child in parent["subcategories"]
        if child["name"] == "Home nurses"
    )
    sah(
        "provider", "add-listing", "--category", str(nurses), "--title", "Home nurse care",
        "--description", "Patient care, medicines and dressing changes at home.",
        "--type", "hourly", "--price", "150", "--min", "4", "--max", "12", "--city", "Jaipur",
    )  # fmt: skip

    # Admin
    log_in_as(sah, "admin@example.com")
    pending = sah("admin", "providers", "--status", "pending")
    approved = sah("admin", "verify", "1", "--approve")

    # Customer
    sah("logout")
    sah("signup", *account("Ravi Kumar", "ravi@example.com", "9876500020"))
    sah(
        "address", "add", "--label", "Home", "--line1", "12 MI Road", "--line2", "",
        "--city", "Jaipur", "--state", "Rajasthan", "--pincode", "302001",
    )  # fmt: skip
    found = json.loads(sah("search", "-q", "nurse", "--city", "Jaipur", "--json"))
    listing = found["items"][0]["id"]
    booked = sah(
        "book", str(listing), "--start", next_week_at_eight(), "--units", "12",
        "--address", "1", answers="y\n",
    )  # fmt: skip

    # Provider again
    log_in_as(sah, "meena@example.com")
    requests = sah("bookings", "--as", "provider", "--status", "pending")
    accepted = sah("booking", "accept", "1")

    assert "Meena Joshi" in pending
    assert "Meena Joshi is now verified" in approved
    assert "12 hours × ₹150" in booked
    assert "Booking request sent (ID 1)" in booked
    assert "Ravi Kumar" in requests
    assert "Booking 1 is now accepted." in accepted
    assert json.loads(sah("booking", "show", "1", "--json"))["status"] == "accepted"
