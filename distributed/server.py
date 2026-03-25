"""
=============================================================
   ZoomCab — CENTRAL SERVER (Master Controller)
=============================================================
   This is the MAIN entry point. Run this FIRST.
   It starts the Node.js backend + Vite frontend and
   displays ALL activity from riders and drivers.

   Usage:
     python server.py

   Press Ctrl+C to stop everything.
=============================================================
"""

import subprocess
import threading
import signal
import sys
import os
import time
import socket
from datetime import datetime
try:
    from flask import Flask, request, jsonify
    HAS_FLASK = True
except ImportError:
    HAS_FLASK = False


# ──────────────────────────────────────────────
#  Colour helpers (Windows compatible)
# ──────────────────────────────────────────────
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
BLUE    = "\033[94m"
MAGENTA = "\033[95m"
DIM     = "\033[2m"

# ──────────────────────────────────────────────
#  Paths (auto-detect relative to this file)
# ──────────────────────────────────────────────
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)  # Zoomcab-main
BACKEND_DIR  = os.path.join(PROJECT_ROOT, "Zoomcab-main", "backend")
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "Zoomcab-main", "frontend")

processes = []
stop_event = threading.Event()


def ts():
    return datetime.now().strftime("%H:%M:%S")


def server_log(msg, colour=RESET):
    print(f"{colour}  [{ts()}] {msg}{RESET}")


def banner(local_ip):
    print(f"""
{MAGENTA}{BOLD}
  ╔════════════════════════════════════════════════════════╗
  ║            🚕  ZoomCab  CENTRAL  SERVER  🚕            ║
  ║         Master Controller — All Services              ║
  ╠════════════════════════════════════════════════════════╣
  ║                                                        ║
  ║   Server IP  :  {local_ip:<39}║
  ║                                                        ║
  ║   Backend    :  http://{local_ip}:5000{' ' * (22 - len(local_ip))}║
  ║   Frontend   :  http://{local_ip}:5173{' ' * (22 - len(local_ip))}║
  ║                                                        ║
  ║   Rider URL  :  http://{local_ip}:5173{' ' * (22 - len(local_ip))}║
  ║   Driver URL :  http://{local_ip}:5173{' ' * (22 - len(local_ip))}║
  ║                                                        ║
  ╠════════════════════════════════════════════════════════╣
  ║   Accounts:                                            ║
  ║     Rider  → Guru / 123456                             ║
  ║     Driver → Driver1 / password                        ║
  ║                                                        ║
  ║   Press Ctrl+C to stop everything.                     ║
  ╚════════════════════════════════════════════════════════╝
{RESET}""")


# ──────────────────────────────────────────────
#  Stream subprocess output line-by-line
# ──────────────────────────────────────────────
def stream_output(proc, label, colour):
    """Read subprocess stdout line-by-line and pretty-print."""
    try:
        for raw_line in iter(proc.stdout.readline, b''):
            if stop_event.is_set():
                break
            line = raw_line.decode("utf-8", errors="replace").rstrip()
            if not line:
                continue

            # Filter out noisy/irrelevant lines
            lower = line.lower()
            if any(skip in lower for skip in [
                "retrystrategy", "maxretriesperrequest",
                "[redis] error", "econnrefused",
                "deprecationwarning", "experimentalwarning",
                "hmr update", "page reload", "hmr",
            ]):
                continue

            # Highlight important events with icons
            icon = ""
            out_colour = colour
            if "user connected" in lower:
                icon = "🔌 "
                out_colour = GREEN
            elif "user disconnected" in lower:
                icon = "🔌 "
                out_colour = YELLOW
            elif "[socket]" in lower:
                icon = "⚡ "
                out_colour = CYAN
            elif "[match]" in lower:
                icon = "🔍 "
                out_colour = MAGENTA
            elif "[rider]" in lower or "request-ride" in lower:
                icon = "🧳 "
                out_colour = BLUE
            elif "[driver]" in lower or "accept" in lower:
                icon = "🚗 "
                out_colour = GREEN
            elif "declined" in lower or "rejected" in lower:
                icon = "❌ "
                out_colour = RED
            elif "payment" in lower:
                icon = "💰 "
                out_colour = GREEN
            elif "completed" in lower:
                icon = "🏁 "
                out_colour = GREEN
            elif "🔐" in line or "📍" in line or "✅" in line or "❌" in line or "🏁" in line or "📌" in line or "🚗" in line or "📝" in line:
                # Already formatted by our request logger in server.js
                print(f"{BOLD}[{label}]{RESET} {line}")
                continue
            elif "connected to postgresql" in lower:
                icon = "🗄️  "
                out_colour = GREEN
            elif "running on port" in lower or "ready in" in lower:
                icon = "✅ "
                out_colour = GREEN
            elif "network:" in lower:
                icon = "🌐 "
                out_colour = CYAN
            elif "local:" in lower:
                icon = "🏠 "
                out_colour = CYAN
            elif "error" in lower:
                icon = "⚠️  "
                out_colour = RED

            print(f"  {BOLD}[{label}]{RESET} {out_colour}{icon}{line}{RESET}")

    except Exception:
        pass


