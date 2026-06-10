# Distributed Word Count Service with Fault Tolerance & Load Balancing

A multi-phase, high-performance distributed systems architecture designed to process massive text data (ForrestGump.txt, OliverTwist.txt) efficiently. This project showcases advanced software engineering implementations including custom load balancing policies, query caching layers, execution latency metrics, and robust fault-tolerance validation across containerized services using **Docker Compose**.

## Project Documentation

*   **📘 Final Technical Report:** [Read the Full Project Analysis & Empirical Results](./docs/ADS_countService_report_project.pdf)

## Architectural Phases & Features

The project is structured into distinct engineering milestones to incrementally solve distributed computation challenges:

*   **Phase 2: Baseline Distributed Service:** Establishment of the core client-server communication using containerized Python environments, baseline execution latency tracking, and response caching layers.
*   **Phase 3: Load Balancing Integration:** Implementation of a dedicated load_balancer/ routing tier utilizing smart scheduling algorithms to split text parsing traffic across multiple server nodes.
*   **Phase 4: Fault Tolerance & Resilience:** Advanced multi-node configuration capable of handling abrupt server dropouts. Validated via automated fault simulation test suites.

## Tech Stack

*   **Languages:** Python 3 (Client, Server, and Load Balancer modules).
*   **Infrastructure:** Docker & Docker Compose for multi-container orchestration.
*   **Testing & Metrics:** Custom Python stress-testing scripts evaluating caching efficiency, concurrent user thresholding, execution latency, and architectural resilience.

## Repository Structure Overview

├── docs/
│   └── ADS_countService_report_project.pdf  # Comprehensive technical project report
├── lab-40-phase2/                           # Core client-server & caching implementation
│   ├── client/                              # Python client & latency benchmarking
│   └── server/                              # Distributed text processing node
├── lab-40-phase3/                           # Load balancing tier implementation
│   ├── load_balancer/                       # Smart routing layer
│   └── texts/                               # Large dataset files (Forrest Gump, Oliver Twist)
└── lab-40-phase4/                           # Fault tolerance configuration & chaos testing
    ├── client/                              # Automated resilience validation scripts
    └── docker-compose.yml                   # Full infrastructure orchestration file

## How to Run & Deploy (Phase 4 Example)

### Prerequisites
*   Docker Installed
*   Docker Compose Installed

### Execution Steps
1. Navigate to the most advanced architecture milestone:
   cd lab-40-phase4

2. Build and launch the containerized cluster (Load Balancer, Client, and Servers) in detached mode:
   docker-compose up --build -d

3. Monitor logs to watch traffic distribution and fault tolerance routines in real time:
   docker-compose logs -f

## Testing & Validation Suite

You can execute specific profiling scripts located inside the client directories to stress-test the architectural bounds:

*   **Latency Testing:** Measures data processing speed across endpoints (test_execution_latency.py).
*   **Caching Evaluation:** Validates backend response memory performance (test_caching.py).
*   **Stress Testing:** Evaluates cluster performance under concurrent payload thresholds (test_stress.py).
*   **Chaos Engineering:** Simulates server crashes to evaluate multi-node recovery (test_fault_tolerance.py).
