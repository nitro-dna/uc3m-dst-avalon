from threading import Semaphore

# MONITOR 1: BOAT (Charon's Ferry)
# Enforces boat_capacity, timed boarding gates sleep happens in avalon.py,
# and full-disembark barriers using ONLY threading.Semaphore.
class Boat:
    def __init__(self, boat_capacity, total_novices):
        self.boat_capacity=boat_capacity
        self.total_novices= total_novices
        self.returned_novices= 0
        #shared boat state all protected by self.mutex
        self.on_board= 0
        self.city_gate_open= False
        self.island_gate_open=False
        # wait counters for sorceresses queued at each dock
        self.city_wait=0
        self.island_wait=0
        #semaphores only threading.Semaphore
        self.mutex=Semaphore(1)  #mutual exclusion for boat state
        self.city_board_sem=Semaphore(0)  #queue for boarding at AnkhMorpork
        self.island_board_sem=Semaphore(0) #queue for boarding at avalon
        self.disembark_island_sem=Semaphore(0) #releases passengers at avalon
        self.disembark_city_sem=Semaphore(0) #releases passengers at AnkhMorpork
        self.boat_empty_sem=Semaphore(0) #signals Charon when on_board==0

    def has_pending_novices(self):
        #Returns True while novices still need to complete the round trip.
        self.mutex.acquire()
        pending = self.returned_novices < self.total_novices
        self.mutex.release()
        return pending

    # Charon methods
    def open_city_gate(self):
        #Opens the boarding gate at Ankh-Morpork and wakes waiting sorceresses.
        self.mutex.acquire()
        self.city_gate_open = True
        print("Charon is at the city dock. I open the boarding gate")
        for _ in range(self.city_wait):
            self.city_board_sem.release()
        self.city_wait = 0
        self.mutex.release()

    def close_city_gate(self):
        #Closes the city boarding gate after the 100 ms boarding window.
        self.mutex.acquire()
        self.city_gate_open = False
        word = "is 1 person" if self.on_board == 1 else f"are {self.on_board} people"
        print(f"charon is at the city dock. There {word} aboard. I close the gate")
        print("charon is at sea. Sailing to the island")
        self.mutex.release()

    def disembark_at_island(self):
        #opens the exit barrier at avalon and waits until every passenger disembarks.
        self.mutex.acquire()
        passengers = self.on_board
        print("Charon is on the island.i let everyone disembark")
        if passengers == 0:
            print("charon is on the island. The boat is empty")
            self.mutex.release()
            return
        print("Charon is on the island.Waiting for everyone to disembark")
        self.mutex.release()

        # Release one permit per passenger aboard then wait for the last one to signal
        for _ in range(passengers):
            self.disembark_island_sem.release()
        self.boat_empty_sem.acquire()

    def open_island_gate(self):
        """Opens the return boarding gate at Avalon and wakes waiting sorceresses."""
        self.mutex.acquire()
        self.island_gate_open = True
        print("Charon is on the island. I open the boarding gate")
        for _ in range(self.island_wait):
            self.island_board_sem.release()
        self.island_wait = 0
        self.mutex.release()

    def close_island_gate(self):
        """Closes the island boarding gate after the 100 ms boarding window."""
        self.mutex.acquire()
        self.island_gate_open = False
        word = "is 1 person" if self.on_board == 1 else f"are {self.on_board} people"
        print(f"Charon is on the island. There {word} aboard. I close the gate")
        print("Charon is at sea. Sailing to the city")
        self.mutex.release()

    def disembark_at_city(self):
        """Opens the exit barrier at Ankh-Morpork and waits until every passenger disembarks."""
        self.mutex.acquire()
        passengers = self.on_board
        remaining = self.total_novices - self.returned_novices - passengers
        print("Charon is at the city dock. I let everyone disembark")
        print(f"Charon is at the city dock. {remaining} novices still need to complete the round trip")
        if passengers == 0:
            print("Charon is at the city dock. The boat is empty")
            self.mutex.release()
            return
        print("Charon is at the city dock. Waiting for everyone to disembark")
        self.mutex.release()

        # Release one permit per passenger aboard, then wait for the last one to signal
        for _ in range(passengers):
            self.disembark_city_sem.release()
        self.boat_empty_sem.acquire()

    #sorceress methods
    def sorceress_board_city(self, name):
        #waits until the city gate is open and there is a free seat then boards.
        self.mutex.acquire()
        while not (self.city_gate_open and self.on_board < self.boat_capacity):
            self.city_wait += 1
            self.mutex.release()
            self.city_board_sem.acquire()
            self.mutex.acquire()

        self.on_board += 1
        print(f"{name} passes through the gate at the city dock")
        print(f"{name} sits on the boat")
        self.mutex.release()

    def sorceress_disembark_island(self, name):
        #waits for charon to arrive at Avalon disembarks and last passenger wakes Charon
        self.disembark_island_sem.acquire()
        self.mutex.acquire()
        self.on_board -= 1
        if self.on_board == 0:
            print(f"{name} is on the Isle of avalon.she is the last to disembark and notifies charon")
            self.boat_empty_sem.release()
        else:
            print(f"{name} gets up and disembarks she is on the Isle of Avalon")
        self.mutex.release()

    def sorceress_board_island(self, name):
        #waits until the island return gate is open and there is a free seat then boards.
        self.mutex.acquire()
        while not (self.island_gate_open and self.on_board < self.boat_capacity):
            self.island_wait+= 1
            self.mutex.release()
            self.island_board_sem.acquire()
            self.mutex.acquire()

        self.on_board +=1
        print(f"{name} passes through the boat gate on the island")
        print(f"{name} sits on the boat on the island")
        self.mutex.release()

    def sorceress_disembark_city(self, name):
        #Waits for charon to return to Ankh Morporkdisembarks and last passenger wakes charon
        self.disembark_city_sem.acquire()
        self.mutex.acquire()
        self.on_board-= 1
        self.returned_novices +=1
        if self.on_board==0:
            print(f"{name} is back home. She is the last to disembark and notifies Charon")
            self.boat_empty_sem.release()
        else:
            print(f"{name} gets up and disembarks. She is back home")
        self.mutex.release()

