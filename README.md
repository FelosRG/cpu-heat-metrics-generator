# JDE - Data Generator 

> CPU Temperature Simulation

JDE stands for **“Journey to a Data Engineer”**, and this is the first part of my project to build an entire data engineering pipeline.  
In this part, I built a CPU temperature simulation where I can measure the temperature of **N CPUs** and collect their data.


## Simulation parameters

There are two kinds of settings that can be tweaked:
- Environmental variables (if changed, the simulation must be restarted for the changes to take effect)
- Fixed Redis entries (for dynamic settings that can be changed “on the fly”)


### Enviromental variables settings

> ⚠ *If change the simulation must be restarted for the changes to take effect*

```
# REDIS CONFIGURATION

REDIS_PASSWORD = xxxxxxxxxxxxx
COMPOSE_PROJECT_NAME = jde-data-generator
REDIS_PORT = 6379

# SIMULATION CONFIGURATION (generate_cpus.py)

NUM_CPUS_TO_SIMULATE = 50

# SIMULATION RUNTIME CONFIGURATION

MAX_WORKERS = 100
THROTTLE_PER_CPU_SIMULATION_LOOP_SECONDS = 0  # Delay per CPU simulation loop

# FASTAPI SERVER CONFIGURATION

FAST_API_PORT = 53241
```

### Mosquitto setup 

Once the Mosquitto container is running set up a user and password with these commands
```
docker compose exec mosquitto sh
mosquitto_passwd -c /mosquitto/config/passwords myuser
# enter password, then:
exit
```

and add the user and password as environmental variables in .env file

```
MOSQUITTO_USER = 
MOSQUITTO_PASSWORD =
```

Check if everything okey by running data-generator/mosquitto/mosquitto_test.py

