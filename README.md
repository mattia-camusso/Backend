# Microservice Architecture Backend

A modern microservice architecture with Redis-based inter-service communication.

## Architecture Overview

The backend is structured as a collection of microservices communicating via Redis pub/sub:

```
┌─────────────────────────────────────────────────┐
│                   Frontend                       │
└──────────────────┬──────────────────────────────┘
                   │ HTTP Requests
                   ▼
┌─────────────────────────────────────────────────┐
│         micro-access (Port 8000)                │
│    API Gateway + Authentication Service         │
│  - Handles /token directly                      │
│  - Routes other requests via Redis              │
└──────────┬──────────────────────────────────────┘
           │ Redis Pub/Sub
           ▼
    ┌──────────────────────────────────────┐
    │         Redis Message Broker          │
    └─────┬────┬────┬────┬─────────────────┘
          │    │    │    │
    ┌─────▼────▼────▼────▼─────────────────┐
    │       Microservices Layer             │
    │                                        │
    │  ┌──────────────┐  ┌───────────────┐  │
    │  │ micro-users  │  │micro-products │  │
    │  │ (Port 8001)  │  │  (Port 8002)  │  │
    │  │  User CRUD   │  │  Product CRUD │  │
    │  └──────┬───────┘  └──────┬────────┘  │
    │         │                 │            │
    │  ┌──────▼────────┐  ┌────▼─────────┐  │
    │  │micro-machines │  │ micro-demand │  │
    │  │ (Port 8003)   │  │  (Port 8004) │  │
    │  │ Machine CRUD  │  │  Demand CRUD │  │
    │  └──────┬────────┘  └──────┬───────┘  │
    └─────────┼───────────────────┼─────────┘
              │                   │
              ▼                   ▼
    ┌─────────────────────────────────────┐
    │      PostgreSQL Database            │
    │  (Shared by all services)           │
    └─────────────────────────────────────┘
```

## Services

### 1. **micro-access** (Port 8000) - API Gateway + Auth
- **Purpose**: Single entry point for all client requests + Authentication
- **Responsibilities**:
  - Handle /token endpoint directly (JWT token generation)
  - Route HTTP requests to other microservices via Redis
  - Handle CORS and middleware
  - Request/response correlation
  - Token validation
- **External Access**: Yes (Frontend connects here)
- **Database**: No

### 2. **micro-users** (Port 8001)
- **Purpose**: User management
- **Responsibilities**:
  - User CRUD operations
  - User data storage and retrieval
  - Password hashing
- **External Access**: Via Gateway
- **Database**: Yes (users table)

### 4. **micro-products** (Port 8003)
- **Purpose**: Product management
- **Responsibilities**:
  - Product CRUD operations
  - Fields: name, description, price, part_class, type
- **External Access**: Via Gateway
- **Database**: Yes (products table)

### 5. **micro-machines** (Port 8004)
- **Purpose**: Machine management
- **Responsibilities**:
  - Machine CRUD operations
  - Fields: name, description, capacity, status, machine_class
- **External Access**: Via Gateway
- **Database**: Yes (machines table)

### 5. **micro-demand** (Port 8004)
- **Purpose**: Demand management
- **Responsibilities**:
  - Demand CRUD operations
  - Fields: product_id, quantity, need_date
- **External Access**: Via micro-access (Gateway)
- **Database**: Yes (demand table)

## Prerequisites

- Python 3.10+
- PostgreSQL
- Redis Server

## Setup

### 1. Install Redis

**macOS:**
```bash
brew install redis
brew services start redis
```

**Linux:**
```bash
sudo apt-get install redis-server
sudo systemctl start redis
```

### 2. Configure Environment

Update `.env` file in the Backend directory:
```env
REDIS_URL=redis://localhost:6379
DATABASE_URL=postgresql+asyncpg://postgres:admin@localhost/fastapi_db
SECRET_KEY=your-secret-key-here
ACCESS_TOKEN_EXPIRE_MINUTES=30
```

### 3. Install Dependencies

For each microservice, install dependencies:

