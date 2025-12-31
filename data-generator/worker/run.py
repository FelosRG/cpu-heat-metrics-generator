from cpu import CPU

import os
from redis import Redis
from pathlib import Path
from dotenv import load_dotenv

FILE_DIR = Path(__file__).resolve().parent
BASE_DIR = FILE_DIR.resolve().parent

# Load environment variables
load_dotenv(BASE_DIR / ".env")

# Establish connection to Redis
r = Redis(
    host="localhost",
    port=int(os.getenv("REDIS_PORT")),
    db=0,
    decode_responses=True,
    password=os.getenv("REDIS_PASSWORD")
)

# Load CPU simulation configuration
num_cpus = int(os.getenv("NUM_CPUS_TO_SIMULATE"))
cpu_pool = []
for cpu_id in range(num_cpus):
    cpu_pool.append(CPU(cpu_config = r.hgetall(f"cpu:{cpu_id}")))

# Start the main simulation loop
while True:
    for cpu in cpu_pool:
        cpu.update()


