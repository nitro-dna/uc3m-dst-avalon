import argparse
import math
import random
from threading import Thread
from time import sleep

from transport_island import Boat, Island 
from lake_sanctuary import Lake, Sanctuary

DRAGON_NAMES = [
    "Drogon", "Fujur", "Saphira", "Toothless", "Temerario", "Rhaegal", "Viserion"
    ]
FAIRY_NAMES = ["Titania", "Morgana", "Mab"]

def compute_work(total_novices, total_dragons):
    """alculates how many times each dragon enters Avalon and how many scales
    (in groups of 2 per delivery) each of the 3 Fairy Queens must collect.

    Using lcm(total_dragons, 6) guarantees:
      1. total_scales >= total_novices (enough scales for every novice).
      2. total_scales is divisible by 6 (3 fairies x 2 scales per delivery).
      3. total_scales is divisible by total_dragons, so dragons drop the exact
         number of scales that fairies collect (zero leftover scales that could
         deadlock on a small lake). """
    step = math.lcm(total_dragons, 6)
    total_scales = max(step, math.ceil(total_novices/step)*step)
    dragon_visits = total_scales // total_dragons
    fairy_deliveries = total_scales // 6
    scales_per_fairy = fairy_deliveries *2
    return dragon_visits, scales_per_fairy, fairy_deliveries

#THREAD CLASSES (Monitor Pattern: no locks, conditions, or semaphores)

class Dragon(Thread):
    def __init__ (self, name, visits, island, lake):
        super().__init__(name=name)
        self.visits = visits
        self.island = island
        self.lake = lake
    def run(self):
        for _ in range(self.visits):
            #1. fly arround for a random amound of time (<1s)
            sleep(random.random())
            #2. Express the wish to enter island(reserves dragon slot)
            self.island.dragon_reserve(self.name)
            #3. Enter once sorceresses permitted max for (dragons +1)
            self.island.dragon_enter(self.name)
            #4. Rest on the island (< 200ms)
            sleep(random.random()*0.2)
            #5. Leave one scale in the lake (waits if lake is full)
            self.lake.put_scale(self.name)
            #6. Stay on the island (< 200ms)
            sleep(random.random()*0.2)
            #7. Leave island and wake waiting threads
            self.island.dragon_leave(self.name)

class FairyQueen(Thread):
    def __init__(self,name, deliveries, lake, sanctuary):
        super().__init__(name = name)
        self.deliveries = deliveries
        self.lake = lake
        self.sanctuary = sanctuary
    def run(self):
        for _ in range (self.deliveries):
            #collect 2 scale from the lake
            self.lake.take_scale(self.name)
            self.lake.take_scale(self.name)

            #Wait for the other 2 queens and deliver all 6 scales to Nimue

            self.sanctuary.fairy_deliver(self.name)
        print(f"{self.name} ends her shift")
class Nimue(Thread):
    def __init__(self, sanctuary):
        super().__init__(name = "Nimue")
        self.sanctuary = sanctuary
    def run(self):
        # Meditates and attends either all 3 Fairy Queens or waiting sorceresses.
        # Only Nimue is allowed to use timeout inside the monitor.
        while self.sanctuary.nimue_step():
            pass
        print("The Lady of the Lake ends her shift")
class Charon(Thread):
    def __init__(self, boat):
        super().__init__(name = "Charon")
        self.boat = boat
    def run (self):
        #Keep sailing round trips until every novice has returned safely
        while self.boat.has_pending_novices():
            #Ankh Morpork dock 
            self.boat.open_city_gate() # 1. Open boarding gate
            sleep(0.1) # 2. Wait 100ms outside monitor
            self.boat.close_city_gate #3. Close gate 
            sleep(0.2) # 4. Sail to Avalon (200ms)

            #Isle of Avalon
            self.boat.disembark_at_island() # 5-6. Disembark & wait until empty
            self.boat.open_island_gate() # 6. Open return boarding gate
            sleep(0.1) # 7. Wait 100 ms outside monitor
            self.boat.close_island_gate() #8. Close gate
            sleep(0.2) #9. Sail to Ankh Morpork

            #Return to Ankh Morpork
            self.boat.disembark_at_city() # 10-11. Disembark & wait until empty
        print("Charon has finished his shift. The island falls asleep") 

class Sorceress(Thread):
    def __init__(self, name, boat, island, sanctuary):
        super().__init__(name=name)
        self.boat = boat
        self.island = island
        self.sanctuary = sanctuary

    def run(self):
        self.boat.sorceress_board_city(self.name)
        self.boat.sorceress_disembark_island(self.name)
        self.island.sorceress_enter(self.name)
        sleep(random.random() * 0.2)           # < 200 ms on the island[cite: 157]
        self.sanctuary.ask_scale(self.name)    # Ask Nimue for a scale[cite: 157]
        sleep(random.random() * 0.1)           # < 100 ms on the island[cite: 157]
        self.boat.sorceress_board_island(self.name)
        self.island.sorceress_leave(self.name)
        self.boat.sorceress_disembark_city(self.name)