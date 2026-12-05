# Exercise 1 (Condition Variables ONLY) - Block B: Lake and Sanctuary monitors

from threading import Condition



# MONITOR: LAKE
# Bounded producer consumer buffer between dragons and fairies 
class Lake:
    def __init__(self, max_scales):
        self.max_scales = max_scales
        self.scales = 0
        self.cond = Condition()

    def put_scale(self, dragon_name):
        #Dragon waits until there is room in the lake, then leaves 1 scale.
        with self.cond:
            print(f"Dragon {dragon_name} wants to leave scale in the lake")
            while self.scales >= self.max_scales:
                self.cond.wait()

            self.scales += 1
            print(f"A dragon leaves a scale in lake, scales in the lake: {self.scales}")
            print(f"Dragon {dragon_name} leaves a scale in lake")
            self.cond.notify_all()

    def take_scale(self, fairy_name):
        #Fairy Queen waits until min one scale is in the lake then takes one
        with self.cond:
            print(f"{fairy_name} wants scale")
            while self.scales == 0:
                self.cond.wait()

            self.scales -= 1
            print(
                f"Fairy Queen {fairy_name} collects scale from the lake. "
                f"Scales in the lake: {self.scales}"
            )
            self.cond.notify_all()

# MONITOR: SANCTUARY (Lady of the Lake)
# Coordinates Nimue the 3 Fairy Queens barrier and Sorceress requests.
class Sanctuary:
    NUM_FAIRIES = 3
    SCALES_PER_DELIVERY = 6

    def __init__(self, initial_scales):
        self.scales = initial_scales
        self.cond = Condition()

        # Reusable barrier state for the three fairy queens
        self.fairies_arrived = 0
        self.delivery_round = 0

        # fifo ticket queue for sorceresses requesting a scale
        self.next_ticket = 0
        self.served_ticket = 0
        self.unattended_requests = 0

        # shutdown flag set by main() after all fairies and sorceresses finish
        self.closed = False

    def fairy_deliver(self, fairy_name):
        """
        Each queen arrives after collecting 2 scales. The 3rd queen wakes Nimue.
        All 3 wait until Nimue accepts their 6 scales and advances delivery_round.
        """
        with self.cond:
            my_round = self.delivery_round
            self.fairies_arrived += 1
            print(f"{fairy_name} waits for the other fairies")

            if self.fairies_arrived == self.NUM_FAIRIES:
                print(
                    "All the fairies are here. Each has collected 2 scales. "
                    "They deliver them to the Lady of the Lake"
                )
                self.cond.notify_all()

            while self.delivery_round == my_round:
                self.cond.wait()

            print(f"{fairy_name} has delivered her scales to the Lady of the Lake")

    def sorceress_ask_scale(self, sorceress_name):
        #sorceress requests one scale from Nimue and waits until her ticket is served.
        with self.cond:
            my_ticket = self.next_ticket
            self.next_ticket += 1
            self.unattended_requests += 1
            print(f"{sorceress_name} asks the Lady of the Lake for scale")
            self.cond.notify_all()

            while my_ticket >= self.served_ticket:
                self.cond.wait()

            print(f"{sorceress_name} has received scale")

    def nimue_step(self):
        """
        single meditation/service cycle for Nimue.
        returns true to keep running, or false once closed with no pending work.
        IMPORTANT: Nimue is the only thread allowed to use wait(timeout=...)!!!
        """
        with self.cond:
            # meditate until interrupted by all 3 fairies a sorceress request or shutdown
            while not (
                self.fairies_arrived == self.NUM_FAIRIES
                or self.unattended_requests > 0
                or (self.next_ticket > self.served_ticket and self.scales > 0)
                or self.closed
            ):
                self.cond.wait(timeout=0.5)

            # 1. receive scales if all 3 fairies arrived together
            if self.fairies_arrived == self.NUM_FAIRIES:
                self.scales += self.SCALES_PER_DELIVERY
                self.fairies_arrived = 0
                self.delivery_round += 1
                print(
                    f"the fairies have delivered {self.SCALES_PER_DELIVERY} scales. "
                    f"the lady of the lake now has {self.scales} scales"
                )
                self.cond.notify_all()

            # 2. attend any waiting sorceresses or log if Nimue has no scales yet
            waiting = self.next_ticket - self.served_ticket
            if waiting > 0:
                if self.scales > 0:
                    given = min(waiting, self.scales)
                    self.scales -= given
                    self.served_ticket += given
                    self.unattended_requests = 0
                    word = "scale" if given == 1 else "scales"
                    print(f"The Lady of the Lake gave {given} {word}. Remaining: {self.scales}")
                    self.cond.notify_all()
                elif self.unattended_requests > 0:
                    for _ in range(self.unattended_requests):
                        print("The Lady of the Lake has no scales to give")
                    self.unattended_requests = 0

            # 3. terminate cleanly once closed and no fairies or sorceresses are waiting
            if (
                self.closed
                and self.fairies_arrived == 0
                and self.next_ticket == self.served_ticket
            ):
                return False
            return True

    def close_sanctuary(self):
        """Called by main() after all sorceresses and Fairy Queens have joined."""
        with self.cond:
            self.closed = True
            self.cond.notify_all()