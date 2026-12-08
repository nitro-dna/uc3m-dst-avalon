# uc3m-dst-avalon
# Graded Lab: Isle of Avalon (Threads & Synchronization)

**Course:** Design of Telematic Systems (2nd Year, Bachelor in Robotics Engineering)  
**University:** Universidad Carlos III de Madrid (UC3M)  
**Authors:** `<Student 1 Name (NIA)>`, `<Student 2 Name (NIA)>`

---

## 1. Overview

This repository contains two independent Python implementations of the **Isle of Avalon** concurrency simulation, following the **Monitor Pattern** (all synchronization primitives are encapsulated inside monitor classes; thread classes contain no locks, conditions, or semaphores, and no `sleep()` calls occur inside monitors):

* **Exercise 1 (`ex1_condition_variables/`):** Implemented exclusively using `threading.Condition`.
* **Exercise 2 (`ex2_semaphores/`):** Implemented exclusively using `threading.Semaphore`.

In both exercises, **Nimue** (`nimue_step`) is the only thread that uses a timed wait (`timeout=0.5`) to allow clean shutdown once all novices, dragons, and Fairy Queens have finished.

---

## 2. Project Structure

```text
gradedLab3/
├── README.md
├── ex1_condition_variables/
│   ├── avalon.py               # CLI parsing, thread classes, and main orchestration
│   ├── transport_island.py     # Island and Boat monitors (Condition Variables only)
│   └── lake_sanctuary.py       # Lake and Sanctuary monitors (Condition Variables only)
└── ex2_semaphores/
    ├── avalon.py               # CLI parsing, thread classes, and main orchestration
    ├── transport_island.py     # Island and Boat monitors (Semaphores only)
    └── lake_sanctuary.py       # Lake and Sanctuary monitors (Semaphores only)
```

---

## 3. Requirements

* **Python 3.9 or higher** (uses `math.lcm` from the standard library).
* No external packages or third-party libraries are required.

---

## 4. How to Run

### Exercise 1 — Condition Variables

```bash
cd ex1_condition_variables
python3 avalon.py -b 2 -n 20 -d 6 -mE 20 -mN 5 -mD 3 -e 0
```

### Exercise 2 — Semaphores

```bash
cd ex2_semaphores
python3 avalon.py -b 2 -n 20 -d 6 -mE 20 -mN 5 -mD 3 -e 0
```

To view the built-in help menu for either exercise:

```bash
python3 avalon.py -h
```

---

## 5. Command-Line Parameters

All seven parameters are mandatory:

| Flag | Parameter | Description | Constraint |
| :--- | :--- | :--- | :--- |
| `-d` | `total_dragons` | Total number of dragon threads | Integer $> 0$ |
| `-mD` | `max_dragons_in_island` | Maximum number of dragons allowed on Avalon at once | Integer $> 0$ |
| `-n` | `total_novices` | Total number of novice sorceress threads | Integer $> 0$ |
| `-mN` | `max_sorceresses_on_island` | Base maximum number of sorceresses allowed on Avalon | Integer $> 0$ |
| `-e` | `initial_scales` | Number of dragon scales initially held by Nimue | Integer $\ge 0$ |
| `-mE` | `max_scales_in_lake` | Maximum capacity of dragon scales in the lake | Integer $> 0$ |
| `-b` | `boat_capacity` | Maximum number of sorceresses aboard Charon's boat | Integer $> 0$ |

---

## 6. Additional Test Commands

You can verify deadlock-free execution across edge cases by running these commands inside either `ex1_condition_variables/` or `ex2_semaphores/`:

```bash
# Tiny lake capacity (tests bounded buffer contention)
python3 avalon.py -b 2 -n 12 -d 6 -mE 1 -mN 4 -mD 3 -e 0

# Single-seat boat and tight sorceress cap
python3 avalon.py -b 1 -n 8 -d 5 -mE 2 -mN 2 -mD 3 -e 0

# Surplus initial scales (tests clean shutdown with leftover scales)
python3 avalon.py -b 5 -n 8 -d 6 -mE 2 -mN 8 -mD 3 -e 50
```

---

## 7. Architecture Summary

* **Threads (`avalon.py`):** `Dragon`, `FairyQueen` (Titania, Morgana, Mab), `Nimue`, `Charon`, and `Sorceress`.
* **Monitors:**
  * `Island` (`transport_island.py`): Enforces `max_dragons_in_island` and the dynamic sorceress limit based on the number of dragons on or reserving the island ($M_N$, $\lfloor M_N / 2 \rfloor$, or $\lfloor M_N / 4 \rfloor$).
  * `Boat` (`transport_island.py`): Manages `boat_capacity`, timed boarding gates at Ankh-Morpork and Avalon, and full-disembarkation barriers.
  * `Lake` (`lake_sanctuary.py`): Bounded producer-consumer buffer (`max_scales_in_lake`) between Dragons and Fairy Queens.
  * `Sanctuary` (`lake_sanctuary.py`): Coordinates Nimue's meditation, the reusable 3-Fairy-Queen delivery barrier (6 scales per batch), and sorceress scale requests.
* **Termination:** The total number of scales produced is computed using $\text{lcm}(\text{total\_dragons}, 6)$ rounded up to at least `total_novices`, guaranteeing every dragon and Fairy Queen finishes cleanly with zero leftover scales in the lake. Once all sorceresses, Charon, dragons, and Fairy Queens have joined, `main()` calls `sanctuary.close_sanctuary()` to terminate Nimue cleanly.