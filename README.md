# Zoomcab (Distributed Uber System)

Zoomcab is a distributed ride-sharing platform that allows riders to match with drivers in real-time. The system has three main components: a Node.js-based backend for centralized ride matching and services, a React/Vite-based frontend for the user interface, and a Python-based distributed service containing the core server and driver/rider clients.

## Project Structure

The project is divided into three main components:

- `backend/`: The Node.js backend running Express. It handles centralized systems such as Redis integration, ride matching services, leader election, rating services, loyalty services, and event bus operations. It also includes an AI chatbot feature.
- `frontend/`: A React interface configured with Vite and TailwindCSS for the user, allowing for easy interaction with the Zoomcab platform.
- `distributed/`: P2P Python scripts simulating and running the distributed nature of the ride-sharing application. Includes `driver_client.py`, `rider_client.py`, and `server.py` for direct client-server communications over sockets/RPC.

## Prerequisites

- **Node.js**: Required for running the backend and frontend.
- **Python 3**: Required for the distributed backend simulation.
- **Redis**: Used in the backend for various caching and storage mechanisms.

## Setup Instructions

### Backend

1. Navigate to the `backend` directory: `cd backend`
2. Install dependencies: `npm install`
3. Run the backend server: `node server.js`

### Frontend

1. Navigate to the `frontend` directory: `cd frontend`
2. Install dependencies: `npm install`
3. Start the dev server: `npm run dev`

### Distributed Services (Python)

Ensure you have your virtual environment set up (e.g., `.venv`) and run the respective Python scripts:

- To start the server: `python distributed/server.py`
- To run a driver client: `python distributed/driver_client.py`
- To run a rider client: `python distributed/rider_client.py`