# ──────────────────────────────────────────────
#  Start a subprocess
# ──────────────────────────────────────────────
def start_process(cmd, cwd, label, colour):
    """Start a subprocess and stream its output."""
    server_log(f"Starting {label}...", colour)

    # Use shell=True on Windows for npm/node
    proc = subprocess.Popen(
        cmd,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        shell=True,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
    )
    processes.append(proc)

    # Read output in a background thread
    t = threading.Thread(target=stream_output, args=(proc, label, colour), daemon=True)
    t.start()

    return proc


# ──────────────────────────────────────────────
#  Shutdown
# ──────────────────────────────────────────────
def shutdown(signum=None, frame=None):
    print(f"\n{YELLOW}{BOLD}")
    print("  ╔════════════════════════════════════════════╗")
    print("  ║         🛑  SHUTTING DOWN SERVER  🛑        ║")
    print("  ╚════════════════════════════════════════════╝")
    print(RESET)

    stop_event.set()

    for proc in processes:
        try:
            if os.name == "nt":
                # Windows: kill process tree
                subprocess.call(
                    f"taskkill /F /T /PID {proc.pid}",
                    shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                )
            else:
                proc.terminate()
        except Exception:
            pass

    server_log("All services stopped.", RED)
    sys.exit(0)


signal.signal(signal.SIGINT, shutdown)
if os.name != "nt":
    signal.signal(signal.SIGTERM, shutdown)


# ──────────────────────────────────────────────
#  Python Demo Server (Flask) for Terminal Clients
# ──────────────────────────────────────────────
demo_app = Flask(__name__) if HAS_FLASK else None
demo_drivers = []  # [{id, name, vehicle, status, last_hb}]
demo_rides = {}    # {id: {id, rider, pickup, dropoff, status, assigned_driver_id}}

