# Word Count Service - Phase 2

This is a simplified version of the distributed word count service that meets the Phase 2 requirements.

## Architecture

The Phase 2 system consists of three main components:

1. **Client Container**: Sends word count requests directly to the server and measures performance latency
2. **WordCount Server Container**: Processes word count requests and uses Redis for caching
3. **Redis Container**: Provides caching functionality to improve performance

## Key Features

- **Direct Client-Server Communication**: Client connects directly to the WordCount server using RPyC (no load balancer)
- **Performance Measurement**: Client measures and logs execution latency for each request
- **Redis Caching**: Server caches results in Redis with a 300-second TTL to demonstrate cache hits/misses
- **Security**: Basic path traversal protection for file access
- **Logging**: Comprehensive logging to track cache hits, misses, and performance

## Running the Service

1. Build and start all containers:

```bash
docker-compose up --build
```

1. Monitor the logs to see:
   - Client performance measurements
   - Server cache hit/miss information
   - Request processing times

1. To test caching behavior interactively:

```bash
docker exec -it <client_container_name> python test_caching.py
# Or run the execution latency suite
docker exec -it <client_container_name> python test_execution_latency.py
```

## Files Structure

```text
.
├── client/
│   ├── Dockerfile
│   ├── client.py                 # Main client with performance measurement
│   ├── test_caching.py           # Caching behavior demonstration
│   └── test_execution_latency.py # Extended latency measurement suite
├── server/
│   ├── Dockerfile
│   └── server.py          # WordCount server with Redis caching
├── texts/
│   ├── ForrestGump.txt
│   ├── OliverTwist.txt
│   ├── (auto) LongForrestGump.txt
│   └── (auto) LongOliverTwist.txt
└── docker-compose.yml     # Single server configuration
```

## Performance Measurement

Note on text files: The large files `LongForrestGump.txt` and `LongOliverTwist.txt` are
auto-generated during the server image build by concatenating the base files multiple times.
They are not stored in the repository to keep it small.

The client automatically measures and logs:

- Connection latency
- File listing latency  
- Word count request latency (showing cache hits vs misses)

Example output:

```text
INFO - Count for 'forrest' in 'ForrestGump.txt': 15 (latency: 0.0234s)
INFO - Count for 'forrest' in 'ForrestGump.txt': 15 (latency: 0.0012s)  # Cache hit
```

## Key Differences from later Phases

- No load balancer: direct client-server communication
- Single WordCount server instance
- No fault tolerance yet (no health checks/failover)
- Focus on core word counting and caching functionality
