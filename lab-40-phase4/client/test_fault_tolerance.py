#!/usr/bin/env python3

"""
Semi-Interactive test-script to see how the system (load balancer) handles backend-server failures.
"""

import os
import random
import rpyc
import time
import sys
import redis
import threading
import re

# lock protecting accumulated_delay and requests_answered_ctr
success_lock = threading.Lock()
# measure accumulated tail-delay for all of the requests
accumulated_delay = 0.0
# counter for number of answered requests
requests_answered_ctr = 0

# lock protecting requests_dropped
failure_lock = threading.Lock()
# counter for number of dropped requests due to server failure
requests_dropped_ctr = 0

def request_worker(server_host, server_port, filename, keyword):
    """Thread worker for testing"""
    global success_lock, accumulated_delay, requests_answered_ctr
    global failure_lock, requests_dropped_ctr

    print(f"Searching for '{keyword}' in '{filename}'")
    
    try:
        conn = rpyc.connect(server_host, server_port, config={'heartbeat': 5, 'sync_request_timeout': 30})
        start_time = time.time()
        result = conn.root.count_word(filename, keyword)
        duration = time.time() - start_time

        with success_lock:
            accumulated_delay += duration
            requests_answered_ctr += 1

        print(f"{keyword}: {result} occurrences")
        print(f"Time taken: {duration:.4f} seconds")

    except Exception as e:
        print(f"Failed to connect to server!")
        with failure_lock:
            requests_dropped_ctr += 1
    finally:
        try:
            conn.close()
        except Exception:
            pass

def _normalize_to_words(text: str):
    # Replace common punctuation with spaces and split to words
    return re.sub(r"[\n\r\t.,!?;:\-_/\\\(\)\[\]\{\}\'\"]", " ", text.lower()).split()

def sample_words_from_file(file_path: str, max_words: int = 50000):
    """Read a file line-by-line and collect up to max_words words to avoid large memory use."""
    words = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line in f:
                words.extend(_normalize_to_words(line))
                if len(words) >= max_words:
                    break
    except Exception as e:
        print(f"Failed to open {file_path}!")
        raise e
    # Ensure we have some words; fallback to a tiny default set if needed
    if not words:
        words = ["the", "and", "to", "of", "a", "in", "that", "it", "is"]
    return words

def flush_redis():
    try:
        r = redis.Redis(host="redis", port=6379)
        r.flushall()
        print("Redis cache flushed successfully!\n")
    except Exception as e:
        print(f"Could not flush Redis cache: {e}")

def run_test(runtime, n_reps=2):
    global accumulated_delay, requests_answered_ctr
    global requests_dropped_ctr

    burst_size = 7
    sleep_between_bursts = 9
    # We'll send requests for the large files to exercise latency,
    # but we only sample keywords from the small base files to avoid OOM in the client.
    long_filenames = ["LongForrestGump.txt", "LongOliverTwist.txt"]
    base_map = {
        "LongForrestGump.txt": "ForrestGump.txt",
        "LongOliverTwist.txt": "OliverTwist.txt",
    }
    keyword_pools = dict()
    results = []

    # get baseline for new requests
    for long_name in long_filenames:
        base_name = base_map[long_name]
        base_file_path = os.path.join("/data/texts", base_name)
        # Limit how many words we store per file to keep memory sane
        keyword_pools[long_name] = sample_words_from_file(base_file_path, max_words=50000)

    # to allow running the test multiple times within the same session
    flush_redis()

    for i in range(n_reps):
        # reset variables 
        with success_lock:
            accumulated_delay = 0.0
            requests_answered_ctr = 0
        with failure_lock:
            requests_dropped_ctr = 0

        # check which servers are currently healthy
        try:
            conn = rpyc.connect("load_balancer", "8000", config={'heartbeat': 5})
            healthy_backends = conn.root.healthy_backends()
            print(f"WordCount service: healthy backend servers: {healthy_backends}")
        except Exception as e:
            print(F"Unexpected exception: {e}")
            raise e

        # send requests over <runtime> seconds to load_balancer
        try:
            print("Client connecting to WordCount service ...")
            conn = rpyc.connect("load_balancer", 8000, config={"heartbeat": 5, 'sync_request_timeout': 30})
            print("Connection successfull!\n")

            threads = []     

            # measure time delay for requests handled by healthy_backends
            start_time = time.time()
            while time.time() - start_time < runtime:
                for _ in range(burst_size):
                    filename = random.choice(long_filenames)
                    keyword = random.choice(keyword_pools[filename])
                    t = threading.Thread(target=request_worker, args=("load_balancer", 8000, filename, keyword))
                    t.start()
                    threads.append(t)
                time.sleep(sleep_between_bursts)
            
            for t in threads:
                t.join()

            avg_delay = (accumulated_delay / requests_answered_ctr) if requests_answered_ctr > 0 else float('inf')
            results.append((healthy_backends, avg_delay, requests_dropped_ctr))

            if i < n_reps - 1:
                print("\n===> Shut down or recover one or more servers!\n")
                time.sleep(30)

        except ConnectionRefusedError:
            print("Error: Could not connect to the server. Make sure the servers are running.")
        except Exception as e:
            print(f"Unexpected error: {e}")

    return results

if __name__ == "__main__":
    print("WordCount Service Fault Tolerance Test")
    print("=" * 40)

    random.seed(0)
    runtime_sec = 30
    n_reps = 3
    res = run_test(runtime_sec, n_reps)
    print(res)

