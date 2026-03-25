"""
=============================================================
  ZoomCab — DRIVER CONNECTOR
=============================================================
  Run this on the DRIVER's laptop.
  It connects to the server, verifies the connection,
  and opens the Driver page in your browser.

  Usage:
    python driver_connect.py
=============================================================
"""

import webbrowser
import time
import sys
import os

try:
    import requests
except ImportError:
    print("Installing 'requests' package...")
    os.system(f"{sys.executable} -m pip install requests")
    import requests

# ── Colour helpers ──
if os.name == "nt":
    import ctypes
    kernel32 = ctypes.windll.kernel32
    kernel32.SetConsoleMode(kernel32.GetStdHandle(-11), 7)

RESET   = "\033[0m"
BOLD    = "\033[1m"
GREEN   = "\033[92m"
YELLOW  = "\033[93m"
RED     = "\033[91m"
CYAN    = "\033[96m"
MAGENTA = "\033[95m"


def main():
    print(f"""
{CYAN}{BOLD}
╔══════════════════════════════════════════╗
║      🚗  ZoomCab  DRIVER  CONNECTOR     ║
║     Connect to Server & Open Browser     ║
╚══════════════════════════════════════════╝
{RESET}""")

    # Step 1: Get server IP
    print(f"{BOLD}Step 1: Connect to Server{RESET}")
    server_ip = input(f"{CYAN}  Enter SERVER IP address: {RESET}").strip()

    if not server_ip:
        print(f"{RED}  No IP entered. Exiting.{RESET}")
        sys.exit(1)

    backend_url  = f"http://{server_ip}:5000"
    frontend_url = f"http://{server_ip}:5173"

    # Step 2: Verify backend connection
    print(f"\n{BOLD}Step 2: Verifying connection...{RESET}")
    print(f"  {CYAN}Connecting to backend at {backend_url} ...{RESET}")

    retries = 3
    connected = False
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(f"{backend_url}/api/health", timeout=5)
            if r.status_code == 200:
                data = r.json()
                print(f"  {GREEN}✅ Backend connected!{RESET}")
                print(f"     Server status : {data.get('status', 'unknown')}")
                print(f"     Instance      : {data.get('instanceId', 'unknown')}")
                connected = True
                break
        except requests.exceptions.ConnectionError:
            print(f"  {YELLOW}  Attempt {attempt}/{retries} — Cannot reach server...{RESET}")
        except Exception as e:
            print(f"  {YELLOW}  Attempt {attempt}/{retries} — {e}{RESET}")
        time.sleep(2)

    if not connected:
        print(f"\n{RED}  ❌ Could not connect to server at {backend_url}{RESET}")
        print(f"  {YELLOW}  Make sure:{RESET}")
        print(f"     1. The server laptop is running 'node server.js'")
        print(f"     2. Both laptops are on the same Wi-Fi network")
        print(f"     3. The IP address is correct")
        print(f"     4. Windows Firewall allows port 5000")
        sys.exit(1)

    # Step 3: Verify frontend
    print(f"\n  {CYAN}Checking frontend at {frontend_url} ...{RESET}")
    try:
        r = requests.get(frontend_url, timeout=5)
        print(f"  {GREEN}✅ Frontend accessible!{RESET}")
    except Exception:
        print(f"  {YELLOW}⚠️  Frontend not reachable at {frontend_url}")
        print(f"     Make sure 'npm run dev' is running on the server laptop.{RESET}")
        sys.exit(1)

    # Step 4: Open browser
    print(f"""
{GREEN}{BOLD}
╔══════════════════════════════════════════╗
║       ✅  CONNECTION SUCCESSFUL!         ║
╠══════════════════════════════════════════╣
║  Backend  : {backend_url:<28}║
║  Frontend : {frontend_url:<28}║
║  Role     : DRIVER                       ║
╚══════════════════════════════════════════╝
{RESET}""")

    print(f"  {CYAN}Opening Driver page in your browser...{RESET}")
    time.sleep(1)
    webbrowser.open(frontend_url)

    print(f"""
  {GREEN}🚀 Browser opened!{RESET}

  {BOLD}Login with:{RESET}
     Username: {CYAN}Driver1{RESET}
     Password: {CYAN}password{RESET}

  {YELLOW}Tip: After login, click "Go Online" in the sidebar.
       When a rider requests a ride, you'll see the
       accept/decline screen appear automatically!{RESET}

  Press Enter to exit this terminal...
""")
    input()


if __name__ == "__main__":
    main()
