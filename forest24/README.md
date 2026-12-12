# Treasure Trail · 24×24 Forest

AIE322 Advanced Machine Learning · Alamein International University

![Three agents on the same forest map with independent round results](screenshot_compare.png)

## Run on Windows

Double-click **Run_Game.bat**. It creates a local virtual environment and installs NumPy, Matplotlib and Pygame CE on first launch. The chooser opens with the V3 characters and outfits. The game reads the 15 bundled frozen policies from `results/frozen_policies.npz`.

Reproduce the 24×24 experiment from this folder with a Python environment that has the requirements installed:

```powershell
py -X utf8 experiment.py
```

If the launcher installed the dependencies in its local environment, run `.\.venv\Scripts\python.exe experiment.py`. To write a separate run, append `--output reproduced`. Measured training times vary by run. Results are local to this edition.

## Demo controls

| Control | Action |
|---|---|
| Single Agent / Compare Agents | Switch between a larger map and three independent full-map panels |
| Run All / Play / Space | Start or pause the active view |
| N | While paused, finish a pending move or execute one action per unfinished active agent |
| New Start | Pick a different valid common cell, select Changed Start and reset to paused |
| Restart / R | Repeat the selected setup, seed, and starting cell |
| 1 / 2 / 3 | Select an agent in Single Agent view |
| Seed button | Cycle through the five frozen training seeds |
| T / M / Esc | Toggle footprints, mute or exit |
| Change Explorer | Reopen the character and outfit chooser |

Click one of the four condition buttons in either view. Noisy Dynamics shows the most recent intended/executed difference, including substitutions blocked by a wall. Lower Coin Reward updates both the displayed bonus and the pickup label. The gold square marks the starting cell. The three runners share a clock, start and noise schedule by action index, with separate rollouts and policy RNGs. Finished runners keep their outcome on screen.

![Single agent after stepping on a visible spike trap](screenshot_single.png)

## Environment and evaluation

The state is `((row*24+col)*4+coin_mask)*4+hp`. The explorer starts with three hearts. Entering a spike costs one heart. Blocked moves charge the step cost and deal no damage. Each action costs 0.25, each coin adds 4 once, the portal adds 10, and losing the final heart subtracts 10. The cap is 160 actions. Shortest verified routes are 41 steps without damage and 37 with damage, including routes that collect both coins.

Five seeds per method (11, 22, 33, 44, 55) trained only on the original forest. Each frozen table then ran 100 episodes per condition. Changed Start draws from the same 486 safe reachable floor cells used by New Start. Noisy Dynamics replaces 20% of intended actions uniformly among the other three. Lower Coin Reward changes each coin bonus to +2.

| Condition | Policy Iteration | Q-learning | REINFORCE |
|---|---:|---:|---:|
| Original | 8.75 / 100% | 7.65 / 100% | −34.14 / 0% |
| Changed Start | 8.71 / 100% | −36.62 / 6.8% | −31.73 / 8.0% |
| Noisy Dynamics | −0.15 / 75.2% | −8.35 / 66.0% | −35.74 / 0% |
| Lower Coin Reward | 4.75 / 100% | 3.65 / 100% | −34.54 / 0% |

Cells show mean return / goal success over 500 episodes. Policy Iteration led each condition. Under Changed Start, Q-learning repeatedly attempted a blocked action in states its training had not covered. REINFORCE reached some goals from closer starts but scored zero goal successes on the original start across all five seeds.

- **Policy Iteration, Noisy Dynamics, seed 11, episode 4:** three spike hits at steps 52, 53 and 57 produced a defeat for −16.25.
- **Q-learning, Changed Start, seed 11, episode 2:** all 160 actions were left. After two moves, a zero-valued Q row broke its tie toward left for 158 blocked attempts and a −40.00 timeout.

[Protocol and route checks](results/protocol.json) · [6,000 raw episodes](results/episodes.csv) · [Per-seed results](results/per_seed.csv) · [Summary and deltas](results/summary.csv) · [Training runs](results/training_runs.csv) · [Convergence](results/convergence.png) · [Robustness plot](results/robustness.png)

`environment.py` defines transitions and the sparse planning model. `agents.py` trains the three methods. `experiment.py` freezes and evaluates them. `replay.py` and `game.py` handle the live demo. The pixel art and audio build on the original procedural and synthesized V3 assets.

The previous 6×6 edition and its experiment are a separate checkpoint.
