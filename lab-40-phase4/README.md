# Phase 4 - Distributed Word Count with Load Balancing and Fault Tolerance

This phase extends the distributed word count service with health checks and graceful failover, while keeping scalable load balancing and shared caching.

## Architecture

- 1 Client container: connects to the load balancer, runs basic requests and demos
- 1 Load Balancer container: RPyC front-end that distributes requests to backends
- 3 Server containers: identical WordCount replicas behind the balancer
- 1 Redis container: shared cache used by all servers

## Key Features

### Load Balancing Algorithms

Two algorithms are available (selectable via env var):

1. Round Robin: sequential distribution across healthy backends
2. Least Connections (default): routes to the backend with the fewest in-flight requests

### Fault Tolerance

- Background health checks: periodic TCP checks mark servers UP/DOWN automatically
- Automatic failover: unhealthy servers are removed from selection until healthy again
- Connection resilience: the load balancer maintains a lightweight per-backend connection and drops/recreates it on error
- Client connection retries: exponential backoff when connecting to the balancer; optional direct fallback to server1 for debugging

### Shared Caching

- Redis cache with 300s TTL per (filename, keyword)
- Cache hits/misses logged on the server

### Observability

- Load balancer logs selections and active request counts (for Least Connections)
- Debug endpoint on the balancer returns which backend handled the request
- Optional: list healthy backends at runtime

## Running the System

### 1) Start (Least Connections by default)

```bash
docker-compose up --build
```

Note: Large long-text fixtures (LongForrestGump.txt, LongOliverTwist.txt) are auto-generated inside the server image at build time by concatenating the base texts many times. They are intentionally not stored in the repository.

### 2) Switch Algorithm (optional)

Edit `docker-compose.yml` and change the environment variable for the load balancer:

- `LOAD_BALANCER_ALGORITHM=round_robin`
- or `LOAD_BALANCER_ALGORITHM=least_connections`

Then rebuild/restart:

```bash
docker-compose down
docker-compose up --build
```

## Files Structure

```text
.
├── client/
│   ├── Dockerfile
│   ├── client.py                  # Client that connects to the load balancer (includes retries, demo requests)
│   ├── test_stress.py             # Load distribution / stress test with backend IDs
│   ├── test_comparison.py         # Concurrent short vs long comparison (includes Redis flush)
│   ├── test_execution_latency.py  # Latency measurements via load balancer on long/short texts
│   └── test_fault_tolerance.py    # Semi-interactive failover/fault-tolerance demonstration
├── load_balancer/
│   ├── Dockerfile
│   └── load_balancer.py           # RR/Least-Connections + health checks + connection management
├── server/
│   ├── Dockerfile
│   └── server.py                  # WordCount server with Redis caching and basic safeguards
├── texts/
│   ├── ForrestGump.txt
│   ├── OliverTwist.txt
│   ├── (auto) LongForrestGump.txt
│   └── (auto) LongOliverTwist.txt
└── docker-compose.yml             # 1 client, 1 load balancer, 3 servers, 1 Redis
```

## What the Client Does

The client waits briefly for services to come up, then:

1. Lists available files
2. Issues several concurrent word-count requests via the load balancer
3. Verifies security and nonexistent-file handling
4. Keeps the container alive for a short period so you can exec in and run additional tests

## Manual Tests

From another terminal, you can run targeted tests in the client container:

```bash
# Replace with your actual client container name if different
CLIENT=$(docker ps --filter name=client -q)

# Load distribution and backend IDs
docker exec -it "$CLIENT" python test_stress.py

# Compare short vs long files concurrently (includes Redis flush)
docker exec -it "$CLIENT" python test_comparison.py

# Measure execution latency across many requests (long + short)
docker exec -it "$CLIENT" python test_execution_latency.py

# Fault tolerance: semi-interactive failover test (run and follow on-screen steps)
docker exec -it "$CLIENT" python test_fault_tolerance.py
```

### Debug: Which backend handled the request?

The load balancer exposes a debug helper `count_word_with_backend` that returns both the count and the backend identity:

```python
# Inside the client container (python REPL)
import rpyc
c = rpyc.connect("load_balancer", 8000, config={"sync_request_timeout": 30, "heartbeat": 5})
c.root.count_word_with_backend("ForrestGump.txt", "forrest")  # {"count": 42, "backend": "server2:18861"}
```

You can also inspect the health view:

```python
c.root.healthy_backends()  # e.g., ["server1:18861", "server3:18861"]
```

## Demonstrating Fault Tolerance

1. Start the stack and issue some requests.
1. Stop one backend (for example, server2):

```bash
docker-compose stop server2
```

1. Watch the load balancer logs. Within a few seconds it will mark the server DOWN and stop routing to it.
1. Start the backend again and observe it being marked UP and re-entering rotation:

```bash
docker-compose start server2
```

1. Optionally query `healthy_backends()` via the debug REPL shown above.

## Monitoring

Follow logs to observe request routing, cache behavior, and health changes:

```bash
# All logs
docker-compose logs -f

# Specific services
docker-compose logs -f load_balancer
docker-compose logs -f server1
docker-compose logs -f server2
docker-compose logs -f server3
```

## Expected Behavior

- Round Robin: even distribution among healthy servers
- Least Connections: favors servers with fewer active requests; distribution adapts under uneven load
- Health checks: unhealthy servers are excluded; they are automatically re-added when reachable again
- Caching: repeated identical queries are faster and logged as cache HITs on the server

## Configuration Reference

- LOAD_BALANCER_ALGORITHM (default in compose: `least_connections`): `round_robin` or `least_connections`
- FRONTEND_PORT (default: `8000`): port where the load balancer listens
- STARTUP_DELAY_SECONDS (client; default in code: `30`, compose: `20`): initial wait before tests
- KEEP_ALIVE_MINUTES (client; default in compose: `10`): how long to keep client running for interactive use
- Redis TTL (server): 300 seconds per cached result (hardcoded)
- Health check interval/timeouts (LB): interval 7s, timeout 2.5s (hardcoded)

## Log Examples

### Load Balancer

```text
INFO - Using least_connections algorithm
INFO - Routing request to backend server2:18861
INFO - server2:18861 new connection: {"server1:18861": 1, "server2:18861": 2, "server3:18861": 0}
WARNING - Server server2:18861 marked DOWN
INFO - Server server2:18861 marked UP
```

### Server

```text
INFO - Cache MISS for 'forrest' in 'ForrestGump.txt'
INFO - Result cached for 'forrest' in 'ForrestGump.txt': 42
INFO - Cache HIT for 'forrest' in 'ForrestGump.txt': 42
```

## Differences from Phase 3

- Health checks and automatic backend eviction/admission
- Resilient backend connection handling at the load balancer
- Client-side connection retries with exponential backoff (and optional direct fallback for debugging)
- Debug introspection endpoints: `count_word_with_backend`, `healthy_backends`

## Notes

- The large files LongForrestGump.txt and LongOliverTwist.txt are generated in the server image during build; they are not stored in the repo.
- For quickest feedback on Least Connections behavior, issue concurrent requests (the provided client already does this).
