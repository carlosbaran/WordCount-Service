#!/usr/bin/env python3
"""
Interactive caching test script for the WordCount service.
This script demonstrates cache hits and misses with timing information.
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
    print(f"\nTest {i}: {description}")
    print(f"Searching for '{keyword}' in '{filename}'")
    
    conn = rpyc.connect(server_host, server_port, config={'heartbeat': 5})
    start_time = time.time()
    result = conn.root.count_word(filename, keyword)
    end_time = time.time()
    
    duration = end_time - start_time
    with total_duration_lock:
        total_duration += duration

    print(f"Result: {result} occurrences")
    print(f"Time taken: {duration:.4f} seconds")

def flush_redis():
    try:
        r = redis.Redis(host="redis", port=6379)
        r.flushall()
        print("Redis cache flushed successfully!\n")
    except Exception as e:
        print(f"Could not flush Redis cache: {e}")

def test_caching():
    flush_redis()
    try:
        print("Connecting to WordCount service...")
        conn = rpyc.connect("load_balancer", 8000, config={'heartbeat': 5})
        print("Connected successfully!\n")
        test_cases = [
            ("LongForrestGump.txt", "forrest", "First file, first request - should be CACHE MISS"),
            ("LongForrestGump.txt", "forrest", "Same request - should be CACHE HIT"),
            ("LongForrestGump.txt", "gump", "Different word - should be CACHE MISS"),
            ("LongForrestGump.txt", "gump", "Same different word - should be CACHE HIT"),
            ("LongForrestGump.txt", "life", "Different word - should be CACHE MISS"),
            ("LongForrestGump.txt", "life", "Same different word - should be CACHE HIT"),
            ("LongForrestGump.txt", "you", "Different word - should be CACHE MISS"),
            ("LongForrestGump.txt", "you", "Same different word - should be CACHE HIT"),
            ("LongForrestGump.txt", "is", "Different word - should be CACHE MISS"),
            ("LongForrestGump.txt", "is", "Same different word - should be CACHE HIT"),
            ("LongForrestGump.txt", "said", "Different word - should be CACHE MISS"),
            ("LongForrestGump.txt", "said", "Same different word - should be CACHE HIT"),
            ("LongForrestGump.txt", "hello", "Last word - should be CACHE MISS"),
            ("LongForrestGump.txt", "hello", "Same last word - should be CACHE HIT"),
            ("LongOliverTwist.txt", "oliver", "Second file, first request - should be CACHE MISS"),
            ("LongOliverTwist.txt", "oliver", "Same request - should be CACHE HIT"),
            ("LongOliverTwist.txt", "twist", "Different word - should be CACHE MISS"),
            ("LongOliverTwist.txt", "twist", "Same different word - should be CACHE HIT"),
            ("LongOliverTwist.txt", "london", "Different word - should be CACHE MISS"),
            ("LongOliverTwist.txt", "london", "Same different word - should be CACHE HIT"),
            ("LongOliverTwist.txt", "hello", "Different word - should be CACHE MISS"),
            ("LongOliverTwist.txt", "hello", "Same different word - should be CACHE HIT"),
            ("LongOliverTwist.txt", "the", "Different word - should be CACHE MISS"),
            ("LongOliverTwist.txt", "the", "Same different word - should be CACHE HIT"),
            ("LongOliverTwist.txt", "not", "Different word - should be CACHE MISS"),
            ("LongOliverTwist.txt", "not", "Same different word - should be CACHE HIT"),
            ("LongOliverTwist.txt", "you", "Last word - should be CACHE MISS"),
            ("LongOliverTwist.txt", "you", "Same last word - should be CACHE HIT"),
        ]
        print("Starting tests...\n")
        print("=" * 60)

        total_start = time.time()

        threads = []

        for i, (filename, keyword, description) in enumerate(test_cases, 1):
            t = threading.Thread(target=request_worker, args=("load_balancer", 8000, filename, keyword, i, description))
            t.start()
            threads.append(t)

            # time.sleep(0.5)

        # Wait for all threads to finish
        for t in threads:
            t.join()

        total_end = time.time()
        wall_clock_time = total_end - total_start

        print("\n" + "=" * 60)
        print("Test completed!")
        print(f"Total requests duration: {total_duration:.4f} seconds")
        print(f"Total time taken: {wall_clock_time:.4f} seconds")
        print("\nCheck the server logs in your other terminal to see:")
        print("   - 'Cache MISS' for first-time requests")
        print("   - 'Cache HIT' for repeated requests")
        print("   - Performance differences between hits and misses")
        
        conn.close()
        
    except ConnectionRefusedError:
        print("Error: Could not connect to the server. Make sure the servers are running.")
    except Exception as e:
        print(f"Unexpected error: {e}")

def interactive_mode():
    """Interactive mode for manual testing"""
    try:
        print("Connecting to WordCount service for interactive mode...")
        conn = rpyc.connect("wordcount_server", 18861, config={'heartbeat': 5})
        print("Connected successfully!")
        print("\nInteractive mode - You can now test caching manually")
        print("Available commands:")
        print("  conn.root.count_word('filename', 'keyword')")
        print("  conn.root.list_files()")
        print("  exit() to quit")
        print("\nExample: conn.root.count_word('ForrestGump.txt', 'forrest')")
        print("-" * 50)
        
        # Start interactive Python shell with the connection available
        import code
        code.interact(local={'conn': conn, 'time': time})
        
    except ConnectionRefusedError:
        print("Error: Could not connect to the server. Make sure the servers are running.")
    except Exception as e:
        print(f"Unexpected error: {e}")

if __name__ == "__main__":
    print("WordCount Service Caching Test")
    print("=" * 40)
    # Default to automated test to avoid blocking input in container
    if len(sys.argv) > 1 and sys.argv[1] == "--interactive":
        interactive_mode()
    else:
        test_caching()