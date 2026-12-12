# Project verification · Treasure Trail 12×12

These checks were run for the project. Individual contribution confirmations and reviewer sign-offs are tracked in [CONTRIBUTIONS.md](../CONTRIBUTIONS.md).

The [machine-readable record](verification.json) includes the raw episode rows, before/after states, RNG seeds and hashes of the nine frozen result files. Coordinates are zero-based. CSV line numbers count the header as line 1. Vectors use the action order **Left, Down, Right, Up**.

## Trap entry and blocked move

**Show:** `environment.py` → `transition()`, `Forest.preview()`, and `Forest.commit()`. This is a controlled Original-condition fixture at (3, 3), with no coins and three hearts.

| Action | Position before → after | HP before → after | Reward |
|---|---|---|---:|
| Right into the trap | (3, 3) → (3, 4) | 3 → 2 | −0.25 |
| Down into the wall | (3, 4) → (3, 4) | 2 → 2 | −0.25 |

The wall prevented entry to another tile, so the second attempt charged only the step penalty.

## Policy Iteration transition and convergence

**Show:** `environment.py` → `model()`, `transition()`, and `Forest.preview()`. Policy Iteration, **Noisy Dynamics**, training seed **11**, episode **3**, step **2**. See [episodes.csv](../results/episodes.csv) line **1004**.

At state **227**, (1, 2) with three hearts and no coins, the frozen policy chose **Right**. The planner's Right transition matched the deterministic simulator. Both gave state **243**, (1, 3), reward **−0.25**, nonterminal. The noisy replay actually executed **Left** and moved to state **211**, (1, 1), with reward **−0.25**. The action was substituted by the environment.

For `agents.py::policy_iteration()`, show [convergence.csv](../results/convergence.csv) line **16** (seed **11**, round **15**). The recorded Bellman residual was **0** after **1,807** cumulative sweeps.

## Q-learning decision

**Show:** `agents.py` → `probabilities()` and `sample()`. Q-learning, **Changed Start**, training seed **11**, episode **3**, step **3**. See [episodes.csv](../results/episodes.csv) line **2504** and frozen key `agent1_seed11`.

State **531**, (2, 9) with three hearts and no coins, had Q-values **[0, 0, 0, 0]**. Greedy evaluation selected **Left**, the first maximum in the action order. The wall blocked the move, leaving the state unchanged and charging **−0.25**. The episode timed out.

## REINFORCE sampled decision

**Show:** `agents.py` → `softmax()`, `sample()`, and `reinforce()`. REINFORCE, **Original**, training seed **11**, episode **32**, step **31**. See [episodes.csv](../results/episodes.csv) line **4033** and frozen key `agent2_seed11`.

State **211**, (1, 1) with three hearts and no coins, had action probabilities **[0.99911142, 0.00022937, 0.00011031, 0.00054890]**. The frozen stochastic policy sampled **Up** in this replay and moved to (0, 1). The episode timed out. The highest probability was for Left.

## Bonus result and independent New Start

**Show:** `experiment.py` → `evaluate()`. Q-learning, **Changed Start**, all **500** matching rows from [episodes.csv](../results/episodes.csv). Aggregating each seed separately and then taking the mean matches [summary.csv](../results/summary.csv) line **7**.

| Seed | Goal successes out of 100 | Mean return |
|---|---:|---:|
| 11 | 43 | −5.3850 |
| 22 | 45 | −5.2825 |
| 33 | 41 | −6.2025 |
| 44 | 32 | −9.0850 |
| 55 | 42 | −5.7200 |

The result is **203/500 successes (40.6%)** and a **−6.335** mean return. Sample SD across seed means is **5.02991 percentage points** for success and **1.57865** for return.

**Show:** `game.py::control()` → `replay.py::Demo.new_start()` → `Demo.restart()`. In Compare Agents at seed **11**, the New Start click moved all three from (1, 1) to **(10, 11)** and paused them with zero moves, zero reward, zero coins, three hearts and fresh trails. The environments and trails were distinct objects. Advancing Policy Iteration alone moved it to **(10, 10)**, with one step and **−0.25**. The other two stayed at **(10, 11)** with zero steps and reward. Both snapshots are in the `new_start` section of the record.

## Reproduce

With the game requirements installed, use PowerShell from the project folder:

```powershell
.\.venv\Scripts\python.exe evidence\verify_project.py
```

Add `--output` with a JSON path outside `results/` to keep a separate copy.
