import os
import sys
import random
import math
import traci

# 1. System Setup
if 'SUMO_HOME' in os.environ:
    tools = os.path.join(os.environ['SUMO_HOME'], 'tools')
    sys.path.append(tools)
else:
    sys.exit("Please declare environment variable 'SUMO_HOME'")

# ==========================================
# DEMO CONFIGURATION
# ==========================================
DEMO_ARCHITECTURE = "Edge"      # Toggle between "Fixed", "Cloud", or "Edge"
DEMO_TRAFFIC_DENSITY = "Medium" 

density_scales = {"Low": "0.5", "Medium": "1.0", "High": "2.0"}
SCALE = density_scales[DEMO_TRAFFIC_DENSITY]

TLS_ID = "146732"
SCENARIO_PATH = "../scenario/MoSTScenario-master/scenario/most.sumocfg"
ROUTE_EDGES = ["-152701#4", "-152701#3", "-152701#2"] 
APPROACH_EDGES = ["-152701#4", "-152701#3"] 

def simulate_vanet_network(architecture, distance_to_rsu):
    """
    Advanced VANET Emulation using Gaussian/Sigmoid distributions, 
    Gilbert-Elliott Bursty Loss, and CSMA/CA Exponential Backoff.
    """
    if architecture == "Fixed": 
        return 0.0 
        
    if architecture == "Cloud":
        processing_time = 0.02  
        base_network = 0.20     
        jitter = abs(random.gauss(0.02, 0.015)) 
        packet_loss_chance = 0.05 
        
    elif architecture == "Edge":
        processing_time = 0.05  
        base_network = 0.005    
        base_dsrc_jitter = 0.002
        jitter = base_dsrc_jitter * math.exp(distance_to_rsu / 150)
        packet_loss_chance = 1.0 / (1.0 + math.exp(-0.05 * (distance_to_rsu - 250)))
        
    total_delay = processing_time + base_network + jitter
    
    retransmissions = 0
    current_loss_chance = packet_loss_chance

    while random.random() < current_loss_chance and retransmissions < 3:
        retransmissions += 1
        cw_multiplier = 2 ** retransmissions
        mac_delay = (base_network * cw_multiplier) + abs(random.gauss(0.001, 0.0005))
        total_delay += mac_delay
        current_loss_chance = max(current_loss_chance, 0.75) 
        
    return max(0, total_delay)