```bash
# micro-access
cd micro-access
pip install -r requirements.txt

# micro-users
cd ../micro-users
pip install -r requirements.txt

# micro-products
cd ../micro-products
pip install -r requirements.txt

# micro-machines
cd ../micro-machines
pip install -r requirements.txt

# micro-demand
cd ../micro-demand
pip install -r requirements.txt
```

## Running the Services

You can use the provided script to start all services automatically:

```bash
cd /path/to/Backend
./start-all-services.sh
```

Or manually run each service in separate terminals:

### Terminal 1 - Redis
```bash
redis-server
# Or if running as a service:
brew services start redis
```

### Terminal 2 - micro-access (Gateway + Auth)
```bash
cd /path/to/Backend/micro-access
uvicorn main:app --reload --port 8000
```

### Terminal 3 - micro-users
```bash
cd /path/to/Backend/micro-users
uvicorn main:app --reload --port 8001
```

### Terminal 4 - micro-products
```bash
cd /path/to/Backend/micro-products
uvicorn main:app --reload --port 8002
```

### Terminal 5 - micro-machines
```bash
cd /path/to/Backend/micro-machines
uvicorn main:app --reload --port 8003
```

### Terminal 6 - micro-demand
```bash
cd /path/to/Backend/micro-demand
uvicorn main:app --reload --port 8004
```

## API Endpoints

All requests go through the gateway at `http://localhost:8000`

### Authentication
- `POST /token` - Login and get JWT token
  ```json
  {
    "username": "user@example.com",
    "password": "password"
  }
  ```

### Users
- `POST /users/` - Create user
- `GET /users/{id}` - Get user by ID
- `GET /users/` - List users
- `PUT /users/{id}` - Update user
- `DELETE /users/{id}` - Delete user

### Products
- `POST /products/` - Create product
- `GET /products/{id}` - Get product by ID
- `GET /products/` - List products
- `PUT /products/{id}` - Update product
- `DELETE /products/{id}` - Delete product

### Machines
- `POST /machines/` - Create machine
- `GET /machines/{id}` - Get machine by ID
- `GET /machines/` - List machines
- `PUT /machines/{id}` - Update machine
- `DELETE /machines/{id}` - Delete machine

### Demand
- `POST /demand/` - Create demand
- `GET /demand/{id}` - Get demand by ID
- `GET /demand/` - List demands
- `PUT /demand/{id}` - Update demand
- `DELETE /demand/{id}` - Delete demand

## Frontend Integration

Update your frontend to point to the gateway:

```javascript
const API_BASE_URL = 'http://localhost:8000';
```

All existing endpoints remain the same, just change the base URL.

## Communication Flow

1. **Client → micro-access**: Frontend sends HTTP request to micro-access (port 8000)
2. **Direct handling**: If /token endpoint, micro-access handles it directly
3. **Forwarding → Redis**: For other endpoints, micro-access publishes request to appropriate service channel via Redis
4. **Service ← Redis**: Target microservice receives request from its Redis channel
5. **Service Processing**: Microservice processes request (may access database)
6. **Service → Redis**: Microservice publishes response back to response channel
7. **micro-access ← Redis**: micro-access receives response
8. **Client ← micro-access**: micro-access returns HTTP response to client

## Development

- Each service is independent and can be developed/deployed separately
- Services communicate only via Redis (no direct HTTP calls between services)
- Shared utilities are in the `shared/` directory
- All services share the same PostgreSQL database

## Troubleshooting

**Redis Connection Issues:**
- Ensure Redis is running: `redis-cli ping` should return `PONG`
- Check Redis URL in `.env` file

**Service Not Responding:**
- Check that all services are running
- Monitor Redis channels: `redis-cli MONITOR`
- Check service logs for errors

**Database Issues:**
- Ensure PostgreSQL is running
- Verify DATABASE_URL in `.env`
- Each service will automatically create its tables on startup

## Legacy Files

The following monolithic files are no longer used:
- `main.py` (replaced by micro-gateway)
- `auth.py` (functionality split into micro-access and shared/auth_utils.py)
- `database.py` (replaced by shared/database_utils.py)
- `models.py` (split across microservices)
- `schemas.py` (split across microservices)
- `routers/auth.py` (moved to micro-access)
- `routers/users.py` (moved to micro-users)
- `routers/numbers.py` (removed as no longer needed)

These can be safely deleted once migration is verified.
