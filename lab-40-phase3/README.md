# Phase 3 - Distributed Word Count Service with Load Balancing

This is the Phase 3 implementation of a distributed word count service that demonstrates scalability through server replication and load balancing, **without fault tolerance**.

## Architecture

- **1 Client container**: Sends requests to the load balancer
- **1 Load Balancer container**: Distributes requests to servers using configurable algorithms
- **3 Server containers**: Identical replicas providing the word counting service
- **1 Redis container**: Shared cache for all servers

## Key Features

### Load Balancing Algorithms

The system implements two load balancing algorithms:

1. **Round Robin** (default): Distributes requests sequentially across all servers
2. **Least Connections**: Routes requests to the server with the fewest active connections

### No Fault Tolerance

- All servers are assumed to be always available
- No health checks or failure detection
- No automatic recovery mechanisms
- Simple, straightforward load distribution

### Server Identification

Each server logs its identity (`server1`, `server2`, `server3`) to demonstrate load distribution.

## Running the System

### 1. Start with Round Robin (Default)

```bash
docker-compose up --build
```

Note: Large long-text fixtures (`LongForrestGump.txt`, `LongOliverTwist.txt`) are
auto-generated inside the server image at build time by concatenating the base
texts multiple times. They are intentionally not kept in the repository to reduce size.

### 2. Test with Least Connections Algorithm

```bash
# Stop the system
docker-compose down

# Edit docker-compose.yml and change:
# LOAD_BALANCER_ALGORITHM=round_robin
# to:
# LOAD_BALANCER_ALGORITHM=least_connections

# Restart the system
docker-compose up --build
```

## Files Structure

```text
.
├── client/
│   ├── Dockerfile
│   ├── client.py                 # Client that talks to the load balancer
│   ├── test_comparison.py        # Concurrent short/long comparison (includes Redis flush)
│   ├── test_execution_latency.py # Latency measurements via load balancer
│   └── test_stress.py            # Load distribution / stress test with backend IDs
├── load_balancer/
│   ├── Dockerfile
│   └── load_balancer.py          # Implements Round Robin and Least Connections
├── server/
│   ├── Dockerfile
│   └── server.py                 # WordCount server with Redis caching and server identity logs
├── texts/
│   ├── ForrestGump.txt
│   ├── OliverTwist.txt
│   ├── (auto) LongForrestGump.txt
│   └── (auto) LongOliverTwist.txt
└── docker-compose.yml            # 1 client, 1 load balancer, 3 servers, 1 Redis
```

Note: The large files `LongForrestGump.txt` and `LongOliverTwist.txt` are auto-generated
inside the server image at build time and are not stored in the repository.

## Testing Load Balancing

### Automatic Tests

The client automatically runs tests that demonstrate load balancing:

1. **Basic functionality**: File listing and word counting
2. **Load distribution**: Multiple requests showing which server handles each
3. **Algorithm demonstration**: Uses the debug method to show server assignments

### Manual Testing

You can also run the dedicated load balancing test:

```bash
# Run the load balancing test
docker exec -it <client_container_name> python test_stress.py

# Test caching behavior (with backend identification)
docker exec -it <client_container_name> python test_stress.py --caching

# Compare short vs long files concurrently (includes Redis flush)
docker exec -it <client_container_name> python test_comparison.py

# Measure execution latency across many requests
docker exec -it <client_container_name> python test_execution_latency.py
```

### Monitoring Load Distribution

Watch the server logs to see load distribution:

```bash
# Watch all logs
docker-compose logs -f

# Watch specific server
docker-compose logs -f server1
docker-compose logs -f server2
docker-compose logs -f server3

# Watch load balancer
docker-compose logs -f load_balancer
```

## Expected Behavior

### Round Robin Algorithm

- Requests distributed in sequence: server1 → server2 → server3 → server1 → ...
- Each server gets approximately equal number of requests

### Least Connections Algorithm

- Requests routed to server with fewest active connections
- May show clustering if some requests take longer than others

Note: The load balancer maintains a per-backend connection pool. Setting a pool size greater than 1 (env var `BACKEND_POOL_SIZE`) allows multiple concurrent requests to flow to the same backend, which makes the Least Connections algorithm more effective under variable load.

## Log Output Examples

### Server Logs

```text
INFO - [server1] Starting count for keyword 'forrest' in file 'ForrestGump.txt'
INFO - [server1] Cache MISS for 'forrest' in 'ForrestGump.txt'
INFO - [server1] Request completed - Count: 42
```

### Load Balancer Logs

```text
INFO - Round Robin selected: server2:18861
INFO - Routing request to backend server2:18861
```

### Client Logs

```text
INFO - Request 1: Searching for 'forrest' in 'ForrestGump.txt'
INFO - Request 1 Result: 'forrest' appears 42 times in 'ForrestGump.txt'
INFO - Load Balance Test 1: Count=42, Backend=server2:18861
```

## Phase 3 Compliance

This implementation strictly follows Phase 3 requirements:

✅ **Scalability through replication**: Three identical server containers
✅ **Load balancer present**: Central request distribution component  
✅ **Two load balancing algorithms**: Round Robin and Least Connections
✅ **No fault tolerance**: Assumes all servers always available
✅ **Client connects to load balancer**: No direct server connections
✅ **Server identification**: Each server logs its identity for demonstration
✅ **Shared caching**: Redis cache shared across all servers

### Configuration Reference

- `LOAD_BALANCER_ALGORITHM` (default: `round_robin`): set to `least_connections` to enable LC.
- `FRONTEND_PORT` (default: `8000`): port where the load balancer listens.
- `BACKENDS` (default: `server1:18861,server2:18861,server3:18861`): comma-separated list of backend servers.
- `BACKEND_POOL_SIZE` (default: `3`): number of concurrent connections maintained per backend.

## Differences from Later Phases

- **No health checking**: Servers assumed always healthy
- **No failure recovery**: No mechanisms to handle server failures  
- **Simplified connection handling**: No connection retry or fallback logic
- **Basic load balancing**: Focuses on request distribution, not fault tolerance
