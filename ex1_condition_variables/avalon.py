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
    """Calculates how many times each dragon enters Avalon and how many scales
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
            self.boat.close_city_gate() #3. Close gate 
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
    def __init__(self, idx, island, boat, sanctuary):
        super().__init__(name=f"Sorceress {idx}")
        self.island = island
        self.boat = boat
        self.sanctuary = sanctuary
    def run(self):
        print(f"{self.name} is at the city dock")
        # Reserve an island spot BEFORE boarding to avoid full-boat/full-island deadlock
        self.island.sorceress_reserve(self.name)
        # Outbound trip to Avalon
        self.boat.sorceress_board_city(self.name)
        self.boat.sorceress_disembark_island(self.name)
        # Initiation ritual on Avalon
        sleep(random.random() * 0.2) # Spend < 200 ms on island
        self.sanctuary.sorceress_ask_scale(self.name)  # Ask Nimue for a dragon scale
        sleep(random.random() * 0.1) # Spend < 100 ms on island
        # Return trip to Ankh-Morpork (release island spot once aboard the boat)
        self.boat.sorceress_board_island(self.name)
        self.island.sorceress_leave(self.name)
        self.boat.sorceress_disembark_city(self.name)

#CLI PARSING & MAIN ORCHESTRATION
def parse_args():
    parser = argparse.ArgumentParser(description="Graded Lab: Isle of Avalon")
    parser.add_argument("-d",  type=int, required=True, help="Total number of dragons")
    parser.add_argument("-mD", type=int, required=True, help="Max dragons on the island")
    parser.add_argument("-n",  type=int, required=True, help="Total number of novices")
    parser.add_argument("-mN", type=int, required=True, help="Max sorceresses on the island")
    parser.add_argument("-e",  type=int, required=True, help="Initial scales held by Nimue")
    parser.add_argument("-mE", type=int, required=True, help="Max scales in the lake")
    parser.add_argument("-b",  type=int, required=True, help="Charon boat capacity")
    args = parser.parse_args()

    # Basic input validation
    if args.d <= 0 or args.mD <= 0 or args.n <= 0 or args.mN <= 0 or args.mE <= 0 or args.b <= 0:
        parser.error("Parameters -d, -mD, -n, -mN, -mE, and -b must be positive integers.")
    if args.e < 0:
        parser.error("Parameter -e (initial_scales) cannot be negative.")
    return args
def main():
    args = parse_args()
    dragon_visits, scales_per_fairy, fairy_deliveries = compute_work(args.n, args.d)

    print("Graded Lab: Isle of Avalon")
    print("Parameters:")
    print(f"Maximum number of people aboard Charon's boat = {args.b}")
    print(f"Maximum number of sorceresses on the island = {args.mN}")
    print(f"Total number of sorceresses = {args.n}")
    print(f"Maximum number of dragons on the island = {args.mD}")
    print(f"Total number of dragons = {args.d}")
    print(f"Maximum number of scales in the lake = {args.mE}")
    print(f"Initial scales held by the Lady of the Lake = {args.e}")
    print(f"Each dragon will enter the island {dragon_visits} times")
    print(f"Each Fairy Queen will collect {scales_per_fairy} scales")

    # 1. Instantiate the 4 monitors
    island = Island(max_dragons=args.mD, max_sorceresses=args.mN)
    lake = Lake(max_scales=args.mE)
    sanctuary = Sanctuary(initial_scales=args.e)
    boat = Boat(boat_capacity=args.b, total_novices=args.n)

    # 2. Instantiate all threads
    nimue = Nimue(sanctuary)
    charon = Charon(boat)

    dragons = [
        Dragon(
            DRAGON_NAMES[i] if i < len(DRAGON_NAMES) else f"Dragon {i}",
            dragon_visits, island, lake
        )
        for i in range(args.d)
    ]
    fairies = [
        FairyQueen(name, fairy_deliveries, lake, sanctuary)
        for name in FAIRY_NAMES
    ]
    sorceresses = [
        Sorceress(i, island, boat, sanctuary)
        for i in range(args.n)
    ]

    # 3. Start all threads
    nimue.start()
    charon.start()
    for fairy in fairies:
        fairy.start()
    for dragon in dragons:
        dragon.start()
    for sorceress in sorceresses:
        sorceress.start()

    # 4. Join all workers and Charon BEFORE closing the sanctuary for Nimue
    for sorceress in sorceresses:
        sorceress.join()
    charon.join()
    for dragon in dragons:
        dragon.join()
    for fairy in fairies:
        fairy.join()

    # 5. Terminate Nimue cleanly once no sorceress or fairy needs her anymore
    sanctuary.close_sanctuary()
    nimue.join()
    print("End of the graded lab")


if __name__ == "__main__":
    main()

    



