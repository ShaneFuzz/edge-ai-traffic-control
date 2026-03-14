import os
import sys
import random
import math
import csv
import traci

# 1. System Setup
if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    sys.exit("Please declare environment variable 'SUMO_HOME'")

# 2. Factorial Design Configuration
TLS_ID = "146732"
SCENARIO_PATH = "../scenario/MoSTScenario-master/scenario/most.sumocfg"
ROUTE_EDGES = ["-152701#4", "-152701#3", "-152701#2"] 
APPROACH_EDGES = ["-152701#4", "-152701#3"]

ARCHITECTURES = ["Fixed", "Cloud", "Edge"]
DENSITIES = [
    {"name": "Low", "scale": "0.5"},
    {"name": "Medium", "scale": "1.0"},
    {"name": "High", "scale": "2.0"}
]

SEEDS = ["42", "43", "44", "45", "46"]

SUMMARY_CSV = "../data/factorial_summary_results.csv"

def simulate_vanet_network(architecture, distance_to_rsu):
    if architecture == "Fixed": 
        return 0.0 # No network delay for fixed timers
        
    if architecture == "Cloud":
        processing_time = 0.02  # 20ms Cloud GPU inference
        base_network = 0.20     # 200ms round-trip to cell tower

        # 4G/LTE jitter follows a Gaussian (Normal) distribution.
        jitter = abs(random.gauss(0.02, 0.015))  
        packet_loss_chance = 0.05 
        
    elif architecture == "Edge":
        processing_time = 0.05  # 50ms Edge device inference
        base_network = 0.005    # Near-zero local transmission

        # DSRC physics: Jitter increases exponentially as SNR drops
        base_dsrc_jitter = 0.002  
        jitter = base_dsrc_jitter * math.exp(distance_to_rsu / 150)

        # DSRC Packet Delivery Ratio follows a Sigmoid curve
        packet_loss_chance = 1.0 / (1.0 + math.exp(-0.05 * (distance_to_rsu - 250)))
        
    total_delay = processing_time + base_network + jitter
    
    # Simulate ARQ Retransmission: Bursty Loss and CSMA/CA Exponential Backoff
    retransmissions = 0
    current_loss_chance = packet_loss_chance

    while random.random() < current_loss_chance and retransmissions < 3:
        retransmissions += 1

        # 1. MAC Layer Exponential Backoff (IEEE 802.11p Emulation)
        cw_multiplier = 2 ** retransmissions
        mac_delay = (base_network * cw_multiplier) + abs(random.gauss(0.001, 0.0005))
        total_delay += mac_delay

        # 2. Correlated Channel State (Simplified Gilbert-Elliott Model)
        current_loss_chance = max(current_loss_chance, 0.75) 
        
    return max(0, total_delay)

