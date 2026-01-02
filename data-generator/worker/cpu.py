import time
import math
import datetime 
import random

def sample_next_timestamp(start_timestamp: float, p_per_day: float) -> datetime:
    """
    Sample the next event timestamp using an exponential distribution.

    This function models a random event that has a given probability of
    occurring within one day. It converts that daily probability into an
    exponential rate and samples a waiting time accordingly.
    """
    if not (0 < p_per_day < 1):
        raise ValueError("p_per_day must be between 0 and 1 (exclusive).")
    # Convert "probability within 1 day" to exponential rate per day
    lam = -math.log(1 - p_per_day)  # per day
    # Sample waiting time in days
    u = random.random()
    t_days = -math.log(u) / lam
    return start_timestamp + t_days*60*60*24

class CPU:

    def __init__(self, cpu_config:dict,  dt:float|None=None):
        
        self.cpu_id = int(cpu_config['cpu_id'])
        
        # Time variables
        self.dt = dt
        self.current_timestamp = 0
        self.last_step_timestamp = time.time()

        # Internal physical variables
        self.idle_power_watts  = float(cpu_config['idle_power_watts'])
        self.max_power_watts = float(cpu_config['max_power_watts'])
        self.thermal_capacitance = float(cpu_config['thermal_capacitance'])
        self.thermal_resistance_fan_on = float(cpu_config['thermal_resistance_fan_on'])
        self.thermal_resistance_fan_off = float(cpu_config['thermal_resistance_fan_off'])
        self.cpu_temperature_sensor_noise = float(cpu_config['cpu_temperature_sensor_noise']) # Noise level of the temperature measurments
        self.min_task_cpu_load_percent = float(cpu_config['min_task_cpu_load_percent']) # Minimum CPU load for a task (0–1)
        
        # Random CPU load variations 
        self.cpu_load_percentage_variation = None          # Maximum random variation applied to CPU load
        self.cpu_load_variation_duration_seconds = 0.0     # Duration of the ongoing random CPU load variation
        self.elapsed_seconds_since_variation_start = 0.0   # Time elapsed since the variation started

        # Current task variables
        self.task_target_cpu_load = None
        self.elapsed_seconds_since_task_start = 0.0
        self.task_duration_seconds = 0
        self.no_task_probability = 0.08                      # Probability of not getting any task
        self.min_task_durantion_seconds = 5
        self.max_task_duration_seconds  = 60*60*1

        # Fan variables
        self.fan_speed_level = 1.0 # Number between 0 and 1 (0% - 100%)

        # Ambient and external variables
        self.ambient_temperature_C = 25.0

        # CPU true state (physical values)
        self.cpu_utilization_percent = 0
        self.cpu_power_watts = 0
        self.cpu_temperature_C = 0                # CPU physical temperature
        self.cpu_temperature_measurement_C = 0    # Measure CPU temperature value
 
        # Simulation metrics
        self.step_count = 0
        self.task_count = 0

        # Throttling settings / state
        self.cpu_throttling_temperature = 95
        self.cpu_is_throttling = False
        self.cpu_has_throttled = False

        # Failure simulation variables (per time step)
        self.cpu_failure_probability_per_day = 0.0002                      # Probability of losing the CPU due to catastrophic failure in 24 hours
        self.fan_failure_probability_per_day = 0.005                       # Probability of cpu fan failure in 24 hours
        self.cpu_temperature_sensor_failure_probability_per_day = 0.001    # Probability of CPU temperature failure in 24 hours
        self.connection_loss_probability_per_day = 0.003                   # Probability of losing the connection to the CPU
        self.cpu_failure_temperature = 115.0                               # CPU suffers a catastrophic failure above this temperature

        # Current failure state
        self.cpu_failure = False
        self.cpu_fan_failure = False
        self.cpu_temperature_sensor_failure = False
        self.connection_lost = False
        
        # Internal variables indicating the next simulated failures
        self._next_cpu_failure_timestamp = sample_next_timestamp(self.current_timestamp, self.cpu_failure_probability_per_day)
        self._next_fan_failure_timestamp = sample_next_timestamp(self.current_timestamp, self.fan_failure_probability_per_day)
        self._next_cpu_temperature_sensor_failure_timestamp = sample_next_timestamp(self.current_timestamp, self.cpu_temperature_sensor_failure_probability_per_day)
        self._next_connection_loss_timestamp = sample_next_timestamp(self.current_timestamp, self.connection_loss_probability_per_day )

        # Inicialization of some variables
        self.cpu_temperature_C = self.ambient_temperature_C
        self.thermal_resitance = self.thermal_resistance_fan_on
        self.cpu_temperature_measurement_C = self.cpu_temperature_C

    def compute_time_step_dt(self) -> float:
        if self.dt is None:
            current_timestamp = time.time()
            dt = current_timestamp -  self.last_step_timestamp
            self.last_step_timestamp = current_timestamp
        else:
            dt = self.dt
        self.elapsed_seconds_since_task_start += dt
        dt = max(dt, 0.00000001) # Avoid dt = 0 on the first simulation step
        return dt

    def assign_new_task(self) -> None:
        """
        Generate and assign a new task to the CPU
        """
        self.elapsed_seconds_since_task_start = 0
        self.task_target_cpu_load = self.min_task_cpu_load_percent + ((1.0-self.min_task_cpu_load_percent)*random.random())
        self.task_target_cpu_load = min(1.0, self.task_target_cpu_load)
        self.task_duration_seconds = round(self.min_task_durantion_seconds  + random.random()*self.max_task_duration_seconds)      
        self.task_count += 1
        return
    
    def update_cpu_utilization(self, dt) -> None:
        """
        Update the CPU utilization percentage toward the target CPU load.
        """

        #  Generate new random cpu load variation if needed
        if self.elapsed_seconds_since_variation_start >= self.cpu_load_variation_duration_seconds:
            self.elapsed_seconds_since_variation_start = 0.0
            self.cpu_load_percentage_variation =  0.22 * (random.random()*2 - 1)
            self.cpu_load_variation_duration_seconds = random.random()*8.0

        self.elapsed_seconds_since_variation_start += dt
        current_cpu_load_target = min(1.0, self.task_target_cpu_load + self.cpu_load_percentage_variation)

        # Check if the CPU needs to be throttled
        if self.cpu_temperature_C >= self.cpu_throttling_temperature:
            self.cpu_utilization_percent -= 0.001
            self.cpu_utilization_percent = max(self.min_task_cpu_load_percent, self.cpu_utilization_percent)
            self.cpu_is_throttling = True
            self.cpu_has_throttled = True
        
        # If not adjust gradually the cpu utlization percent to the mean_cpu_load of the current task
        else:
            self.cpu_is_throttling = False
            if self.cpu_utilization_percent <= current_cpu_load_target:
                self.cpu_utilization_percent += 0.01
                self.cpu_utilization_percent = min(1.0, self.cpu_utilization_percent)
            else:
                self.cpu_utilization_percent -= 0.01
                self.cpu_utilization_percent  = max(0.0, self.cpu_utilization_percent)
        return
    
    def update_cpu_power_draw(self) -> float:
        """
        The CPU power draw is modeled as a linear function of CPU utilization.
        """
        self.cpu_power_watts = self.idle_power_watts + (self.max_power_watts - self.idle_power_watts)*self.cpu_utilization_percent
        return
    
    def evaluate_failure_conditions(self):
        """
        Evaluate and update the failure state variables.
        """
        if self.current_timestamp >= self._next_cpu_failure_timestamp:
            self.cpu_failure = True
        
        if self.current_timestamp >= self._next_fan_failure_timestamp:
            self.cpu_fan_failure = True

        if self.current_timestamp >= self._next_cpu_temperature_sensor_failure_timestamp:
            self.cpu_temperature_sensor_failure = True

        if self.current_timestamp >= self._next_connection_loss_timestamp:
            self.connection_lost = True
    
    def update(self) -> None:
        """
        Update the simulation state. If no dt is given the simulation will be in real time.
        (dt is compute with the time passed since last step)
        """

        # If no time step is provided use the time passed since last step (real time simulation)
        dt = self.compute_time_step_dt()
        self.current_timestamp += dt

        # Check if a failure has ocurred
        self.evaluate_failure_conditions()

        # Check if cpu fan has failed, if so simulate the failure
        if self.cpu_fan_failure:
            self.thermal_resitance = self.thermal_resistance_fan_off

        # If a CPU failure has occurred the telemetry values will not be updated and no new task will be assigned
        if not self.cpu_failure:

            if self.elapsed_seconds_since_task_start >= self.task_duration_seconds:
                self.assign_new_task()
            
            self.update_cpu_utilization(dt=dt)
            self.update_cpu_power_draw()

            # Computation of the change in temperature
            a = dt / self.thermal_capacitance
            b = a / self.thermal_resitance
            self.cpu_temperature_C += (a*self.cpu_power_watts) - b*(self.cpu_temperature_C - self.ambient_temperature_C)

            # Add noise to simulate a real measurement
            self.cpu_temperature_measurement_C = self.cpu_temperature_C + (2*random.random()-1)*self.cpu_temperature_sensor_noise

            # if the temperature sensor has failed, add strong sensor noise
            if self.cpu_temperature_sensor_failure:
                self.cpu_temperature_measurement_C += (2*random.random()-1)*40.0
            
            if self.cpu_temperature_C > self.cpu_failure_temperature:
                self.cpu_failure = True

        self.step_count += 1
        return
    
    def get_telemetry(self) -> dict:
        """
        Return the measurements of the sensors and cpu state
        """

        cpu_temperature = None
        cpu_power = None
        cpu_utilization_percent = None
        
        if not self.connection_lost:
            cpu_temperature = round(self.cpu_temperature_C,2)
            cpu_power = round(self.cpu_power_watts,1)
            cpu_utilization_percent = round(self.cpu_utilization_percent,3)

            # Simulate sensor failure by adding strong noise to the measurement
            if self.cpu_temperature_sensor_failure:
                cpu_temperature += (2*random.random() - 1)*35.0
        
        return {
            "temperature":cpu_temperature,
            "power":cpu_power,
            "utilization":cpu_utilization_percent,
        }


        

        
    








        