
# 📘 **Orchestrator API – README**

## 🚀 Overview
The **Orchestrator API** is the central controller of the real-time face-swapping platform.  
Its job is to manage GPU nodes, allocate user sessions, handle WebRTC signaling, and scale GPU workers up or down based on demand.

This service **does not perform face swapping** — it simply decides *where* face swapping will happen and ensures that GPU nodes are created and destroyed efficiently.

---

## 🧩 Responsibilities

The Orchestrator API handles:

### **1. Session Management**
- Start face-swap sessions  
- Assign sessions to available GPU nodes  
- Stop sessions and free resources  

### **2. GPU Node Orchestration**
- Start new GPU nodes (via Docker or cloud API)  
- Track node status: idle, busy, starting, error  
- Automatically shut down idle nodes  
- Maintain GPU node lifecycle  

### **3. WebRTC Signaling**
- Handle SDP offer/answer exchanges  
- Relay signaling messages between frontend and GPU node  
- Provide WebRTC endpoint info to clients  

### **4. Cluster State**
- Store node registry and session mapping in Redis  
- Track health of nodes  
- Maintain system-wide state for all clients  

---

## 🏗 Project Structure

```
orchestrator-api/
│
├── app/
│   ├── main.py               → FastAPI entry point
│   ├── routers/              → HTTP endpoints
│   │   ├── sessions.py       → start/stop session APIs
│   │   ├── nodes.py          → start/stop/list GPU nodes
│   │   └── signaling.py      → WebRTC offer/answer handling
│   ├── services/             → core logic
│   │   ├── docker_manager.py → start/stop GPU node containers
│   │   ├── node_registry.py  → track node state in Redis
│   │   └── session_manager.py→ assign sessions to nodes
│   ├── models/               → request/response schemas
│   ├── utils/                → helpers (ID generator, timers)
│   └── config.py             → environment variables, settings
│
├── requirements.txt
└── README.md
```

---

## ⚙️ How It Works (High-Level)

### **1. Frontend requests a face-swap session**
```
POST /session/start
```
Orchestrator:
- checks for idle GPU node  
- spins up a new GPU node if needed  
- assigns user to that node  
- returns node connection details (WebRTC URL, signaling URL)

---

### **2. Frontend establishes WebRTC with the GPU node**
The orchestrator relays WebRTC signaling between them until the direct connection is formed.

---

### **3. GPU node performs real-time face swapping**
The orchestrator has no heavy workload beyond:
- routing  
- bookkeeping  
- node management  

---

### **4. Session ends**
```
POST /session/stop
```
Orchestrator:
- marks node as idle  
- may shut it down later if unused  

---

## 🔌 Main API Endpoints

### **Session APIs**
- `POST /session/start` – allocate a GPU node & create session  
- `POST /session/stop` – release resources  

### **Node Management**
- `POST /nodes/start` – manually start a GPU node  
- `POST /nodes/stop` – stop a node  
- `GET /nodes` – list all nodes and their status  
- `GET /health` – orchestrator/Redis/Docker health  

### **WebRTC Signaling**
- `/signaling/offer` – frontend → GPU node  
- `/signaling/answer` – GPU node → frontend  
- `/signaling/ice` – exchange ICE candidates  

---

## 🔧 Requirements

- Python 3.10+  
- FastAPI  
- Redis (for node registry & sessions)  
- Docker Engine (for starting GPU nodes)  
- WebSocket support for signaling  

This service does **not** require a GPU.

---

## 🛠 Setup Instructions

### **Option 1: Local Development**

1. **Create & activate virtual environment:**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment (optional):**
   ```bash
   cp env.example .env
   # Edit .env file with your settings (or use defaults)
   ```
   
   **Note:** Environment variables are optional. The application uses sensible defaults if `.env` is not present.

4. **Start Redis:**
   ```bash
   # Using Docker
   docker run -d -p 6379:6379 redis:7-alpine
   
   # Or install Redis locally and start the service
   ```

5. **Start the orchestrator:**
   ```bash
   uvicorn app.main:app --reload
   ```

### **Option 2: Docker Compose**

1. **Configure environment (optional):**
   ```bash
   cp env.example .env
   # Edit .env if needed
   ```

2. **Start services:**
   ```bash
   docker-compose up --build
   ```

   This will start both Redis and the Orchestrator API.

### **Environment Variables**

All configuration is done via environment variables or a `.env` file. See `env.example` for all available options.

**Required for local development:**
- `REDIS_HOST` - Redis host (default: `localhost`)
- `REDIS_PORT` - Redis port (default: `6379`)

**Optional (has defaults):**
- `API_HOST`, `API_PORT` - API server settings
- `DOCKER_SOCKET` - Docker socket path
- `GPU_NODE_IMAGE` - Docker image for GPU nodes
- `MAX_NODES`, `MIN_NODES` - Node scaling limits
- `LOG_LEVEL` - Logging level

The application will work with default values if no `.env` file is provided.

---

## 🎯 Future Enhancements

- Autoscaling rules (min/max GPU nodes)  
- Node crash detection and recovery  
- Auth for admin endpoints  
- Web dashboard to monitor GPU nodes  
- Billing / usage metrics  

---

## 📄 License
This project is for educational and personal use.  
Commercial licensing or deployment is your responsibility.
