from threading import Condition


class Boat:
    """Monitor for Charon's boat using only Condition Variables."""

    def __init__(self, boat_capacity, total_novices):
        self.cond = Condition()
        self.boat_capacity = boat_capacity
        self.total_novices = total_novices

        self.passengers = 0
        self.returned_novices = 0
        # States: IDLE, BOARDING_CITY, SAILING_TO_ISLAND, DISEMBARKING_ISLAND,
        #         BOARDING_ISLAND, SAILING_TO_CITY, DISEMBARKING_CITY
        self.state = "IDLE"

    # --- Methods called by Charon ---
    def has_pending_novices(self):
        with self.cond:
            return self.returned_novices < self.total_novices

    def open_city_gate(self):
        with self.cond:
            self.state = "BOARDING_CITY"
            print(f"[Charon] Opens city gate (passengers={self.passengers}/{self.boat_capacity})")
            self.cond.notify_all()

    def close_city_gate(self):
        with self.cond:
            self.state = "SAILING_TO_ISLAND"
            print(f"[Charon] Closes city gate and sails to Avalon (passengers={self.passengers}/{self.boat_capacity})")

    def disembark_at_island(self):
        with self.cond:
            self.state = "DISEMBARKING_ISLAND"
            print(f"[Charon] Arrives at Avalon, waiting for {self.passengers} sorceresses to disembark")
            self.cond.notify_all()
            while self.passengers > 0:
                self.cond.wait()

    def open_island_gate(self):
        with self.cond:
            self.state = "BOARDING_ISLAND"
            print(f"[Charon] Opens island return gate (passengers={self.passengers}/{self.boat_capacity})")
            self.cond.notify_all()

    def close_island_gate(self):
        with self.cond:
            self.state = "SAILING_TO_CITY"
            print(f"[Charon] Closes island gate and sails to Ankh-Morpork (passengers={self.passengers}/{self.boat_capacity})")

    def disembark_at_city(self):
        with self.cond:
            self.state = "DISEMBARKING_CITY"
            print(f"[Charon] Arrives at Ankh-Morpork, waiting for {self.passengers} sorceresses to disembark")
            self.cond.notify_all()
            while self.passengers > 0:
                self.cond.wait()

    # --- Methods called by Sorceresses ---
    def sorceress_board_city(self, name):
        with self.cond:
            while self.state != "BOARDING_CITY" or self.passengers >= self.boat_capacity:
                self.cond.wait()
            self.passengers += 1
            print(f"[{name}] Boards boat at Ankh-Morpork ({self.passengers}/{self.boat_capacity})")

    def sorceress_disembark_island(self, name):
        with self.cond:
            while self.state != "DISEMBARKING_ISLAND":
                self.cond.wait()
            self.passengers -= 1
            print(f"[{name}] Disembarks at Avalon dock (left on boat={self.passengers})")
            self.cond.notify_all()

    def sorceress_board_island(self, name):
        with self.cond:
            while self.state != "BOARDING_ISLAND" or self.passengers >= self.boat_capacity:
                self.cond.wait()
            self.passengers += 1
            print(f"[{name}] Boards return boat at Avalon ({self.passengers}/{self.boat_capacity})")

    def sorceress_disembark_city(self, name):
        with self.cond:
            while self.state != "DISEMBARKING_CITY":
                self.cond.wait()
            self.passengers -= 1
            self.returned_novices += 1
            print(f"[{name}] Returns safely to Ankh-Morpork ({self.returned_novices}/{self.total_novices})")
            self.cond.notify_all()


class Island:
    """Monitor for Avalon's dragon capacity and dynamic sorceress limit."""

    def __init__(self, max_dragons, max_sorceresses):
        self.cond = Condition()
        self.max_dragons = max_dragons
        self.max_sorceresses = max_sorceresses

        self.dragons_in = 0
        self.dragons_reserved = 0
        self.sorceresses_in = 0

    def _max_sorceresses_for(self, num_dragons):
        if num_dragons <= 1:
            return self.max_sorceresses
        elif num_dragons == 2:
            return self.max_sorceresses // 2
        else:
            return self.max_sorceresses // 4

    def _effective_sorceress_limit(self):
        return self._max_sorceresses_for(self.dragons_in + self.dragons_reserved)

    # --- Methods called by Dragons ---
    def dragon_reserve(self, name):
        with self.cond:
            while self.dragons_in + self.dragons_reserved >= self.max_dragons:
                self.cond.wait()
            self.dragons_reserved += 1
            print(
                f"[{name}] Expresses wish to enter "
                f"(dragons_in={self.dragons_in}, reserved={self.dragons_reserved}, "
                f"sorceress_limit={self._effective_sorceress_limit()})"
            )
            self.cond.notify_all()

    def dragon_enter(self, name):
        with self.cond:
            while self.sorceresses_in > self._max_sorceresses_for(self.dragons_in + 1):
                self.cond.wait()
            self.dragons_reserved -= 1
            self.dragons_in += 1
            print(
                f"[{name}] Enters Avalon "
                f"(dragons={self.dragons_in}/{self.max_dragons}, sorceresses={self.sorceresses_in})"
            )
            self.cond.notify_all()

    def dragon_leave(self, name):
        with self.cond:
            self.dragons_in -= 1
            print(
                f"[{name}] Leaves Avalon "
                f"(dragons={self.dragons_in}/{self.max_dragons}, sorceresses={self.sorceresses_in})"
            )
            self.cond.notify_all()

    # --- Methods called by Sorceresses ---
    def sorceress_reserve(self, name):
        with self.cond:
            while self.sorceresses_in >= self._effective_sorceress_limit():
                self.cond.wait()
            self.sorceresses_in += 1
            print(
                f"[{name}] Reserves a place on Avalon "
                f"(sorceresses={self.sorceresses_in}/{self._effective_sorceress_limit()}, "
                f"dragons={self.dragons_in})"
            )
            self.cond.notify_all()

    def sorceress_leave(self, name):
        with self.cond:
            self.sorceresses_in -= 1
            print(
                f"[{name}] Leaves Avalon "
                f"(sorceresses={self.sorceresses_in}, dragons={self.dragons_in})"
            )
            self.cond.notify_all()