def run_visual_demo():
    traci.start(["sumo-gui", "-c", SCENARIO_PATH, "-b", "28800", "--scale", SCALE, "--start", "-d", "200"])
    
    print(f"\n--- DEMO STARTED ---")
    print(f"Architecture: {DEMO_ARCHITECTURE}")
    
    try: tls_pos = traci.junction.getPosition(TLS_ID)
    except: tls_pos = (0, 0)
        
    default_program = traci.trafficlight.getProgram(TLS_ID)
    
    try: traci.route.add("demo_route", ROUTE_EDGES)
    except: pass
    
    # ==========================================
    # V2X MACRO EMULATION (GLOSA & Reaction Times)
    # ==========================================
    existing_types = traci.vehicletype.getIDList()
    for v_type in ["demo_car", "demo_truck", "demo_motorcycle"]:
        if v_type not in existing_types:
            traci.vehicletype.copy("DEFAULT_VEHTYPE", v_type)
            if v_type == "demo_truck":
                traci.vehicletype.setVehicleClass(v_type, "truck")
                traci.vehicletype.setShapeClass(v_type, "truck")
            elif v_type == "demo_motorcycle":
                traci.vehicletype.setVehicleClass(v_type, "motorcycle")
                traci.vehicletype.setShapeClass(v_type, "motorcycle")

        if DEMO_ARCHITECTURE == "Edge":
            traci.vehicletype.setMaxSpeed(v_type, 20.0)
            traci.vehicletype.setTau(v_type, 0.5) 
            traci.vehicletype.setImperfection(v_type, 0.1)
        elif DEMO_ARCHITECTURE == "Cloud":
            traci.vehicletype.setMaxSpeed(v_type, 15.0)
            traci.vehicletype.setTau(v_type, 1.0) 
            traci.vehicletype.setImperfection(v_type, 0.3)
        else:
            traci.vehicletype.setMaxSpeed(v_type, 10.0)
            traci.vehicletype.setTau(v_type, 1.5) 
            traci.vehicletype.setImperfection(v_type, 0.8)

    step = 0
    pending_actions = [] 
    ambulance_spawn_time = None
    bus_spawned = False
    pedestrian_end_time = 0
    current_active_tier = 4
    last_spawn_time = 0

    while traci.simulation.getTime() < 28950:
        traci.simulationStep()
        current_time = traci.simulation.getTime() 
        
        # ==========================================
        # SET VISUALS & LOCK ON INTERSECTION
        # ==========================================
        if step == 0:
            try:
                traci.gui.setSchema("View #0", "real world") 
                traci.gui.setOffset("View #0", tls_pos[0], tls_pos[1])
                traci.gui.setZoom("View #0", 6000) 
            except: pass

        # ==========================================
        # SCENARIO
        # ==========================================
        if (current_time < 28825 or (28890 < current_time < 28910)) and (current_time - last_spawn_time) >= random.uniform(3.0, 5.0):
            v_type = random.choice(["demo_car", "demo_car", "demo_truck", "demo_motorcycle"])
            try: 
                traci.vehicle.add(f"bg_veh_{step}", "demo_route", typeID=v_type)
                last_spawn_time = current_time
            except: pass

        if current_time >= 28830 and ambulance_spawn_time is None:
            if "demo_ambulance_type" not in traci.vehicletype.getIDList():
                traci.vehicletype.copy("DEFAULT_VEHTYPE", "demo_ambulance_type")
                traci.vehicletype.setShapeClass("demo_ambulance_type", "emergency")
                traci.vehicletype.setColor("demo_ambulance_type", (255, 0, 0, 255)) 
                traci.vehicletype.setMaxSpeed("demo_ambulance_type", 25.0) 
                traci.vehicletype.setSpeedFactor("demo_ambulance_type", 1.5)
            try:
                traci.vehicle.add("demo_ambulance", "demo_route", typeID="demo_ambulance_type")
                ambulance_spawn_time = current_time
                print(f"\n[Time: {current_time}s] AMBULANCE DETECTED! Overriding traffic light.")
            except: pass

        # 3. Pedestrian Spawn & Button Press at 80 seconds
        if current_time == 28880:
            pedestrian_end_time = current_time + 15 
            print(f"\n[Time: {current_time}s] PEDESTRIAN DETECTED! Turning crosswalks Green.")
            try:
                traci.person.add("demo_pedestrian", "-152701#3", 20.0)
                traci.person.appendWalkingStage("demo_pedestrian", ["-152701#2"], 10.0)
                traci.person.setColor("demo_pedestrian", (0, 255, 255, 255))
            except Exception as e:
                print(f"--> [Warning] Could not spawn pedestrian: {e}")

        # 4. Spawn Standard City Bus at 115 seconds
        if current_time >= 28915 and not bus_spawned:
            if "demo_bus_type" not in traci.vehicletype.getIDList():
                traci.vehicletype.copy("DEFAULT_VEHTYPE", "demo_bus_type")
                traci.vehicletype.setVehicleClass("demo_bus_type", "bus")
                traci.vehicletype.setShapeClass("demo_bus_type", "bus")
                traci.vehicletype.setColor("demo_bus_type", (255, 255, 0, 255)) 
            try:
                if "bus_route" not in traci.route.getIDList():
                    traci.route.add("bus_route", ["-152701#3", "-152701#2"])
                traci.vehicle.add("demo_bus", "bus_route", typeID="demo_bus_type", departPos="free", departSpeed="max")
                print(f"\n[Time: {current_time}s] BUS DETECTED! Requesting priority.")
                bus_spawned = True
            except Exception as e:
                print(f"--> [Warning] Could not spawn bus: {e}")

        # ==========================================
        # ACTION SCHEDULER EXECUTION
        # ==========================================
        actions_to_remove = []
        for action in pending_actions:
            if current_time >= action["time_to_execute"]:
                print(f"Light Changed! ({action['desc']})")
                traci.trafficlight.setRedYellowGreenState(TLS_ID, action["state"])
                actions_to_remove.append(action)
        for action in actions_to_remove:
            pending_actions.remove(action)

        # ==========================================
        # PRIORITY LOGIC & RESTORATION
        # ==========================================
        if DEMO_ARCHITECTURE != "Fixed":
            active_vehicles = traci.vehicle.getIDList()
            detected_tier = 4 
            target_veh_id = None

            for veh_id in active_vehicles:
                if traci.vehicle.getRoadID(veh_id) in APPROACH_EDGES:
                    v_type = traci.vehicle.getTypeID(veh_id)
                    
                    if v_type == "demo_ambulance_type":
                        detected_tier = 1
                        target_veh_id = veh_id
                        break 
                    elif v_type == "demo_bus_type" and detected_tier > 3:
                        detected_tier = 3
                        target_veh_id = veh_id

            if current_time < pedestrian_end_time and detected_tier > 2:
                detected_tier = 2

            if detected_tier < 4:
                current_state = traci.trafficlight.getRedYellowGreenState(TLS_ID)
                controlled_links = traci.trafficlight.getControlledLinks(TLS_ID)
                
                if detected_tier == 2:
                    new_state = ["r"] * len(current_state)
                    for i, link in enumerate(controlled_links):
                        if link:
                            lane_id = link[0][0]
                            if "_c" in lane_id or "_w" in lane_id: 
                                new_state[i] = "G"
                            else:
                                try:
                                    allowed = traci.lane.getAllowed(lane_id)
                                    if "pedestrian" in allowed and "passenger" not in allowed:
                                        new_state[i] = "G"
                                except: pass
                    final_state_string = "".join(new_state)
                    desc = "Pedestrian Crossing Phase"
                    
                else:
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
                    desc = f"Tier {detected_tier} Priority Phase"

                if not any(a["state"] == final_state_string for a in pending_actions) and current_state != final_state_string:
                    distance = 0
                    if target_veh_id:
                        try:
                            veh_pos = traci.vehicle.getPosition(target_veh_id)
                            distance = math.hypot(veh_pos[0] - tls_pos[0], veh_pos[1] - tls_pos[1])
                        except: pass
                        
                    delay = simulate_vanet_network(DEMO_ARCHITECTURE, distance)
                    pending_actions.append({
                        "time_to_execute": current_time + delay,
                        "state": final_state_string,
                        "desc": desc
                    })
                    current_active_tier = detected_tier
            
            elif current_active_tier < 4 and len(pending_actions) == 0:
                print(f"[Time: {current_time}s] Priority event cleared. Restoring normal Tier 4 traffic.")
                traci.trafficlight.setProgram(TLS_ID, default_program)
                traci.trafficlight.setPhase(TLS_ID, 0) 
                current_active_tier = 4

        step += 1

    traci.close()
    sys.stdout.flush()

if __name__ == "__main__":
    run_visual_demo()