# MONITOR 2: ISLAND enforces max_dragons_in_island and the dynamic max_sorceresses_on_island
# cap using ONLY threading.Semaphore.
class Island:
    def __init__(self, max_dragons, max_sorceresses):
        self.max_dragons = max_dragons
        self.max_sorceresses = max_sorceresses

        # shared state counters all protected by self.mutex
        self.dragons_on_island = 0
        self.waiting_dragons = 0        # Dragons that reserved a slot and wait to enter
        self.sorceresses_on_island = 0  # includes sorceresses with reserved spots
        self.waiting_sorceresses = 0
        # wait counters tracking how many threads are sleeping on each semaphore
        self.d_reserve_wait = 0
        self.d_enter_wait = 0
        self.s_wait = 0
        # semaphores only threading.Semaphore
        self.mutex = Semaphore(1)           # mutual exclusion for shared variables
        self.d_reserve_sem = Semaphore(0)   # queue for dragons waiting for a slot
        self.d_enter_sem = Semaphore(0)     # queue for reserved dragons waiting to enter
        self.s_sem = Semaphore(0)           # queue for sorceresses waiting to reserve

    def _max_sorceresses_for(self, num_dragons):
        #0 or 1 dragon->max_sorceresses, 2 dragons-> max_sorceresses // 2, 3+ dragons-> max_sorceresses // 4
        if num_dragons<=1:
            return self.max_sorceresses
        if num_dragons ==2:
            return self.max_sorceresses//2
        return self.max_sorceresses//4

    def _state_tuple(self):
        #returns:max_sorceresses, waiting_sorceresses, sorceresses_on, waiting_dragons, dragons_on.
        current_max = self._max_sorceresses_for(
            self.dragons_on_island + self.waiting_dragons
        )
        return (
            current_max,
            self.waiting_sorceresses,
            self.sorceresses_on_island,
            self.waiting_dragons,
            self.dragons_on_island,
        )

    def _wake_waiting_threads(self):
        #wakes all threads currently queued on the Island's wait semaphores, must be called while holding self.mutex.
        for _ in range(self.d_enter_wait):
            self.d_enter_sem.release()
        self.d_enter_wait = 0

        for _ in range(self.d_reserve_wait):
            self.d_reserve_sem.release()
        self.d_reserve_wait = 0

        for _ in range(self.s_wait):
            self.s_sem.release()
        self.s_wait = 0

    def dragon_reserve(self, name):
        """
        Step 2 of Dragon lifecycle: express wish to enter Avalon.
        Waits until (dragons_on_island + waiting_dragons < max_dragons),
        then reserves a dragon slot (which immediately lowers the sorceress cap).
        """
        self.mutex.acquire()
        print(f"Dragon {name} wants to reserve a place: {self._state_tuple()}")

        while self.dragons_on_island + self.waiting_dragons >= self.max_dragons:
            self.d_reserve_wait += 1
            self.mutex.release()
            self.d_reserve_sem.acquire()
            self.mutex.acquire()

        self.waiting_dragons += 1
        print(f"Dragon {name} reserves a place to enter the island. {self._state_tuple()}")
        self.mutex.release()

    def dragon_enter(self, name):
        """
        Step 3 of Dragon lifecycle: actually step onto Avalon once the number
        of sorceresses is <= allowed_sorceresses(dragons_on_island + 1).
        """
        self.mutex.acquire()
        while self.sorceresses_on_island > self._max_sorceresses_for(self.dragons_on_island + 1):
            print(f"Dragon {name} cannot enter yet. Waiting ****** {self._state_tuple()}")
            self.d_enter_wait += 1
            self.mutex.release()
            self.d_enter_sem.acquire()
            self.mutex.acquire()

        self.waiting_dragons -= 1
        self.dragons_on_island += 1
        print(f"Dragon {name} is on the island. {self._state_tuple()}")
        self.mutex.release()

    def dragon_leave(self, name):
        """
        Step 7 of Dragon lifecycle: leave Avalon and wake waiting dragons & sorceresses.
        """
        self.mutex.acquire()
        self.dragons_on_island -= 1
        print(f"Dragon {name} leaves the island. {self._state_tuple()}")
        self._wake_waiting_threads()
        self.mutex.release()

    def sorceress_reserve(self, name):
        """
        Sorceress reserves an island spot at the city dock BEFORE boarding Charon's boat.
        Waits while sorceresses_on_island >= allowed_sorceresses(dragons_on + waiting_dragons).
        """
        self.mutex.acquire()
        self.waiting_sorceresses += 1

        while self.sorceresses_on_island >= self._max_sorceresses_for(
            self.dragons_on_island + self.waiting_dragons
        ):
            self.s_wait += 1
            self.mutex.release()
            self.s_sem.acquire()
            self.mutex.acquire()

        self.waiting_sorceresses -= 1
        self.sorceresses_on_island += 1
        print(f"{name} reserves a place on the island: {self._state_tuple()}")
        self.mutex.release()

    def sorceress_leave(self, name):
        #sorceress frees her island spot once aboard the return boat to Ankh-Morpork and wakes waiting dragons and sorceresses.
        self.mutex.acquire()
        self.sorceresses_on_island -= 1
        print(f"{name} leaves the island: {self._state_tuple()}")
        self._wake_waiting_threads()
        self.mutex.release()
