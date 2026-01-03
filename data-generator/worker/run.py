from cpu import CPU

import os
import time
import psutil
import datetime
import threading
import paho.mqtt.client as mqtt

from redis import Redis
from pathlib import Path
from zoneinfo import ZoneInfo
from dotenv import load_dotenv
from dataclasses import dataclass

@dataclass
class RunningAvg:
    """
    Efficiently computes a running average for telemetry
    values collected during the simulation.
    """
    n: int = 0
    mean_s: float = 0.0

    def add(self, x_s: float) -> None:
        self.n += 1
        self.mean_s += (x_s - self.mean_s) / self.n
    
    def reset(self) -> None:
        self.n = 0
        self.mean_s = 0.0

    @property
    def mean_ms(self) -> float:
        return self.mean_s * 1_000.0

class Counter:
    """
    Simple event counter with rate calculation.
    """

    def __init__(self) -> None: 
        self.n: int = 0
        self.to: float = time.time()

    def count(self) -> None:
        self.n += 1
    
    def current_rate(self) -> float:
        tf = time.time()
        return self.n / (tf-self.to)
    
    def reset(self) -> None:
        self.n = 0
        self.to = time.time()

def connect_to_redis() -> Redis:
    """
    Establish connection to Redis
    """
    r = Redis(
        host="redis",
        port=int(os.getenv("REDIS_PORT")),
        db=0,
        decode_responses=True,
        password=os.getenv("REDIS_PASSWORD")
    )
    return r

def publish_resource_telemetry():
    """
    Publish this script's resource utilization to Redis.
    """
    p = psutil.Process()
    r = connect_to_redis()
    try:
        cpu_usage = p.cpu_percent(interval=1.0)
        mem_usage = float(Path("/sys/fs/cgroup/memory.current").read_text()) / 1024 / 1024
        r.set("telemetry:cpu_usage", f"{cpu_usage:.2f}")
        r.set("telemetry:mem_usage_mb", f"{mem_usage:.2f}")
    finally:
        r.close()

FILE_DIR = Path(__file__).resolve().parent
BASE_DIR = FILE_DIR.resolve().parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")


r = connect_to_redis()

# Establish connections to Mosquitto
mosquitto = mqtt.Client(callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
mosquitto.max_queued_messages_set(2000) # Prevent unbounded message queueing
mosquitto.username_pw_set(
    os.getenv('MOSQUITTO_USER'),
    os.getenv('MOSQUITTO_PASSWORD')
)
mosquitto.connect("mosquitto", 1883, keepalive=60)
mosquitto.loop_start()
time.sleep(1)

# Wait until generate_cpus.py has been run
while True:
    data = r.hgetall(f"cpu:1")
    if data:
        time.sleep(1) # Ensures all CPUs have time to be generate
        break
    print('CPUs have not been generated. Run generate_cpus.py to continue')
    time.sleep(2)

# Load simulation configuration from redis
config_sleep_time_per_cycle = float(r.get("simulation:config:sleep_time_per_cycle_ms"))/1000.0
config_publish_metrics_every_cycle = int(r.get("simulation:config:publish_metrics_every_cycle"))

# Load CPU simulation configuration
num_cpus = int(os.getenv("NUM_CPUS_TO_SIMULATE"))
cpu_pool = []
for cpu_id in range(num_cpus):
    cpu_pool.append(CPU(cpu_config = r.hgetall(f"cpu:{cpu_id}")))

num_cpus = len(cpu_pool) 

# Running averages for timing telemetry
avg_cycle =  RunningAvg()
avg_cpu_update = RunningAvg()
avg_publish = RunningAvg()

# Counter to measure the output publish rate to mosquitto
publish_counter = Counter()

# Start the main simulation loop
cycle_counter = 0
REPORT_EVERY  = 50

while True:

    t_cycle_o = time.perf_counter()
    
    for cpu in cpu_pool:
        cpu_id = cpu.cpu_id

        t_o = time.perf_counter()
        cpu.update()
        t_f = time.perf_counter()
        avg_cpu_update.add(t_f - t_o)

        if cycle_counter % config_publish_metrics_every_cycle == 0:
            cpu_telemetry = cpu.get_telemetry()
            if mosquitto.is_connected():
                t_o = time.perf_counter()
                mosquitto.publish(
                    f"sensor/{cpu_id}/temperature",
                    payload=cpu_telemetry["temperature"],
                    qos=0
                )
                publish_counter.count()
                t_f = time.perf_counter()
                avg_publish.add(t_f - t_o)

    time.sleep(config_sleep_time_per_cycle)
    t_cycle_f = time.perf_counter()
    avg_cycle.add(t_cycle_f - t_cycle_o)
        
    if (cycle_counter >= REPORT_EVERY) and (cycle_counter % REPORT_EVERY) == 0:

        avg_ms_per_cycle = round(avg_cycle.mean_ms, 3)
        avg_ms_update_cpu = round(avg_cpu_update.mean_ms, 3)
        avg_ms_push_to_mosquitto = round(avg_publish.mean_ms, 3)
        avg_publish_rate = round(publish_counter.current_rate(),3)

        r.set("telemetry:cycles_per_second", round(1000/avg_cycle.mean_ms, 3))
        r.set("telemetry:avg_ms_per_cycle", avg_ms_per_cycle)
        r.set("telemetry:avg_ms_publish_to_mosquitto", avg_ms_push_to_mosquitto)
        r.set("telemetry:avg_ms_update_cpu", avg_ms_update_cpu)
        r.set("telemetry:avg_publish_rate", avg_publish_rate)
        r.set("telemetry:timestamp", datetime.datetime.now(ZoneInfo("America/Mexico_City")).strftime('%Y-%m-%d %H:%M:%S'))

        th = threading.Thread(target=publish_resource_telemetry)
        th.start()

        print(avg_ms_per_cycle, "ms", end=' | ') ; print(avg_publish_rate, 'messages/s')
        avg_cycle.reset() ; avg_cpu_update.reset() ; avg_publish.reset() ; publish_counter.reset()
        
        # Update simulation parameters
        config_sleep_time_per_cycle = float(r.get("simulation:config:sleep_time_per_cycle_ms"))/1000.0
        config_publish_metrics_every_cycle = int(r.get("simulation:config:publish_metrics_every_cycle"))

    cycle_counter += 1


