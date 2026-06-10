import rpyc
import time
import os
import logging
import sys
import threading

# Unified logging for client
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s - %(message)s',
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger(__name__)

def request_worker(server_host, server_port, filename, keyword, i):
    """Thread worker for making a request to the load balancer."""
    try:
        conn = rpyc.connect(server_host, server_port, config={'sync_request_timeout': 30, 'heartbeat': 5})
        logger.info(f"Request {i}: Searching for '{keyword}' in '{filename}'")
        count = conn.root.count_word(filename, keyword)
        logger.info(f"Request {i} Result: '{keyword}' appears {count} times in '{filename}'")
        conn.close()
        time.sleep(0.5)  # Small delay to see load balancing clearly
    except FileNotFoundError as e:
        logger.error(f"Error counting '{keyword}' in '{filename}': {e}")
    except ValueError as e:
        logger.error(f"Security error for '{filename}': {e}")
    except Exception as e:
        logger.exception(f"Unexpected error counting '{keyword}' in '{filename}': {e}")


def main():
    try:
        # Optional startup delay to allow other containers to initialize fully
        startup_delay = int(os.getenv('STARTUP_DELAY_SECONDS', '30'))
        logger.info(f"Waiting for services to get ready (sleeping {startup_delay}s)...")
        time.sleep(startup_delay)  # Give services more time to start up and stabilize
        
        logger.info("Connecting to WordCount service through load balancer...") 
        # Simple connection to load balancer (assuming it's always available in Phase 3)
        conn = rpyc.connect(
            "load_balancer",
            8000,
            config={'sync_request_timeout': 30, 'heartbeat': 5}
        )
        logger.info("Connected through load balancer!")
        
        logger.info("Connected successfully!")
        
        # Test 1: List available files
        logger.info("--- Listing Available Files ---")
        files = conn.root.list_files()
        logger.info(f"Available files: {', '.join(files) if files else 'No files found'}")
        
        # Test 2: Count words - demonstrating load balancing
        logger.info("--- Testing Word Count and Load Balancing ---")
        test_cases = [
            ("ForrestGump.txt", "forrest"),
            ("ForrestGump.txt", "gump"), 
            ("ForrestGump.txt", "life"),
            ("OliverTwist.txt", "oliver"),
            ("OliverTwist.txt", "twist"),
            ("OliverTwist.txt", "london"),
            ("ForrestGump.txt", "box"),
            ("OliverTwist.txt", "workhouse"),
            ("ForrestGump.txt", "chocolates"),
        ]
        
        threads = []
        for i, (filename, keyword) in enumerate(test_cases, 1):
            t = threading.Thread(target=request_worker, args=("load_balancer", 8000, filename, keyword, i))
            t.start()
            threads.append(t)
        
        # Wait for all threads to finish
        for t in threads:
            t.join()

        # Test 3: Demonstrate load balancing with debug method
        logger.info("--- Testing Load Balancing with Backend Identification ---")
        for i in range(6):
            try:
                result = conn.root.count_word_with_backend("ForrestGump.txt", "forrest")
                logger.info(f"Load Balance Test {i+1}: Count={result['count']}, Backend={result['backend']}")
                time.sleep(0.2)
            except Exception as e:
                logger.error(f"Backend identification test failed: {e}")
        
        # Test 4: Try an invalid filename
        logger.info("--- Testing Security ---")
        try:
            conn.root.count_word("../etc/passwd", "root")
        except ValueError as e:
            logger.info(f"Security check working: {e}")
        
        # Test 5: Try a non-existent file
        try:
            conn.root.count_word("nonexistent.txt", "test")
        except FileNotFoundError as e:
            logger.info(f"File not found handling: {e}")
        logger.info("--- Phase 3 Tests Complete ---")
        logger.info("Check the server logs to see which servers handled which requests!")
        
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
        logger.info("   docker exec -it <container_name> /bin/bash")
        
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