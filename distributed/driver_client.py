"""
=============================================================
  ZoomCab Distributed Ride Matching System - DRIVER CLIENT
=============================================================
  Run on Laptop 2 (or any machine on the same WiFi network)

  Usage:
    pip install requests
    python driver_client.py

  When prompted, enter the SERVER IP (Laptop 3's IP address).
=============================================================
"""

import requests
import threading
import time
import sys
import os
from datetime import datetime


# ──────────────────────────────────────────────
#  Colour helpers (cross-platform)
# ──────────────────────────────────────────────
if os.name == "nt":          # Windows: enable ANSI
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
{CYAN}{BOLD}
╔══════════════════════════════════════════╗
║       🚗  ZoomCab  DRIVER  CLIENT  🚗    ║
║   Distributed Ride Matching System       ║
╚══════════════════════════════════════════╝
{RESET}""")


def log(msg, colour=RESET):
    print(f"{colour}[{ts()}] {msg}{RESET}")


# ──────────────────────────────────────────────
#  State shared between threads
# ──────────────────────────────────────────────
state = {
    "driver_id":       None,
    "name":            None,
    "vehicle":         None,
    "server_url":      None,
    "running":         True,
    "pending_ride":    None,   # dict with ride details
    "waiting_for_input": False,
}


# ──────────────────────────────────────────────
#  API helpers
# ──────────────────────────────────────────────
def api_post(endpoint: str, payload: dict) -> dict | None:
    url = f"{state['server_url']}{endpoint}"
    try:
        r = requests.post(url, json=payload, timeout=8)
        if r.status_code == 200:
            return r.json()
        log(f"Server error {r.status_code}: {r.text}", RED)
    except requests.exceptions.ConnectionError:
        log("Cannot reach server – check the IP address and ensure server is running.", RED)
    except requests.exceptions.Timeout:
        log("Request timed out.", YELLOW)
    return None


def api_get(endpoint: str) -> dict | None:
    url = f"{state['server_url']}{endpoint}"
    try:
        r = requests.get(url, timeout=8)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None


# ──────────────────────────────────────────────
#  Registration
# ──────────────────────────────────────────────
def register_driver():
    log(f"Registering with server at {state['server_url']} …", BLUE)
    data = api_post("/driver/register", {
        "driver_id": state["driver_id"],
        "name":      state["name"],
        "vehicle":   state["vehicle"],
    })

    if data and data.get("success"):
        state["driver_id"] = data["driver_id"]
        log(f"✅ Registration SUCCESSFUL | Your Driver-ID: {BOLD}{state['driver_id']}{RESET}", GREEN)
        log("Status: AVAILABLE – waiting for ride requests…", CYAN)
        return True

    log("Registration FAILED. Check server IP and try again.", RED)
    return False


# ──────────────────────────────────────────────
#  Heartbeat thread  (keeps driver alive on server)
# ──────────────────────────────────────────────
def heartbeat_loop():
    """Sends heartbeat every 5 s and checks for pending ride requests."""
    while state["running"]:
        time.sleep(5)

        if state.get("waiting_for_input"):
            # Update heartbeat silently but don't overwrite console
            api_post("/driver/heartbeat", {"driver_id": state["driver_id"]})
            continue

        data = api_post("/driver/heartbeat", {"driver_id": state["driver_id"]})

        if data is None:
            log("⚠️  Lost connection to server. Retrying…", YELLOW)
            continue

        if data.get("has_ride_request") and state["pending_ride"] is None:
            ride = data["ride"]
            state["pending_ride"] = ride
            # Print ride info and prompt
            print(f"""
{YELLOW}{BOLD}
╔══════════════════════════════════════════╗
║       🔔  NEW RIDE REQUEST RECEIVED      ║
╠══════════════════════════════════════════╣
║  Ride ID  : {ride['ride_id']:<28}║
║  Rider    : {ride['rider']:<28}║
║  Pickup   : {ride['pickup']:<28}║
║  Drop-off : {ride['dropoff']:<28}║
╚══════════════════════════════════════════╝
{RESET}""")
            log("Type  [a] to ACCEPT  or  [r] to REJECT  then press Enter:", BOLD)
            state["waiting_for_input"] = True


# ──────────────────────────────────────────────
#  Respond to ride
# ──────────────────────────────────────────────
def respond_to_ride(decision: str):
    ride   = state["pending_ride"]
    result = api_post("/driver/respond", {
        "driver_id": state["driver_id"],
        "ride_id":   ride["ride_id"],
        "decision":  decision,
    })

    state["pending_ride"]    = None
    state["waiting_for_input"] = False

    if result and result.get("success"):
        if decision == "accept":
            log(f"✅ Ride ACCEPTED! {result.get('message', '')}", GREEN)
            log(f"Head to: {BOLD}{ride['pickup']}{RESET}{GREEN} to pick up {ride['rider']}", GREEN)
            log("Press [d] + Enter when ride is completed.", CYAN)
        else:
            log("❌ Ride REJECTED. Waiting for next request…", YELLOW)
    else:
        log("Could not send response to server.", RED)


def complete_ride():
    """Driver manually marks ride complete."""
    # Find current accepted ride
    srv_data = api_get("/status")
    if not srv_data:
        log("Cannot reach server to complete ride.", RED)
        return

    my_id = state["driver_id"]
    ride_id = None
    for ride in srv_data.get("ride_requests", []):
        if ride["assigned_driver_id"] == my_id and ride["status"] == "accepted":
            ride_id = ride["id"]
            break

    if not ride_id:
        log("No active accepted ride found.", YELLOW)
        return

    result = api_post("/driver/complete", {
        "driver_id": my_id,
        "ride_id":   ride_id,
    })
    if result and result.get("success"):
        log(f"🏁 Ride {ride_id} marked COMPLETED. You are AVAILABLE again.", GREEN)
    else:
        log("Failed to complete ride.", RED)


# ──────────────────────────────────────────────
#  Main Input Loop
# ──────────────────────────────────────────────
def input_loop():
    while state["running"]:
        try:
            cmd = input().strip().lower()
        except EOFError:
            break

        if state["waiting_for_input"] and state["pending_ride"]:
            if cmd == "a":
                respond_to_ride("accept")
            elif cmd == "r":
                respond_to_ride("reject")
            else:
                log("Invalid input. Type [a] to accept or [r] to reject.", YELLOW)

        elif cmd == "d":
            complete_ride()

        elif cmd == "q":
            log("Shutting down driver client…", YELLOW)
            state["running"] = False
            sys.exit(0)

        elif cmd == "s":
            srv_data = api_get("/status")
            if srv_data:
                total_drivers = len(srv_data.get("drivers", []))
                total_rides   = len(srv_data.get("ride_requests", []))
                log(f"Server Status → Drivers: {total_drivers} | Rides: {total_rides}", CYAN)
        else:
            if not state["waiting_for_input"]:
                print(f"{BLUE}Commands: [d]=complete ride  [s]=server status  [q]=quit{RESET}")


# ──────────────────────────────────────────────
#  Entry point
# ──────────────────────────────────────────────
def main():
    banner()

    print(f"{BOLD}=== Driver Setup ==={RESET}")
    server_ip  = input(f"{CYAN}Enter SERVER IP address (Laptop 3's IP): {RESET}").strip()
    state["server_url"] = f"http://{server_ip}:5500"

    driver_name    = input(f"{CYAN}Enter your name: {RESET}").strip() or "Driver"
    vehicle_type   = input(f"{CYAN}Enter vehicle type (e.g. Sedan, SUV, Auto): {RESET}").strip() or "Car"
    driver_id_input = input(f"{CYAN}Enter a driver ID (or press Enter to auto-generate): {RESET}").strip()

    state["name"]      = driver_name
    state["vehicle"]   = vehicle_type
    state["driver_id"] = driver_id_input if driver_id_input else None

    print()
    if not register_driver():
        sys.exit(1)

    print(f"\n{BLUE}──────────────────────────────────────────────{RESET}")
    print(f"{BOLD}Commands available during session:{RESET}")
    print(f"  {GREEN}[a]{RESET} Accept incoming ride")
    print(f"  {RED}[r]{RESET} Reject incoming ride")
    print(f"  {CYAN}[d]{RESET} Mark current ride as Completed")
    print(f"  {YELLOW}[s]{RESET} Show server status")
    print(f"  {RED}[q]{RESET} Quit")
    print(f"{BLUE}──────────────────────────────────────────────{RESET}\n")

    # Start heartbeat in background
    hb_thread = threading.Thread(target=heartbeat_loop, daemon=True)
    hb_thread.start()

    # Input loop on main thread
    input_loop()


if __name__ == "__main__":
    main()
