#!/usr/bin/env python3
"""
Interactive caching test script for the WordCount service.
This script demonstrates cache hits and misses with timing information.
"""

import rpyc
import time
import sys
import redis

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
        conn = rpyc.connect("wordcount_server", 18861, config={'heartbeat': 5})
        print("Connected successfully!\n")
        test_cases = [
            ("ForrestGump.txt", "forrest", "First request - should be CACHE MISS"),
            ("ForrestGump.txt", "forrest", "Same request - should be CACHE HIT"),
            ("ForrestGump.txt", "gump", "Different word - should be CACHE MISS"),
            ("ForrestGump.txt", "gump", "Same different word - should be CACHE HIT"),
            ("OliverTwist.txt", "oliver", "Different file - should be CACHE MISS"),
            ("OliverTwist.txt", "oliver", "Same file request - should be CACHE HIT"),
        ]
        print("Starting caching tests...\n")
        print("=" * 60)
        for i, (filename, keyword, description) in enumerate(test_cases, 1):
            print(f"\nTest {i}: {description}")
            print(f"Searching for '{keyword}' in '{filename}'")
            
            start_time = time.time()
            result = conn.root.count_word(filename, keyword)
            end_time = time.time()
            
            duration = end_time - start_time
            print(f"Result: {result} occurrences")
            print(f"Time taken: {duration:.4f} seconds")
            
            time.sleep(0.5)
        
        print("\n" + "=" * 60)
        print("Caching test completed!")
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