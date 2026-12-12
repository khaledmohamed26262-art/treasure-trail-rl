# Treasure Trail

> **Final edition:** [Treasure Trail 12x12](forest12/README.md) is the live demo and university submission.

Treasure Trail is a Python and Pygame Gridworld built for **AIE322 Advanced Machine Learning** at Alamein International University. In the final 12×12 forest, an explorer navigates walls and spike traps, can collect two optional coins, and tries to reach the blue portal before running out of hearts or steps. Compare Agents runs Policy Iteration, Q-learning, and Tabular REINFORCE side by side on independent copies of the same map.

[![Compare Agents in the 12×12 forest, with Policy Iteration, Q-learning, and REINFORCE side by side](forest12/screenshot_compare.png)](forest12/README.md)

## Previous editions

[24x24 forest](forest24/README.md) · [6x6 robustness checkpoint](#robustness-bonus)

### 6x6 checkpoint

Treasure Trail is a Python and Pygame Gridworld for comparing three tabular reinforcement learning agents. An explorer can head straight for the blue portal or take a detour through the forest to collect two coins.

![Completed Policy Iteration replay with the explorer at the portal, a visible footprint trail, and a results card showing 13 steps and both coins](screenshot.png)

Built for **AIE322 Advanced Machine Learning** at Alamein International University, Faculty of Computer Science & Engineering, in Fall 2026. Work began in November 2026, and V3 was completed and verified that month.

## Why Gridworld?

We wanted to see how three reinforcement learning methods make different choices on the same map. The portal is seven steps away by the shortest route. A shortest route that collects both coins takes thirteen steps and earns more reward. Success rate tells us whether the agent reached the portal. Steps, coins and total reward show what it did along the way.

Gridworld makes states, actions and transitions easy to define and watch. The project builds on the course labs on FrozenLake, the Bellman equation and dynamic programming.

## The environment and agents

The deterministic 6×6 forest has rocks, a stump, two optional coins and a portal. The state records the explorer’s row and column and a two-bit mask of the coins already collected. Every move attempt costs 0.25, each coin adds 4 once, and the portal adds 10. A blocked move leaves the explorer in place. Evaluation and playback end at 60 steps or when the agent reaches the portal.

- **Policy Iteration** plans with the known transition model by evaluating and improving its policy.
- **Q-learning** updates an action-value table from individual steps and uses greedy actions during evaluation.
- **Tabular REINFORCE** samples actions from a learned softmax policy and updates it after an episode.

## What the agents learned

V3 adds the explorer chooser, footprint trail, single-step playback, audio feedback, and an end-of-round results card. It uses the unchanged V2 policies and experiment results. Each saved policy was evaluated in 100 held-out episodes from the same start. The planner had one run, and each learning method had three training seeds.

| Agent | Evaluation episodes | Mean total reward | Goal reached | Mean steps | Mean coins |
|---|---:|---:|---:|---:|---:|
| Policy Iteration | 100 | 14.75 | 100% | 13.00 | 2.000 |
| Q-learning | 300 | 14.25 | 100% | 15.00 | 2.000 |
| Tabular REINFORCE | 300 | 8.14 | 99.67% | 7.43 | 0.007 |

Policy Iteration and Q-learning collected both coins in every evaluation. Q-learning took two extra steps, costing 0.50 reward. REINFORCE reached the portal without coins in 299 episodes. Its only timeout occurred after collecting both coins. On this map, a near-perfect goal rate could come with a substantially lower reward.

[Comparison data](results/comparison.csv) · [Episode records](results/evaluation.csv) · [Training curves](results/training.png) · [Policy Iteration convergence](results/planning.png)

## Robustness bonus

Fifteen separately saved policies were trained on the original game with seeds 11, 22, 33, 44 and 55 per method. Policy Iteration used five seeded Dirichlet initial policies and converged to the same final policy. Each frozen policy was tested for 100 episodes in each of four conditions, for 6,000 episodes. These results are separate from the original 700-episode evaluation.

The variants change one factor at a time. **Start** samples uniformly from 26 reachable cells with neither coin collected. **Dynamics** replaces the chosen action with a uniformly chosen different action on 20% of attempts. **Reward** lowers each coin from +4 to +2. The map, goal and 60-step cap are shared.

| Condition | Policy Iteration return / goal | Q-learning return / goal | REINFORCE return / goal |
|---|---:|---:|---:|
| Baseline | 14.75 / 100% | 14.25 / 100% | 8.21 / 100% |
| Start | 13.58 / 100% | 13.22 / 100% | 4.59 / 80.8% |
| Dynamics | 13.23 / 100% | 12.69 / 100% | 7.01 / 97.4% |
| Reward | 10.75 / 100% | 10.25 / 100% | 8.21 / 100% |

Policy Iteration ranked first in absolute return throughout. It tied Q-learning for goal success on every condition. REINFORCE lost 19.2 percentage points with changed starts and 2.6 with noisy actions. The reward change preserved all routes and success rates. It reduced return by 4.00 for each of the two methods that collected both coins.

Two actual failures are recorded in the raw data. Both are REINFORCE with training seed 11. Changed-start episode 1 began at (4, 0), hit 13 blocked moves and timed out after collecting both coins. Noisy-dynamics episode 23 had 15 action replacements and 19 blocked moves and also timed out after both coins. Both returns were −7.00. Their matched bonus baseline episodes reached the goal in seven moves for +8.25.

After installing the requirements in the current Python environment, run from the project folder:

```bash
python robustness.py
```

The runner writes only to `bonus_results/` by default. Use `--output` to reproduce the run in a different folder. The [protocol](bonus_results/protocol.json) records the cells and seed rule. The [raw traces](bonus_results/episodes.csv), [per-seed results](bonus_results/per_seed.csv), [summary with sample SD and baseline changes](bonus_results/summary.csv) and [plot](bonus_results/robustness.png) document the evaluation.

## Run on Windows

Install Python 3.11 or later. From the repository folder, double-click **Run_Game.bat**. It creates a virtual environment and installs dependencies on first setup. The demo loads the bundled policies from `results/policies.npz`.

For manual setup and playback in Git Bash:

```bash
py -m venv .venv
./.venv/Scripts/python.exe -m pip install -r requirements.txt
./.venv/Scripts/python.exe game.py
```

To retrain and regenerate the files in `results/`:

```bash
./.venv/Scripts/python.exe main.py
```

### Try the demo

Choose either explorer and one of its three outfits. Select **Start Adventure** or press **Enter**. The board opens paused. Press **1**, **N**, then **T** to see the first Policy Iteration footprint. Press **Space** to finish the round. Use **Try Next Agent** to compare the route with Q-learning.

![Choose Your Explorer screen with the boy and girl explorers and three outfit swatches for each](screenshot_explorer.png)

| Control | Action |
|---|---|
| Arrow keys or mouse | Choose an explorer and outfit at the start |
| **1**, **2**, **3** | Select Policy Iteration, Q-learning, or REINFORCE |
| **Space** | Play or pause |
| **N** | Step once while paused or finish the pending move |
| **T** | Toggle footprints, including earlier moves in the round |
| **R** | Restart from a paused board |
| **M** | Toggle audio |
| **Esc** | Exit |
| **Change Explorer** | Return to character selection |
| **Replay** or **Try Next Agent** | Start a fresh paused round with the same or next agent |

## Project structure

| Path | Role |
|---|---|
| `environment.py`, `agents.py` | Grid rules and the three tabular methods |
| `main.py`, `results/` | Training and evaluation, saved policies, raw results, and plots |
| `game.py`, `replay.py`, `art.py` | Pygame screens, saved-policy playback, and original procedural pixel art |
| `audio.py`, `audio_assets/` | Mixer controls and original synthesized music and sound effects |

## Team

Khaled Mohamed, Rawan Mosad, Zeyad Said, Rodina Mohamed, and Basma Ashraf.