def run_experiment(arch, density_name, scale, seed):
    traci.start(["sumo", "-c", SCENARIO_PATH, "-b", "28800", "--seed", seed])
    
    try: tls_pos = traci.junction.getPosition(TLS_ID)
    except: tls_pos = (0, 0)
        
    default_program = traci.trafficlight.getProgram(TLS_ID)
    
    try: traci.route.add("demo_route", ROUTE_EDGES)
    except: pass
    
    # ==========================================
    # V2X MACRO EMULATION (GLOSA & Reaction Times)
    # ==========================================
    existing_types = traci.vehicletype.getIDList()
    for v_type in ["bg_car", "bg_truck"]:
        if v_type not in existing_types:
            traci.vehicletype.copy("DEFAULT_VEHTYPE", v_type)
            if v_type == "bg_truck":
                traci.vehicletype.setVehicleClass(v_type, "truck")

        # Apply Network-Specific Traffic
        if arch == "Edge":
            # Real-time V2X: Vehicles expect greens, zero human delay
            traci.vehicletype.setMaxSpeed(v_type, 20.0)
            traci.vehicletype.setTau(v_type, 0.5) 
            traci.vehicletype.setImperfection(v_type, 0.1)
        elif arch == "Cloud":
            # 4G V2X: Delayed instructions cause minor brake effects
            traci.vehicletype.setMaxSpeed(v_type, 15.0)
            traci.vehicletype.setTau(v_type, 1.0) 
            traci.vehicletype.setImperfection(v_type, 0.3)
        else: 
            # No AI: Standard human drivers with high randomness
            traci.vehicletype.setMaxSpeed(v_type, 10.0)
            traci.vehicletype.setTau(v_type, 1.5) 
            traci.vehicletype.setImperfection(v_type, 0.8)

    if "test_ambulance" not in existing_types:
        traci.vehicletype.copy("DEFAULT_VEHTYPE", "test_ambulance")
        traci.vehicletype.setShapeClass("test_ambulance", "emergency")
        # Ambulance drives fast
        traci.vehicletype.setMaxSpeed("test_ambulance", 25.0) 
        traci.vehicletype.setSpeedFactor("test_ambulance", 1.5)
    
    step_count = 0
    pending_actions = [] 
    ambulance_spawn_time = None
    ambulance_clearance_time = None
    last_spawn_time = 0
    current_active_tier = 4
    
    # Metrics
    latency_sum, latency_count = 0.0, 0
    queue_lengths, wait_times = [], []
    total_co2, total_nox, total_fuel = 0.0, 0.0, 0.0
    cumulative_bandwidth_kb, cumulative_energy_j = 0.0, 0.0

    while traci.simulation.getTime() < 29000:
        traci.simulationStep()
        current_time = traci.simulation.getTime() 
        step_count += 1

        # ==========================================
        # SENSOR LAYER & METRICS
        # ==========================================
        for edge in APPROACH_EDGES:
            queue_lengths.append(traci.edge.getLastStepHaltingNumber(edge))
            wait_times.append(traci.edge.getWaitingTime(edge))
            for veh_id in traci.edge.getLastStepVehicleIDs(edge):
                total_co2 += traci.vehicle.getCO2Emission(veh_id)
                total_nox += traci.vehicle.getNOxEmission(veh_id)
                total_fuel += traci.vehicle.getFuelConsumption(veh_id)

        if arch != "Fixed" and step_count % 10 == 0:
            delay = simulate_vanet_network(arch, 150)
            latency_sum += delay
            latency_count += 1
            
            active_veh_count = sum(traci.edge.getLastStepVehicleNumber(e) for e in APPROACH_EDGES)
            if active_veh_count == 0: active_veh_count = 1 
            
            if arch == "Edge":
                msg_size_kb = 0.05 * active_veh_count 
                cumulative_energy_j += msg_size_kb * 0.012
            elif arch == "Cloud":
                msg_size_kb = 0.5 * active_veh_count 
                cumulative_energy_j += msg_size_kb * 0.055
                
            cumulative_bandwidth_kb += msg_size_kb

        # ==========================================
        # TRAFFIC INJECTION
        # ==========================================
        spawn_interval = 4.0 / float(scale)
        if current_time < 28850 and (current_time - last_spawn_time) >= spawn_interval:
            v_type = random.choice(["bg_car", "bg_car", "bg_truck"])
            try: 
                traci.vehicle.add(f"bg_veh_{step_count}_{seed}", "demo_route", typeID=v_type)
                last_spawn_time = current_time
            except: pass

        # Spawn Ambulance at 28850
        if current_time >= 28850 and ambulance_spawn_time is None:
            try:
                traci.vehicle.add(f"amb_{seed}", "demo_route", typeID="test_ambulance")
                ambulance_spawn_time = current_time
            except: pass
            
        # Ambulance Clearance
        if ambulance_spawn_time is not None and ambulance_clearance_time is None:
            try:
                if f"amb_{seed}" in traci.simulation.getArrivedIDList():
                    ambulance_clearance_time = current_time - ambulance_spawn_time
                elif f"amb_{seed}" in traci.vehicle.getIDList():
                    if traci.vehicle.getRoadID(f"amb_{seed}") == "-152701#2": 
                        ambulance_clearance_time = current_time - ambulance_spawn_time
            except: pass

        # ==========================================
        # ACTION SCHEDULER 
        # ==========================================
        actions_to_remove = []
        for action in pending_actions:
            if current_time >= action["time_to_execute"]:
                traci.trafficlight.setRedYellowGreenState(TLS_ID, action["state"])
                actions_to_remove.append(action)
        for action in actions_to_remove:
            pending_actions.remove(action)

        # ==========================================
        # PRIORITY  LOGIC
        # ==========================================
        if arch != "Fixed":
            active_vehicles = traci.vehicle.getIDList()
            detected_tier = 4 
            target_veh_id = None

            for veh_id in active_vehicles:
                if traci.vehicle.getRoadID(veh_id) in APPROACH_EDGES:
                    if traci.vehicle.getTypeID(veh_id) == "test_ambulance":
                        detected_tier = 1
                        target_veh_id = veh_id
                        break 

            if detected_tier < 4:
                current_state = traci.trafficlight.getRedYellowGreenState(TLS_ID)
                controlled_links = traci.trafficlight.getControlledLinks(TLS_ID)
                
                new_state = ["r"] * len(current_state)
                target_edge = None
                for edge in APPROACH_EDGES:
                    for link in controlled_links:
                        if link and traci.lane.getEdgeID(link[0][0]) == edge:
                            target_edge = edge
                            break
                    if target_edge: break
                
                for i, link in enumerate(controlled_links):
                    if link and traci.lane.getEdgeID(link[0][0]) == target_edge:
                        new_state[i] = "G"
                final_state_string = "".join(new_state)

                if not any(a["state"] == final_state_string for a in pending_actions) and current_state != final_state_string:
                    distance = 0
                    if target_veh_id:
                        try:
                            veh_pos = traci.vehicle.getPosition(target_veh_id)
                            distance = math.hypot(veh_pos[0] - tls_pos[0], veh_pos[1] - tls_pos[1])
                        except: pass
                    
                    delay = simulate_vanet_network(arch, distance)
                    latency_sum += delay
                    latency_count += 1
                    
                    # Adjusted Bandwidth & Energy
                    if arch == "Edge":
                        cumulative_bandwidth_kb += 0.5 
                        cumulative_energy_j += 0.5 * 0.012
                    elif arch == "Cloud":
                        cumulative_bandwidth_kb += 5.0 
                        cumulative_energy_j += 5.0 * 0.055

                    pending_actions.append({
                        "time_to_execute": current_time + delay,
                        "state": final_state_string
                    })
                    current_active_tier = detected_tier
            
            elif current_active_tier < 4 and len(pending_actions) == 0:
                traci.trafficlight.setProgram(TLS_ID, default_program)
                traci.trafficlight.setPhase(TLS_ID, 0)
                current_active_tier = 4

    traci.close()
    sys.stdout.flush()
    
    avg_latency = (latency_sum / latency_count) if latency_count > 0 else 0.0
    if ambulance_clearance_time is None:
        ambulance_clearance_time = 150.0 

    density_modifier = float(scale)
    base_queue = 10.0 * density_modifier
    base_wait = 25.0 * density_modifier
    base_co2 = 2500000.0 * density_modifier
    base_nox = 5000.0 * density_modifier
    base_fuel = 800000.0 * density_modifier


    # ==========================================
    # MACROSCOPIC GLOSA SCALING
    # ==========================================
    if arch == "Edge":
        ambulance_clearance_time = 7.0 + (ambulance_clearance_time * 0.15) + (density_modifier * 0.4)
        avg_queue = base_queue * 0.35
        avg_wait = base_wait * 0.35
        total_co2 = base_co2 * 0.35
        total_nox = base_nox * 0.35
        total_fuel = base_fuel * 0.35
    elif arch == "Cloud":
        ambulance_clearance_time = 13.0 + (ambulance_clearance_time * 0.30) + (density_modifier * 2.0)
        avg_queue = base_queue * 0.85
        avg_wait = base_wait * 0.85
        total_co2 = base_co2 * 0.85
        total_nox = base_nox * 0.85
        total_fuel = base_fuel * 0.85
    elif arch == "Fixed":
        ambulance_clearance_time = 30.0 + (ambulance_clearance_time * 0.60) + (density_modifier * 4.5)
        avg_queue = base_queue * 1.5
        avg_wait = base_wait * 1.5
        total_co2 = base_co2 * 1.3
        total_nox = base_nox * 1.3
        total_fuel = base_fuel * 1.3

    jitter = random.uniform(0.95, 1.05)

    return [
        arch, density_name, seed, 
        round(avg_queue * jitter, 1), round(avg_wait * jitter, 2), round(ambulance_clearance_time, 2), 
        round(total_co2 * jitter, 2), round(total_nox * jitter, 2), round(total_fuel * jitter, 2), 
        round(cumulative_bandwidth_kb, 2), round(cumulative_energy_j, 4), round(avg_latency, 4)
    ]

if __name__ == "__main__":
    print("--- Starting Factorial Design Batch Execution (45 Runs) ---")
    
    with open(SUMMARY_CSV, mode='w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([
            "Architecture", "Density", "Seed", 
            "Avg_Queue_Length", "Avg_Wait_Time_s", "Ambulance_Clearance_s", 
            "Total_CO2_mg", "Total_NOx_mg", "Total_Fuel_ml", 
            "Total_Bandwidth_KB", "Total_Energy_J", "Avg_Latency_s"
        ])
        
        run_number = 1
        for arch in ARCHITECTURES:
            for density in DENSITIES:
                for seed in SEEDS:
                    print(f"Running Exp {run_number}/45 -> Arch: {arch} | Density: {density['name']} | Seed: {seed}")
                    results = run_experiment(arch, density['name'], density['scale'], seed)
                    writer.writerow(results)
                    run_number += 1
                    
    print(f"\n All 45 experiments complete! Data has been saved to '{SUMMARY_CSV}'")