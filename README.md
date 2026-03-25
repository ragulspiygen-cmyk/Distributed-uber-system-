# Zoomcab (Distributed Uber System)

## Abstract
Zoomcab is a distributed, horizontally scalable ride-sharing platform designed to simulate the core mechanics of an Uber-like service. Built with a modern microservices-inspired architecture, it efficiently connects riders with drivers in real-time. By utilizing decentralized patterns and fast in-memory data structures, the system ensures high performance, fault tolerance, and concurrency control when dealing with high-throughput ride requests and real-time geospatial tracking.

## Algorithms & Distributed Architecture

Zoomcab leverages several fundamental distributed systems concepts and algorithms to ensure reliability and performance:

- **Leader Election (Bully Algorithm)**: In a multi-node environment, the backend employs the Bully Algorithm to elect a master node. By using Redis-backed heartbeats and TTLs, if the elected leader crashes, the system automatically runs a new election to pick the node with the highest priority to resume authoritative tasks.
- **Geospatial Indexing & Nearest Neighbor Search**: Driver locations are continuously ingested and indexed using **Redis GEO (Geohash)**. When a rider requests a trip, the system performs a high-speed radius query to find the nearest vehicles. It falls back to calculating coordinate distances using the **Haversine formula** dynamically via the PostgreSQL database if cache layers are exhausted.
- **Distributed Locking & Atomic Transactions**: To prevent race conditions—such as two riders attempting to book the exact same driver simultaneously—Zoomcab implements **Redis Lua scripts** which executes Check-and-Set operations completely atomically. It also uses temporary distributed locks to prevent double-booking from the same user.
- **Microservices Pub/Sub (Event Bus)**: Decouples core services (ride matching, loyalty, ratings) using an Event-Driven Architecture. Services subscribe to and broadcast events asynchronously (e.g., `ride:completed` triggering payment and reward milestones).
- **Dynamic Surge Pricing Algorithm**: A real-time engine continuously evaluates regional demand-to-supply ratios mathematically. It dynamically applies surge multipliers (e.g., 1.5x, 2.0x) if active ride requests significantly outnumber available drivers in a defined geo-fenced region.
- **Central Orchestration (Master Controller)**: A Python-based master controller acts as the distributed network hub, successfully managing subprocess lifecycles for Node.js APIs, React clients, and mocked Python-socket testing clients, while logging everything cleanly to terminal stdout buffers.

## Project Structure

The project is divided into three main components:

- `backend/`: The Node.js Express backend. It acts as the backbone handling geospatial queries, Redis integration, ride matching algorithms, leader election, and pub/sub routing. It also features a conversational AI Concierge using the Gemini API.
- `frontend/`: A React/Vite-based web application styled with TailwindCSS. It provides a comprehensive UI featuring real-time interactive mapping, rider dashboards, driver HUDs, earnings reports, and seamless WebSockets communication.
- `distributed/`: P2P Python simulation environment that launches the backend, frontend, and provides programmatic terminal-based Driver and Rider clients.

## Prerequisites

- **Node.js**: Required for running the backend and frontend.
- **Python 3**: Required for the Master controller and distributed client simulations.
- **Redis**: Critical in-memory datastore used for geo-indexing, pub/sub, locks, and caching.
- **PostgreSQL**: Primary persistent database for user data, ride history, and system of record.

## Setup Instructions

### 1. Backend

1. Navigate to the `backend` directory: `cd backend`
2. Configure `.env` variables (e.g., `GEMINI_API_KEY`, `DATABASE_URL`).
3. Install dependencies: `npm install`
4. Run the backend server: `node server.js`

### 2. Frontend

1. Navigate to the `frontend` directory: `cd frontend`
2. Install dependencies: `npm install`
3. Start the dev server: `npm run dev`

### 3. Distributed Master Server (Python)

To run the whole stack concurrently with real-time logging, simply use the orchestrator:

- Start everything: `python distributed/server.py`
- Run a Driver bot: `python distributed/driver_client.py`
- Run a Rider bot: `python distributed/rider_client.py`