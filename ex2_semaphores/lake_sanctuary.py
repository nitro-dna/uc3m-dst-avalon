from threading import Semaphore


# MONITOR: LAKE
class Lake:
    def __init__(self, max_scales):
        self.max_scales = max_scales
        self.scales = 0

        # Semaphores (ONLY threading.Semaphore)
        self.mutex = Semaphore(1)             # Mutual exclusion for self.scales and prints
        self.empty_slots = Semaphore(max_scales)  # Free slots available in the lake
        self.available_scales = Semaphore(0)      # Scales currently ready to be collected

    def put_scale(self, dragon_name):
        """Dragon waits until there is room in the lake, then deposits 1 scale."""
        self.mutex.acquire()
        print(f"Dragon {dragon_name} wants to leave scale in the lake")
        self.mutex.release()

        # Wait for a free slot BEFORE acquiring mutex (prevents deadlock)
        self.empty_slots.acquire()

        self.mutex.acquire()
        self.scales += 1
        print(f"Dragon {dragon_name} leaves a scale in lake. Scales in the lake: {self.scales}")
        self.mutex.release()

        # Notify Fairy Queens that a new scale is available
        self.available_scales.release()

    def take_scale(self, fairy_name):
        """Fairy Queen waits until at least 1 scale is in the lake, then takes 1."""
        self.mutex.acquire()
        print(f"{fairy_name} wants scale")
        self.mutex.release()

        # Wait for an available scale BEFORE acquiring mutex (prevents deadlock)
        self.available_scales.acquire()

        self.mutex.acquire()
        self.scales -= 1
        print(
            f"Fairy Queen {fairy_name} collects scale from the lake. "
            f"Scales in the lake: {self.scales}"
        )
        self.mutex.release()

        # Notify Dragons that a slot in the lake is now free
        self.empty_slots.release()


# MONITOR: SANCTUARY (Lady of the Lake)
# Coordinates Nimue, the reusable 3-Fairy-Queen barrier, and Sorceress requests
class Sanctuary:
    NUM_FAIRIES = 3
    SCALES_PER_DELIVERY = 6

    def __init__(self, initial_scales):
        # Shared state protected by self.mutex
        self.scales = initial_scales
        self.fairies_arrived = 0
        self.fairies_exited = 0
        self.waiting_sorceresses = 0
        self.unattended_requests = 0
        self.closed = False

        # Semaphores (ONLY threading.Semaphore)
        self.mutex = Semaphore(1)                 # Mutual exclusion for shared state
        self.nimue_wake = Semaphore(0)            # Wakes Nimue from meditation
        self.fairy_gate = Semaphore(self.NUM_FAIRIES)  # Reusable barrier entry (max 3 per round)
        self.fairy_release = Semaphore(0)         # Releases the 3 queens once Nimue accepts 6 scales
        self.sorceress_sem = Semaphore(0)         # Blocks sorceresses waiting for a scale

    def fairy_deliver(self, fairy_name):
        """
        Each queen arrives after collecting 2 scales. The 3rd queen wakes Nimue.
        All 3 wait until Nimue accepts their 6 scales, and the last one to leave
        reopens fairy_gate for the next delivery round.
        """
        # Phase 1: enter current delivery round (blocks fast queens from overtaking next round)
        self.fairy_gate.acquire()

        self.mutex.acquire()
        self.fairies_arrived += 1
        print(f"{fairy_name} waits for the other fairies")
        if self.fairies_arrived == self.NUM_FAIRIES:
            print(
                "All the fairies are here. Each has collected 2 scales. "
                "They deliver them to the Lady of the Lake"
            )
            self.nimue_wake.release()
        self.mutex.release()

        # Phase 2: wait until Nimue receives the batch of 6 scales
        self.fairy_release.acquire()

        # Phase 3: last queen out reopens the entry gate for the next round
        self.mutex.acquire()
        print(f"{fairy_name} has delivered her scales to the Lady of the Lake")
        self.fairies_exited += 1
        if self.fairies_exited == self.NUM_FAIRIES:
            self.fairies_exited = 0
            for _ in range(self.NUM_FAIRIES):
                self.fairy_gate.release()
        self.mutex.release()

    def sorceress_ask_scale(self, sorceress_name):
        """Sorceress requests 1 scale from Nimue and waits until Nimue grants it."""
        self.mutex.acquire()
        self.waiting_sorceresses += 1
        self.unattended_requests += 1
        print(f"{sorceress_name} asks the Lady of the Lake for scale")
        self.nimue_wake.release()
        self.mutex.release()

        # Wait outside mutex until Nimue hands over 1 scale
        self.sorceress_sem.acquire()

        self.mutex.acquire()
        print(f"{sorceress_name} has received scale")
        self.mutex.release()

    def nimue_step(self):
        """
        Single meditation/service cycle for Nimue.
        Returns True to keep running, or False once closed with no pending work.
        IMPORTANT: Nimue is the ONLY thread allowed to use timeout.
        """
        # Meditate until woken by 3 fairies, a sorceress request, shutdown, or 0.5 s timeout
        self.nimue_wake.acquire(timeout=0.5)

        self.mutex.acquire()

        # 1. Receive 6 scales if all 3 Fairy Queens arrived together
        if self.fairies_arrived == self.NUM_FAIRIES:
            self.scales += self.SCALES_PER_DELIVERY
            self.fairies_arrived = 0
            print(
                f"The fairies have delivered {self.SCALES_PER_DELIVERY} scales. "
                f"The Lady of the Lake now has {self.scales} scales"
            )
            for _ in range(self.NUM_FAIRIES):
                self.fairy_release.release()

        # 2. Attend waiting sorceresses or log if Nimue has no scales yet
        if self.waiting_sorceresses > 0:
            if self.scales > 0:
                given = min(self.waiting_sorceresses, self.scales)
                self.scales -= given
                self.waiting_sorceresses -= given
                self.unattended_requests = 0
                word = "scale" if given == 1 else "scales"
                print(f"The Lady of the Lake gave {given} {word}. Remaining: {self.scales}")
                for _ in range(given):
                    self.sorceress_sem.release()
            elif self.unattended_requests > 0:
                for _ in range(self.unattended_requests):
                    print("The Lady of the Lake has no scales to give")
                self.unattended_requests = 0

        # 3. Terminate cleanly once closed and no fairies or sorceresses remain
        done = (
            self.closed
            and self.fairies_arrived == 0
            and self.waiting_sorceresses == 0
        )
        self.mutex.release()
        return not done

    def close_sanctuary(self):
        """Called by main() after all sorceresses and Fairy Queens have joined."""
        self.mutex.acquire()
        self.closed = True
        self.nimue_wake.release()
        self.mutex.release()