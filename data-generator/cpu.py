import time
import random
import collections
import statistics


class CPU:

    def __init__(self, dt:float|None=None):
        
        self.cpu_id = None
    
        # Time variables
        self.dt = dt
        self.elapsed_seconds_since_task_start = 0.0

        # Internal physical variables
        self.idle_power_watts  = 15
        self.max_power_watts = 75
        self.thermal_capacitance = 200
        self.thermal_resistance_fan_on = 0.5   
        self.thermal_resistance_fan_off = 3
        self.cpu_temperature_sensor_noise =  0.3   # Noise level of the temperature measurments
        self.min_task_cpu_load_percent = 0.05      # Minimum CPU load for a task (0–1)
        
        # Random CPU load variations
        self.cpu_load_percentage_variation = None          # Maximum random variation applied to CPU load
        self.cpu_load_variation_duration_seconds = 0.0     # Duration of the ongoing random CPU load variation
        self.elapsed_seconds_since_variation_start = 0.0   # Time elapsed since the variation started

        
        # Current task variables
        self.task_target_cpu_load = None
        self.task_start_time = None
        self.task_duration_seconds = 0
        self.no_task_probability = 0.08            # Probability of not getting any task
        self.min_task_durantion_seconds = 5
        self.max_task_duration_seconds  = 60*60*1

        # Fan variables
        self.fan_speed_level = 1.0 # Number between 0 and 1 (0% - 100%)

        # Ambient and external variables
        self.ambient_temperature_C = 25.0

        # CPU true state (physical values)
        self.cpu_utilization_percent = 0
        self.cpu_power_watts = 0
        self.cpu_temperature_C = 0

        # Simulation metrics
        self.step_count = 0
        self.task_count = 0

        # Throttling settings / state
        self.cpu_throttling_temperature = 95
        self.cpu_is_throttling = False
        self.cpu_has_throttled = False
        
        # Inicialization of some variables
        self.cpu_temperature_C = self.ambient_temperature_C
        self.thermal_resitance = self.thermal_resistance_fan_on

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
    
    def update_cpu_utilization(self) -> None:
        """
        Update the CPU utilization percentage toward the target CPU load.
        """

        #  Generate new random cpu load variation if needed
        if self.elapsed_seconds_since_variation_start >= self.cpu_load_variation_duration_seconds:
            self.elapsed_seconds_since_variation_start = 0.0
            self.cpu_load_percentage_variation =  0.6 * (random.random()*2 - 1)
            self.cpu_load_variation_duration_seconds = random.random()*5.0

        self.elapsed_seconds_since_variation_start += self.dt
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
    
    def update(self) -> None:
        """
        Update the simulation state. If no dt is given the simulation will be in real time.
        (dt is compute with the time passed since last step)
        """

        if self.elapsed_seconds_since_task_start >= self.task_duration_seconds:
            self.assign_new_task()

        self.update_cpu_utilization()
        self.update_cpu_power_draw()

        # Computation of the change in temperature
        a = self.dt / self.thermal_capacitance
        b = a / self.thermal_resitance
        self.cpu_temperature_C += (a*self.cpu_power_watts) - b*(self.cpu_temperature_C - self.ambient_temperature_C)

        # Update state counters
        self.elapsed_seconds_since_task_start += self.dt
        self.step_count += 1
        return
    
    def get_telemetry(self) -> dict:
        """
        Return the measurements of the sensors and cpu state
        """
        cpu_temperature = round(self.cpu_temperature_C,2)
        cpu_power = round(self.cpu_power_watts,1)
        cpu_utilization_percent = round(self.cpu_utilization_percent,3)
        return {
            "temperature":cpu_temperature,
            "power":cpu_power,
            "utilization":cpu_utilization_percent,
        }


        

        
    








        