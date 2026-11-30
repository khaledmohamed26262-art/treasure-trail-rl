# Treasure Trail v3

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
