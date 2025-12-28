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

        # Current task variables
        self.task_target_cpu_load = None
        self.task_start_time = None
        self.task_duration_seconds = 0
        self.no_task_probability = 0.08            # Probability of not getting any task
        self.min_task_durantion_seconds = 60*60
        self.max_task_duration_seconds  = 60*60*12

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
        
        # Inicialization of some variables
        self.cpu_temperature_C = self.ambient_temperature_C
        self.thermal_resitance = self.thermal_resistance_fan_on

    def assign_new_task(self) -> None:
        """
        Generate and assign a new task to the CPU
        """
        self.task_target_cpu_load = self.min_task_cpu_load_percent + ((1.0-self.min_task_cpu_load_percent)*random.random())
        self.task_target_cpu_load = min(1.0, self.task_target_cpu_load)
        self.task_duration_seconds = round(self.min_task_durantion_seconds  + random.random()*self.max_task_duration_seconds)      
        self.task_count += 1
        return
    
    def update_cpu_utilization(self) -> None:
        """
        Update the CPU utilization percentage toward the target CPU load.
        """
        self.cpu_utilization_percent = self.task_target_cpu_load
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


        

        
    








        