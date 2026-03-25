"""
=============================================================
  ZoomCab Distributed Ride Matching System - RIDER CLIENT
=============================================================
  Run on Laptop 1 (or any machine on the same WiFi network)

  Usage:
    pip install requests
    python rider_client.py

  When prompted, enter the SERVER IP (Laptop 3's IP address).
=============================================================
"""

import requests
import time
import sys
import os
from datetime import datetime


# ──────────────────────────────────────────────
#  Colour helpers (cross-platform)
# ──────────────────────────────────────────────
if os.name == "nt":
    import ctypes
    kernel32 = ctypes.windll.kernel32
    kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)

RESET  = "\033[0m"
BOLD   = "\033[1m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
CYAN   = "\033[96m"
BLUE   = "\033[94m"
MAGENTA= "\033[95m"


def ts():
    return datetime.now().strftime("%H:%M:%S")


def banner():
    print(f"""
{MAGENTA}{BOLD}
╔══════════════════════════════════════════╗
║       🧳  ZoomCab  RIDER  CLIENT  🧳     ║
║   Distributed Ride Matching System       ║
╚══════════════════════════════════════════╝
{RESET}""")


def log(msg, colour=RESET):
    print(f"{colour}[{ts()}] {msg}{RESET}")


# ──────────────────────────────────────────────
#  API helpers
# ──────────────────────────────────────────────
def api_post(server_url: str, endpoint: str, payload: dict) -> dict | None:
    url = f"{server_url}{endpoint}"
    try:
        r = requests.post(url, json=payload, timeout=8)
        if r.status_code == 200:
            return r.json()
        log(f"Server error {r.status_code}: {r.text}", RED)
    except requests.exceptions.ConnectionError:
        log("Cannot reach server – check IP and ensure server.py is running.", RED)
    except requests.exceptions.Timeout:
        log("Request timed out.", YELLOW)
    return None


def api_get(server_url: str, endpoint: str) -> dict | None:
    url = f"{server_url}{endpoint}"
    try:
        r = requests.get(url, timeout=8)
        if r.status_code == 200:
            return r.json()
        log(f"Server error {r.status_code}: {r.text}", RED)
    except requests.exceptions.ConnectionError:
        log("Cannot reach server – check IP and ensure server.py is running.", RED)
    except requests.exceptions.Timeout:
        log("Request timed out.", YELLOW)
    return None


# ──────────────────────────────────────────────
#  Poll for ride status (blocking)
# ──────────────────────────────────────────────
POLL_INTERVAL   = 4   # seconds between polls
POLL_TIMEOUT    = 120  # give up after 2 minutes

STATUS_MESSAGES = {
    "searching":     f"{YELLOW}🔍 Searching for available driver…{RESET}",
    "driver_found":  f"{CYAN}✅ Driver found! Waiting for driver to accept…{RESET}",
    "accepted":      f"{GREEN}🚗 DRIVER ACCEPTED your ride!{RESET}",
    "completed":     f"{GREEN}🏁 Your ride is COMPLETED. Thanks for using ZoomCab!{RESET}",
    "no_driver":     f"{RED}⚠️  No driver available right now. Please try again later.{RESET}",
}

def poll_ride_status(server_url: str, ride_id: str):
    log(f"Polling ride status for Ride-ID: {BOLD}{ride_id}{RESET}", BLUE)
    print(f"{BLUE}──────────────────────────────────────────────{RESET}\n")

    deadline       = time.time() + POLL_TIMEOUT
    last_status    = ""
    spinner_chars  = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]
    spin_idx       = 0

    while time.time() < deadline:
        data = api_get(server_url, f"/ride/status/{ride_id}")

        if data is None:
            log("Lost connection to server. Retrying…", YELLOW)
            time.sleep(POLL_INTERVAL)
            continue

        status = data.get("status", "searching")

        if status != last_status:
            msg = STATUS_MESSAGES.get(status, f"Status: {status}")
            print(f"\n{msg}")
            last_status = status

        if status == "accepted":
            driver = data.get("driver", {})
            print(f"""
{GREEN}{BOLD}
╔══════════════════════════════════════════╗
║         🚗  RIDE CONFIRMED!  🚗          ║
╠══════════════════════════════════════════╣
║  Driver  : {driver.get('name', 'N/A'):<28}║
║  Vehicle : {driver.get('vehicle', 'N/A'):<28}║
║  Ride ID : {ride_id:<28}║
╚══════════════════════════════════════════╝
{RESET}""")
            log("Your driver is on the way! Please wait at your pickup point.", CYAN)
            # Continue polling until completed
            while time.time() < deadline:
                time.sleep(POLL_INTERVAL)
                data2 = api_get(server_url, f"/ride/status/{ride_id}")
                if data2 and data2.get("status") == "completed":
                    print(f"\n{STATUS_MESSAGES['completed']}\n")
                    return
                spin = spinner_chars[spin_idx % len(spinner_chars)]
                print(f"\r  {spin} Waiting for ride to complete…", end="", flush=True)
                spin_idx += 1
            return

        if status == "completed":
            print(f"\n{STATUS_MESSAGES['completed']}\n")
            return

        if status == "no_driver":
            print(f"\n{STATUS_MESSAGES['no_driver']}\n")
            return

        # Show spinner for searching/driver_found
        spin = spinner_chars[spin_idx % len(spinner_chars)]
        print(f"\r  {spin} [{ts()}]", end="", flush=True)
        spin_idx += 1
        time.sleep(POLL_INTERVAL)

    log("⏰ Polling timeout reached. The ride may still be processing.", YELLOW)
    log(f"   Check manually: http://<SERVER_IP>:5500/ride/status/{ride_id}", YELLOW)


