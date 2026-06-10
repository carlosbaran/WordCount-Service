import logging
import os
import sys
import threading
from abc import ABC, abstractmethod
from typing import List, Dict, Callable, Any
import rpyc
from rpyc.utils.server import ThreadedServer

logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class BaseLoadBalancer(ABC):
    """Abstract load balancer for per-request selection."""

    def __init__(self, backend_servers: List[str]):
        self.backend_servers = backend_servers
        self._lock = threading.Lock()
        logger.info(f"{self.__class__.__name__} initialized with backends: {backend_servers}")

    @abstractmethod
    def select_server(self) -> str:
        """Select a backend server. Assumes all servers are always available."""
        pass

    def mark_request_start(self, server: str):
        pass

    def mark_request_end(self, server: str):
        pass


class RoundRobinBalancer(BaseLoadBalancer):
    def __init__(self, backend_servers: List[str]):
        super().__init__(backend_servers)
        self._index = 0
        self._rr_lock = threading.Lock()

    def select_server(self) -> str:
        """Round robin selection - assumes all servers are always available."""
        with self._rr_lock:
            server = self.backend_servers[self._index]
            self._index = (self._index + 1) % len(self.backend_servers)
            logger.info(f"Round Robin selected: {server}")
            return server


class LeastConnectionsBalancer(BaseLoadBalancer):
    def __init__(self, backend_servers: List[str]):
        super().__init__(backend_servers)
        self._active: Dict[str, int] = {s: 0 for s in backend_servers}  # Number of active requests per server
        self._lc_lock = threading.Lock()

    def select_server(self) -> str:
        """Select server with least active connections - assumes all servers are always available."""
        with self._lc_lock:
            server = min(self.backend_servers, key=lambda s: self._active.get(s, 0))
            logger.info(f"Least Connections selected: {server} (active: {self._active.get(server, 0)})")
            return server

    def mark_request_start(self, server: str):
        with self._lc_lock:
            self._active[server] = self._active.get(server, 0) + 1

    def mark_request_end(self, server: str):
        with self._lc_lock:
            if self._active.get(server, 0) > 0:
                self._active[server] -= 1

# Choose from environment variable at docker-compose.yml
def create_balancer(algorithm: str, backend_servers: List[str]) -> BaseLoadBalancer:
    algo = algorithm.lower()
    if algo == 'least_connections':
        logger.info("Using least_connections algorithm")
        return LeastConnectionsBalancer(backend_servers)
    if algo == 'round_robin':
        logger.info("Using round_robin algorithm")
        return RoundRobinBalancer(backend_servers)
    logger.warning(f"Unknown algorithm '{algorithm}', defaulting to round_robin")
    return RoundRobinBalancer(backend_servers)


class LoadBalancedProxyService(rpyc.Service):
    """RPyC front-end that proxies calls to backend WordCountService instances.

    The balancer instance is attached as a class attribute at startup so the
    standard ThreadedServer can instantiate the service class without needing
    a custom factory. This avoids the earlier AttributeError when passing a
    factory function to ThreadedServer.
    """

    # Will be set to the balancer instance in main() before server.start()
    balancer: BaseLoadBalancer = None  # type: ignore

    # Simple persistent connection pool to avoid frequent connect/disconnect churn
    _pool_lock = threading.Lock()
    _conn_pool: Dict[str, rpyc.Connection] = {}
    _conn_locks: Dict[str, threading.Lock] = {}

    @classmethod
    def _get_backend_lock(cls, server: str) -> threading.Lock:
        with cls._pool_lock:
            if server not in cls._conn_locks:
                cls._conn_locks[server] = threading.Lock()
            return cls._conn_locks[server]

    @classmethod
    def _get_backend_connection(cls, server: str) -> rpyc.Connection:
        # Return a connection from pool, creating if needed. Assumes servers are always available.
        with cls._pool_lock:
            conn = cls._conn_pool.get(server)
            if conn is not None:
                return conn
            
            # Create a new connection
            host, port_s = server.split(':')
            port = int(port_s)
            new_conn = rpyc.connect(host, port, config={'sync_request_timeout': 30, 'allow_public_attrs': True, 'heartbeat': 5})
            cls._conn_pool[server] = new_conn
            return new_conn

    # Utility selection method used by each exposed method
    def _with_backend(self, func: Callable[[rpyc.Connection, str], Any]):
        server = self.balancer.select_server()
        self.balancer.mark_request_start(server)

        # Log current active connections per server
        if isinstance(self.balancer, LeastConnectionsBalancer):
            with self.balancer._lc_lock:
                active_snapshot = self.balancer._active.copy()
            logger.info(f"{server} new connection: {active_snapshot}")

        lock = self._get_backend_lock(server)
        try:
            logger.info(f"Routing request to backend {server}")
            with lock:  # serialize calls per backend connection
                conn = self._get_backend_connection(server)
                return func(conn, server)
        finally:
            self.balancer.mark_request_end(server)

            # Log current active connections per server
            if isinstance(self.balancer, LeastConnectionsBalancer):
                with self.balancer._lc_lock:
                    active_snapshot = self.balancer._active.copy()
                logger.info(f"{server} ended task: {active_snapshot}")

    # Exposed methods mirror backend service
    def exposed_list_files(self):
        return self._with_backend(lambda c, s: c.root.list_files())

    def exposed_count_word(self, filename: str, keyword: str):
        return self._with_backend(lambda c, s: c.root.count_word(filename, keyword))

    # Debug/inspection helper returning both the count and which backend handled it.
    def exposed_count_word_with_backend(self, filename: str, keyword: str):
        count, backend = self._with_backend(lambda c, s: (c.root.count_word(filename, keyword), s))
        return {"count": count, "backend": backend}


def main():
    backend_servers = ['server1:18861', 'server2:18861', 'server3:18861']
    algorithm = os.getenv('LOAD_BALANCER_ALGORITHM', 'round_robin')
    listen_port = int(os.getenv('FRONTEND_PORT', '8000'))

    balancer = create_balancer(algorithm, backend_servers)

    logger.info("Phase 3 RPyC Load Balancer starting (no fault tolerance)")
    logger.info(f"Algorithm: {algorithm}")
    logger.info(f"Backend servers: {backend_servers}")
    logger.info(f"Listening on port {listen_port}")

    # Inject balancer instance into service class
    LoadBalancedProxyService.balancer = balancer

    server = ThreadedServer(
        LoadBalancedProxyService,
        port=listen_port,
        protocol_config={'allow_public_attrs': True, 'heartbeat': 5}
    )
    try:
        server.start()
    except KeyboardInterrupt:
        logger.info("Shutting down load balancer (KeyboardInterrupt)")
    finally:
        logger.info("Stopped")


if __name__ == "__main__":
    main()