if HAS_FLASK:
    @demo_app.route('/driver/register', methods=['POST'])
    def reg_driver():
        data = request.json
        d_id = data.get('driver_id') or f"dr-{len(demo_drivers)+1}"
        demo_drivers.append({
            'driver_id': d_id, 'name': data.get('name'),
            'vehicle': data.get('vehicle'), 'status': 'available', 'last_hb': time.time()
        })
        return jsonify({'success': True, 'driver_id': d_id})

    @demo_app.route('/driver/heartbeat', methods=['POST'])
    def hb():
        d_id = request.json.get('driver_id')
        for d in demo_drivers:
            if d['driver_id'] == d_id:
                d['last_hb'] = time.time()
                for r in demo_rides.values():
                    if r['assigned_driver_id'] == d_id and r['status'] == 'searching':
                        return jsonify({'success': True, 'has_ride_request': True, 'ride': r})
                return jsonify({'success': True, 'has_ride_request': False})
        return jsonify({'success': False, 'message': 'Driver not found'})

    @demo_app.route('/ride/request', methods=['POST'])
    def req_ride():
        data = request.json
        r_id = f"R-{int(time.time() % 10000)}"
        ride = {
            'ride_id': r_id, 'rider': data.get('rider_name'),
            'pickup': data.get('pickup'), 'dropoff': data.get('dropoff'),
            'status': 'searching', 'assigned_driver_id': None
        }
        for d in demo_drivers:
            if d['status'] == 'available':
                ride['assigned_driver_id'] = d['driver_id']
                d['status'] = 'busy'
                break
        demo_rides[r_id] = ride
        return jsonify({'success': True, 'ride_id': r_id, 'message': 'Searching for driver...'})

    @demo_app.route('/ride/status/<rid>', methods=['GET'])
    def rid_status(rid):
        return jsonify(demo_rides.get(rid, {'status': 'not_found'}))

    @demo_app.route('/driver/respond', methods=['POST'])
    def resp_ride():
        data = request.json
        rid, decision = data.get('ride_id'), data.get('decision')
        if rid in demo_rides:
            if decision == 'accept': demo_rides[rid]['status'] = 'accepted'
            else:
                for d in demo_drivers:
                    if d['driver_id'] == data.get('driver_id'): d['status'] = 'available'
                demo_rides[rid]['status'] = 'searching'
                demo_rides[rid]['assigned_driver_id'] = None
            return jsonify({'success': True})
        return jsonify({'success': False})

    @demo_app.route('/driver/complete', methods=['POST'])
    def comp_ride():
        rid = request.json.get('ride_id')
        if rid in demo_rides:
            demo_rides[rid]['status'] = 'completed'
            d_id = demo_rides[rid]['assigned_driver_id']
            for d in demo_drivers:
                if d['driver_id'] == d_id: d['status'] = 'available'
            return jsonify({'success': True})
        return jsonify({'success': False})

    @demo_app.route('/status', methods=['GET'])
    def get_srv_status():
        return jsonify({'drivers': demo_drivers, 'ride_requests': list(demo_rides.values())})


def run_demo_server():
    if HAS_FLASK:
        # Suppress Flask logging for a cleaner terminal
        import logging
        log = logging.getLogger('werkzeug')
        log.setLevel(logging.ERROR)
        demo_app.run(host='0.0.0.0', port=5500, debug=False, use_reloader=False)


# ──────────────────────────────────────────────
#  Main
# ──────────────────────────────────────────────
def main():
    # Get local IP
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = "localhost"

    banner(local_ip)

    # Check paths exist
    if not os.path.isdir(BACKEND_DIR):
        server_log(f"Backend directory not found: {BACKEND_DIR}", RED)
        sys.exit(1)
    if not os.path.isdir(FRONTEND_DIR):
        server_log(f"Frontend directory not found: {FRONTEND_DIR}", RED)
        sys.exit(1)

    print(f"  {DIM}{'─' * 56}{RESET}")
    print(f"  {BOLD}  SERVICE STARTUP LOG{RESET}")
    print(f"  {DIM}{'─' * 56}{RESET}\n")

    # Step 0: Start Python Demo Server (Port 5500)
    if HAS_FLASK:
        server_log("Starting PYTHON DEMO SERVER (Port 5500)...", MAGENTA)
        t = threading.Thread(target=run_demo_server, daemon=True)
        t.start()
    else:
        server_log("Flask not found. Python Demo Server (5500) will not start.", RED)

    # Step 1: Start Node.js backend
    backend_proc = start_process("node server.js", BACKEND_DIR, "BACKEND", YELLOW)
    time.sleep(3)  # Give backend time to start

    # Step 2: Start Vite frontend
    frontend_proc = start_process("npm run dev", FRONTEND_DIR, "FRONTEND", CYAN)
    time.sleep(3)  # Give frontend time to start

    print(f"\n  {DIM}{'─' * 56}{RESET}")
    print(f"  {GREEN}{BOLD}  ✅ ALL SERVICES RUNNING — Waiting for connections...{RESET}")
    print(f"  {DIM}{'─' * 56}{RESET}")
    print(f"  {DIM}  Rider/Driver activity will appear below in real-time.{RESET}\n")

    # Keep main thread alive
    try:
        while True:
            # Check if processes are still alive
            if backend_proc.poll() is not None:
                server_log("Backend process stopped unexpectedly!", RED)
                shutdown()
            if frontend_proc.poll() is not None:
                server_log("Frontend process stopped unexpectedly!", RED)
                shutdown()
            time.sleep(2)
    except KeyboardInterrupt:
        shutdown()


if __name__ == "__main__":
    main()
