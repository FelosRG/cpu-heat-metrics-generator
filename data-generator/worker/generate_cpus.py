# Internal physical variables
RANGE_IDLE_POWER_WATTS = (10.0, 16.0)
RANGE_MAX_POWER_WATTS = (100.0, 112.0)
RANGE_THERMAL_CAPACITANCE = (180.0, 220.0)
RANGE_THERMAL_RESISTANCE_FAN_ON = (0.5, 0.8)
RANGE_THERMAL_RESISTANCE_FAN_OFF = (2.5, 3.2)
RANGE_CPU_TEMPERATURE_SENSOR_NOISE = (0.15, 0.3)  # Noise level of the temperature measurments
RANGE_MIN_TASK_CPU_LOAD_PERCENT = (0.04, 0.08)    # Minimum CPU load for a task (0–1)

if __name__ == "__main__":

    print('Generating new cpus...')

    import os
    import random
    from pathlib import Path
    from redis import Redis
    from dotenv import load_dotenv

    FILE_DIR = Path(__file__).resolve().parent
    BASE_DIR = FILE_DIR.resolve().parent

    # Load enviromental variables from .env file
    load_dotenv(BASE_DIR / ".env")

    r = Redis(
        host=os.getenv("REDIS_HOST","localhost"),
        port=6379, 
        db=0,
        decode_responses=True,
        password=os.getenv("REDIS_PASSWORD")
    )
    r.flushdb()

    # Default dynamic simulation configuration
    r.set("simulation:config:sleep_time_per_cycle_ms", 1000)    # Sleep time per cycle (ms)
    r.set("simulation:config:publish_metrics_every_cycle", 50)  # Publish metrics every N cycles

    # Register the cpus
    for cpu_id in range(int(os.getenv('NUM_CPUS_TO_SIMULATE'))):
        r.hset(
            name=f"cpu:{cpu_id}",
            mapping={
                "cpu_id": cpu_id,
                "idle_power_watts": round(random.uniform(*RANGE_IDLE_POWER_WATTS),3),
                "max_power_watts": round(random.uniform(*RANGE_MAX_POWER_WATTS),3),
                "thermal_capacitance": round(random.uniform(*RANGE_THERMAL_CAPACITANCE),3),
                "thermal_resistance_fan_off": round(random.uniform(*RANGE_THERMAL_RESISTANCE_FAN_OFF),3),
                "thermal_resistance_fan_on": round(random.uniform(*RANGE_THERMAL_RESISTANCE_FAN_ON),3),
                "cpu_temperature_sensor_noise": round(random.uniform(*RANGE_CPU_TEMPERATURE_SENSOR_NOISE),3),
                "min_task_cpu_load_percent": round(random.uniform(*RANGE_MIN_TASK_CPU_LOAD_PERCENT),3)
            }
        )
    r.close()

    print('done!')

