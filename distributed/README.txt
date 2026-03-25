# 🚕 ZoomCab — Distributed Ride Matching System
# Instructions to Run on Three Laptops (Same WiFi Network)
#
# ⚠️  PORT NOTE:
#   The Python distributed server now runs on PORT 5500 (NOT 5000).
#   Port 5000 is used by the Node.js backend (Zoomcab-main/backend).
#   Both servers can run at the same time without conflicts.
#
# Quick Start:
#   Laptop 3 (Server) : pip install flask         → python server.py      (runs on :5500)
#   Laptop 2 (Driver) : pip install requests      → python driver_client.py
#   Laptop 1 (Rider)  : pip install requests      → python rider_client.py
#
# Node.js backend : http://localhost:5000  (frontend connects here)
# Python server   : http://localhost:5500  (distributed demo connects here)