# ──────────────────────────────────────────────
#  Request a ride
# ──────────────────────────────────────────────
def request_ride(server_url: str, rider_name: str):
    print(f"\n{BOLD}=== Book a Ride ==={RESET}")
    pickup  = input(f"{CYAN}  Enter pickup location : {RESET}").strip()
    dropoff = input(f"{CYAN}  Enter drop-off location: {RESET}").strip()

    if not pickup or not dropoff:
        log("Pickup and drop-off locations are required.", RED)
        return

    log(f"Sending ride request to server…", BLUE)
    data = api_post(server_url, "/ride/request", {
        "rider_name": rider_name,
        "pickup":     pickup,
        "dropoff":    dropoff,
    })

    if not data or not data.get("success"):
        log("Failed to submit ride request. Check server connection.", RED)
        return

    ride_id = data["ride_id"]
    log(f"✅ Ride request submitted! Ride-ID: {BOLD}{ride_id}{RESET}", GREEN)
    print(f"   {YELLOW}{data.get('message', '')}{RESET}\n")

    poll_ride_status(server_url, ride_id)


# ──────────────────────────────────────────────
#  Main menu loop
# ──────────────────────────────────────────────
def main_menu(server_url: str, rider_name: str):
    while True:
        print(f"\n{BLUE}──────────────────────────────────────────────{RESET}")
        print(f"{BOLD}What would you like to do?{RESET}")
        print(f"  {GREEN}[1]{RESET} Request a Ride")
        print(f"  {YELLOW}[2]{RESET} Check server status")
        print(f"  {RED}[q]{RESET} Quit")
        print(f"{BLUE}──────────────────────────────────────────────{RESET}")

        choice = input(f"{CYAN}Enter choice: {RESET}").strip().lower()

        if choice == "1":
            request_ride(server_url, rider_name)

        elif choice == "2":
            data = api_get(server_url, "/status")
            if data:
                drivers       = data.get("drivers", [])
                ride_requests = data.get("ride_requests", [])
                print(f"\n{CYAN}{BOLD}=== Server Status ==={RESET}")
                print(f"  Active Drivers    : {len(drivers)}")
                print(f"  Total Ride Records: {len(ride_requests)}")
                available = [d for d in drivers if d["status"] == "available"]
                print(f"  Available Drivers : {len(available)}")
                for d in drivers:
                    icon = "🟢" if d["status"] == "available" else "🔴"
                    print(f"    {icon} {d['name']} ({d['vehicle']}) – {d['status']}")

        elif choice == "q":
            log("Goodbye! Thanks for using ZoomCab. 🚖", CYAN)
            sys.exit(0)

        else:
            log("Invalid choice. Please enter 1, 2, or q.", YELLOW)


# ──────────────────────────────────────────────
#  Entry point
# ──────────────────────────────────────────────
def main():
    banner()

    print(f"{BOLD}=== Rider Setup ==={RESET}")
    server_ip  = input(f"{CYAN}Enter SERVER IP address (Laptop 3's IP): {RESET}").strip()
    server_url = f"http://{server_ip}:5500"

    rider_name = input(f"{CYAN}Enter your name: {RESET}").strip() or "Rider"

    print()
    log(f"Connecting to ZoomCab server at {server_url} …", BLUE)

    # Quick connectivity check
    data = api_get(server_url, "/status")
    if data is None:
        log("Could not connect to the server. Ensure server.py is running and the IP is correct.", RED)
        sys.exit(1)

    log(f"✅ Connected to server! Welcome, {BOLD}{rider_name}{RESET}!", GREEN)

    main_menu(server_url, rider_name)


if __name__ == "__main__":
    main()
