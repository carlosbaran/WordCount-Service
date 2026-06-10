#!/usr/bin/env python3
"""
Load balancing test script for the WordCount service.
This script demonstrates load distribution across multiple servers.
"""

import rpyc
import time
import sys
import redis
import threading

total_duration_lock = threading.Lock()
total_duration = 0.0

def request_worker(server_host, server_port, filename, keyword, i, description):
    """Thread worker for testing"""
    global total_duration
    
    conn = rpyc.connect(server_host, server_port, config={'heartbeat': 5})
    start_time = time.time()
    result = conn.root.count_word(filename, keyword)
    end_time = time.time()
    
    duration = end_time - start_time
    with total_duration_lock:
        total_duration += duration

    print(f"{description}: {result} occurrences, {duration:.4f} seconds")
    
    time.sleep(0.5)

def flush_redis():
    try:
        r = redis.Redis(host="redis", port=6379)
        r.flushall()
        print("Redis cache flushed successfully!\n")
    except Exception as e:
        print(f"Could not flush Redis cache: {e}")

def test_load_balancing():
    flush_redis()
    try:
        print("Connecting to WordCount service through load balancer...")
        conn = rpyc.connect("load_balancer", 8000, config={'heartbeat': 5})
        print("Connected successfully!\n")
        
        test_cases = [
            ("LongForrestGump.txt", "forrest", "Long file"),
            ("ForrestGump.txt", "forrest", "Short file"),
            ("OliverTwist.txt", "oliver", "Short file"),
            ("LongForrestGump.txt", "gump", "Long file"),
            ("ForrestGump.txt", "gump", "Short file"),
            ("OliverTwist.txt", "tiwst", "Short file"),
            ("LongForrestGump.txt", "hello", "Long file"),
            ("ForrestGump.txt", "hello", "Short file"),
            ("OliverTwist.txt", "hello", "Short file"),
            ("LongForrestGump.txt", "you", "Long file"),
            ("ForrestGump.txt", "you", "Short file"),
            ("OliverTwist.txt", "you", "Short file"),
            ("LongForrestGump.txt", "the", "Long file"),
            ("ForrestGump.txt", "the", "Short file"),
            ("OliverTwist.txt", "the", "Short file"),
        ]
        print("Starting tests...\n")
        print("=" * 60)
        
        total_start = time.time()

        threads = []

        for i, (filename, keyword, description) in enumerate(test_cases, 1):
            t = threading.Thread(target=request_worker, args=("load_balancer", 8000, filename, keyword, i, description))
            t.start()
            threads.append(t)

            time.sleep(0.2)

        # Wait for all threads to finish
        for t in threads:
            t.join()

        total_end = time.time()
        wall_clock_time = total_end - total_start
        
        print("\n" + "=" * 70)
        print("Load balancing test completed!")
        print(f"Total requests duration: {total_duration:.4f} seconds")
        print(f"Total time taken: {wall_clock_time:.4f} seconds")
        print("\nObservations:")
        print("   - Check which servers handled requests")
        print("   - Round Robin: Should distribute requests evenly in sequence")
        print("   - Least Connections: Should prefer servers with fewer active requests")
        print("\nTo test different algorithms:")
        print("   1. Stop the services: docker-compose down")
        print("   2. Edit docker-compose.yml: Change LOAD_BALANCER_ALGORITHM")
        print("   3. Restart: docker-compose up")
        
        conn.close()
        
    except ConnectionRefusedError:
        print("Error: Could not connect to the load balancer. Make sure it's running.")
    except Exception as e:
        print(f"Unexpected error: {e}")


def test_caching_with_load_balancer():
    """Test caching behavior with load balancer"""
    try:
        print("Connecting for caching test...")
        conn = rpyc.connect("load_balancer", 8000, config={'heartbeat': 5})
        print("Connected!\n")
        
        test_cases = [
            ("ForrestGump.txt", "forrest", "First request - should be CACHE MISS"),
            ("ForrestGump.txt", "forrest", "Same request - may hit different server"),
            ("ForrestGump.txt", "gump", "Different word - should be CACHE MISS"),
            ("ForrestGump.txt", "gump", "Same different word - may hit different server"),
        ]
        
        print("Testing caching behavior with load balancer...\n")
        for i, (filename, keyword, description) in enumerate(test_cases, 1):
            print(f"Test {i}: {description}")
            print(f"Searching for '{keyword}' in '{filename}'")
            
            start_time = time.time()
            result = conn.root.count_word_with_backend(filename, keyword)
            end_time = time.time()
            
            duration = end_time - start_time
            print(f"Result: {result['count']} occurrences")
            print(f"Handled by: {result['backend']}")
            print(f"Time taken: {duration:.4f} seconds\n")
            
            time.sleep(1)
        
        print("Note: With load balancing, cache hits depend on which server handles the request!")
        conn.close()
        
    except ConnectionRefusedError:
        print("Error: Could not connect to the load balancer.")
    except Exception as e:
        print(f"Unexpected error: {e}")


if __name__ == "__main__":
    print("Phase 3 - Load Balancing Test")
    print("=" * 40)
    
    if len(sys.argv) > 1 and sys.argv[1] == "--caching":
        test_caching_with_load_balancer()
    else:
        test_load_balancing()