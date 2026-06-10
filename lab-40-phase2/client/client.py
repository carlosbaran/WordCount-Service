import rpyc
import time
import os
import logging
import sys


# Unified logging for client
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)


def measure_latency(func, *args, **kwargs):
    """Measure execution latency of a function call."""
    start_time = time.time()
    result = func(*args, **kwargs)
    end_time = time.time()
    latency = end_time - start_time
    return result, latency


def main():
    try:
        # Optional startup delay to allow other containers to initialize fully
        startup_delay = int(os.getenv('STARTUP_DELAY_SECONDS', '20'))
        logger.info(f"Waiting for services to get ready (sleeping {startup_delay}s)...")
        time.sleep(startup_delay)
        
        logger.info("Connecting directly to WordCount server...")
        # Connect directly to the single server (no load balancer)
        max_retries = 5
        retry_delay = 2
        conn = None
        
        for attempt in range(max_retries):
            try:
                logger.info(f"Connection attempt {attempt + 1}/{max_retries}...")
                conn = rpyc.connect(
                    "wordcount_server",
                    18861,
                    config={'sync_request_timeout': 30, 'heartbeat': 5}
                )
                logger.info("Connected to WordCount server!")
                break
            except Exception as error:
                logger.warning(f"Connection attempt {attempt + 1} failed: {error}")
                if attempt < max_retries - 1:
                    logger.info(f"Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                    retry_delay *= 2  # Exponential backoff
                else:
                    logger.error("All connection attempts failed.")
                    raise ConnectionRefusedError("Failed to connect to WordCount server")
        
        if conn is None:
            raise ConnectionRefusedError("Failed to establish connection after all attempts")
        
        logger.info("Connected successfully!")
        
        # Test 1: List available files
        logger.info("--- Listing Available Files ---")
        files, latency = measure_latency(conn.root.list_files)
        logger.info(f"Available files: {', '.join(files) if files else 'No files found'}")
        logger.info(f"List files latency: {latency:.4f} seconds")
        
        # Test 2: Count words in different files with various keywords (including performance measurement)
        logger.info("--- Testing Word Count with Performance Measurement ---")
        test_cases = [
            ("ForrestGump.txt", "forrest"),
            ("ForrestGump.txt", "forrest"),  # This should be a cache hit
            ("ForrestGump.txt", "gump"),
            ("ForrestGump.txt", "gump"),     # This should be a cache hit
            ("ForrestGump.txt", "life"),
            ("OliverTwist.txt", "oliver"),
            ("OliverTwist.txt", "twist"),
            ("OliverTwist.txt", "london"),
            ("OliverTwist.txt", "oliver"),   # This should be a cache hit
        ]
        
        for filename, keyword in test_cases:
            try:
                count, latency = measure_latency(conn.root.count_word, filename, keyword)
                logger.info(f"Count for '{keyword}' in '{filename}': {count} (latency: {latency:.4f}s)")
            except FileNotFoundError as e:
                logger.error(f"Error counting '{keyword}' in '{filename}': {e}")
            except ValueError as e:
                logger.error(f"Security error for '{filename}': {e}")
            except Exception as e:
                logger.exception(f"Unexpected error counting '{keyword}' in '{filename}': {e}")
        
        # Test 3: Try an invalid filename
        logger.info("--- Testing Security ---")
        try:
            _, latency = measure_latency(conn.root.count_word, "../etc/passwd", "root")
        except ValueError as e:
            logger.info(f"Security check working: {e}")
        
        # Test 4: Try a non-existent file
        try:
            _, latency = measure_latency(conn.root.count_word, "nonexistent.txt", "test")
        except FileNotFoundError as e:
            logger.info(f"File not found handling: {e}")
        
        logger.info("--- Tests Complete ---")
        
        # End connection
        conn.close()
        
    except ConnectionRefusedError:
        logger.error("Error: Could not connect to the server. Make sure the server is running.")
    except Exception as e:
        logger.exception(f"Unexpected error: {e}")


if __name__ == "__main__":
    
    # Init tests
    main()
    
    # Keep container alive - debugging/exec access
    timeout_minutes = int(os.getenv('KEEP_ALIVE_MINUTES', '5'))
    
    if timeout_minutes > 0:
        logger.info(f"Keeping container alive for {timeout_minutes} minutes...")
        logger.info("Exec into this container:")
        logger.info("   docker exec -it <container_name> /bin/sh")
        
        try:
            for minute in range(timeout_minutes):
                remaining = timeout_minutes - minute
                logger.info(f"Container will stop in {remaining} minute(s)...")
                time.sleep(60)
            
            logger.info("Timeout reached. Container shutting down...")
        except KeyboardInterrupt:
            logger.info("Container stopped by user")
    else:
        logger.info("Client finished immediately (set KEEP_ALIVE_MINUTES > 0 to not finish straight away)")