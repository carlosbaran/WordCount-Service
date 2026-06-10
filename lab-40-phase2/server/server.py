import rpyc
import os
import redis
import threading
import logging
import sys
from rpyc.utils.server import ThreadedServer

# Unified logging for server, no timestamps
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


class WordCountService(rpyc.Service):
    TEXTS_DIR = "/data/texts"
    # Class-level, lazily initialized Redis client shared across all connections in this process
    _redis_client = None
    _redis_lock = threading.Lock()

    def __init__(self):
        """Initialize service instance; ensure a shared Redis client exists."""
        logger.info("WordCountService instance created; health OK")
        super().__init__()

        # Lazily initialize a shared Redis client only once per container
        if WordCountService._redis_client is None:
            logger.info("Attempting to connect to Redis (first-time init)...")
            try:
                with WordCountService._redis_lock:
                    if WordCountService._redis_client is None:
                        client = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)
                        client.ping()  # Test the connection
                        WordCountService._redis_client = client
                        logger.info("Connected to Redis successfully")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {e}")

        # Instance reference to the shared client (may be None if connection failed)
        self.redis_client = WordCountService._redis_client
    
    def on_connect(self, conn):
        """Called when a client connects"""
        logger.info("Client connected")
    
    def on_disconnect(self, conn):
        """Called when a client disconnects"""
        logger.info("Client disconnected")
    
    def exposed_list_files(self):
        """Return a list of filenames available in the TEXTS_DIR"""
        try:
            files = os.listdir(self.TEXTS_DIR)
            # Only return files (no directories)
            return [f for f in files if os.path.isfile(os.path.join(self.TEXTS_DIR, f))]
        except FileNotFoundError:
            return []
    
    def exposed_count_word(self, filename, keyword):
        """Count occurrences of a keyword in the specified file"""
        # Security checks to prevent directory traversal attacks and absolute paths
        # Disallow absolute paths
        if os.path.isabs(filename):
            raise ValueError("Invalid filename: absolute paths are not allowed")
        # Disallow parent directory references
        if ".." in filename.split(os.sep):
            raise ValueError("Invalid filename: directory traversal not allowed")
        # Ensure only direct filenames (no nested directories)
        if os.path.basename(filename) != filename:
            raise ValueError("Invalid filename: nested paths are not allowed")
        
        # Create cache key from filename and keyword
        cache_key = f"{filename}:{keyword.lower()}"
        
        # Try to get result from Redis cache first
        if self.redis_client:
            try:
                cached_result = self.redis_client.get(cache_key)
                if cached_result is not None:
                    count = int(cached_result)
                    logger.info(f"Cache HIT for '{keyword}' in '{filename}': {count}")
                    return count
                else:
                    logger.info(f"Cache MISS for '{keyword}' in '{filename}'")
            except Exception as e:
                logger.error(f"Redis error during cache lookup: {e}")
            
        file_path = os.path.join(self.TEXTS_DIR, filename)
        # Final defense: ensure resolved path remains inside TEXTS_DIR
        texts_dir_abs = os.path.abspath(self.TEXTS_DIR)
        file_path_abs = os.path.abspath(file_path)
        if not file_path_abs.startswith(texts_dir_abs + os.sep) and file_path_abs != texts_dir_abs:
            raise ValueError("Invalid filename: access outside of texts directory is not allowed")
        logger.info(f"Starting count for keyword '{keyword}' in file '{filename}'")
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read().lower()
                keyword_lower = keyword.lower()
                words = content.replace('.', ' ').replace(',', ' ').replace('!', ' ').replace('?', ' ').replace(';', ' ').replace(':', ' ').replace('\n', ' ').split()
                count = words.count(keyword_lower)
                
                # Store result in Redis cache with time to live - of 300 seconds
                if self.redis_client:
                    try:
                        self.redis_client.setex(cache_key, 300, count)
                        logger.info(f"Result cached for '{keyword}' in '{filename}': {count}")
                    except Exception as e:
                        logger.error(f"Redis error during cache storage: {e}")
                
                return count
                
        except FileNotFoundError:
            raise FileNotFoundError(f"File '{filename}' not found in {self.TEXTS_DIR}")


if __name__ == "__main__":
    logger.info("=== Starting WordCount Server ===")
    logger.info("Python server starting up...")
    logger.info("Initializing server...")
    
    try:
        logger.info("Creating ThreadedServer instance...")
        server = ThreadedServer(
            WordCountService,
            port=18861,
            protocol_config={'allow_public_attrs': True, 'heartbeat': 5}
        )
        logger.info("Server created successfully")
        logger.info("Starting WordCount service on port 18861...")
        server.start()
    except Exception as e:
        logger.exception(f"Error starting server: {e}")
        raise