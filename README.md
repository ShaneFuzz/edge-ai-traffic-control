# Intelligent Edge-AI Traffic Control System

An advanced traffic simulation framework evaluating the performance, sustainability, and network efficiency of Edge vs. Cloud computing architectures for autonomous traffic management and emergency vehicle prioritization. 

## Project Overview
Modern Smart City intersections require ultra-low latency decision-making to prioritize emergency vehicles (Tier 1) and public transit (Tier 3) while maintaining optimal traffic flow (Tier 4). 

This project implements a **Hybrid 4-Tier Priority Logic** using Python and the Eclipse SUMO (Simulation of Urban MObility) TraCI API. 

### Methodology & Emulation
The physical MAC layer and radio transmission mechanics of Vehicular Ad-hoc Networks (VANETs) were mathematically emulated within the control logic:
* **Cloud Architecture (4G/LTE):** Emulated with Gaussian (Normal) jitter distribution, 200ms base latency, and static packet loss.
* **Edge Architecture (DSRC/802.11p):** Emulated with exponential signal degradation based on Euclidean distance, Sigmoid-curve Packet Delivery Ratios (PDR) mimicking the 250m DSRC "cliff effect," and a Gilbert-Elliott Markov model combined with CSMA/CA binary exponential backoff to replicate bursty packet loss.

## Repository Structure
```text
edge-ai-traffic-control/
│
├── data/                  # Output directory for factorial experiment CSVs
├── plots/                 # Generated PDF graphs (Queue, Wait Time, CO2, etc.)
├── scenario/              # SUMO network config files (MoST Scenario)
│
├── src/                   
│   ├── run_experiments.py # Headless batch execution (45 runs)
│   ├── generate_plots.py  # Data visualization and statistical plotting
│   └── demo_visual.py     # GUI mode
│
├── requirements.txt       # Python dependencies
└── README.md              # Project documentation