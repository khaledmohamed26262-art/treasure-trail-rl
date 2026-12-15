# Treasure Trail · 12×12 Forest · Final Edition

AIE322 Advanced Machine Learning · Alamein International University

![Three agents running on independent copies of the same forest map](screenshot_compare.png)

[Technical report (PDF)](Treasure_Trail_12x12_Report.pdf) | [Editable report (Word)](Treasure_Trail_12x12_Report.docx) | [Presentation (PowerPoint)](Treasure_Trail_12x12_Presentation.pptx)

## Run on Windows

Double-click **Run_Game.bat**. It creates a local virtual environment and installs NumPy, Matplotlib and Pygame CE on first launch. The chooser opens with the V3 characters and outfits. The game reads the 15 bundled frozen policies from `results/frozen_policies.npz`.

Reproduce the 12×12 experiment from this folder with a Python environment that has the requirements installed:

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

![Single Agent view showing the full board, trap tiles, and the footprint trail](screenshot_single.png)

## Environment and evaluation

Each state encodes position, a two-coin mask and HP. The explorer starts with three hearts. Entering a spike tile costs one heart, and losing the last heart ends the round with a −10 reward adjustment. An attempted move costs 0.25, each coin adds 4 once, and the portal adds 10. Blocked moves leave the explorer in place, with no additional damage. The cap is 80 actions.

The shortest safe route to the portal takes 21 steps. Collecting both coins without losing a heart takes 23 steps. The shortest survivable routes take 17 steps to the portal and 19 with both coins. Single Agent shows the entire board at 46 logical pixels per tile. Compare Agents fits three full boards at 33 logical pixels per tile. The screenshots were captured from a 1177 × 684 native Windows game window sized for a 1366 × 768 laptop display.

Five seeds per method (11, 22, 33, 44, 55) trained only on the original 12×12 forest. Each of the 15 frozen tables saw 100 episodes per condition. Changed Start draws from 113 safe reachable cells. Noisy Dynamics replaces 20% of actions with a uniformly chosen different action. Lower Coin Reward pays +2 per coin. The simulator and the live demo share those settings.

| Condition | Policy Iteration | Q-learning | REINFORCE |
|---|---:|---:|---:|
| Original | 13.25 / 100% | 12.85 / 100% | −19.98 / 0% |
| Changed Start | 12.51 / 100% | −6.34 / 40.6% | −15.93 / 13.0% |
| Noisy Dynamics | 9.36 / 93.8% | 7.50 / 87.2% | −19.60 / 0% |
| Lower Coin Reward | 9.25 / 100% | 8.85 / 100% | −19.99 / 0% |

Cells show mean return / goal success across 500 episodes. Policy Iteration led on return in every condition. Q-learning lost 59.4 percentage points of success with changed starts. REINFORCE reached goals only with changed starts. See the summary for sample standard deviations across seeds and changes from each method’s original-condition results.

- **Policy Iteration, Noisy Dynamics, seed 11, episode 3:** Spike hits on steps 17, 26 and 32 caused defeat after collecting both coins. Return −10.00.
- **Q-learning, Changed Start, seed 11, episode 3:** The agent started at (2,11). At (2,9), a zero-valued action row broke the tie toward left. The last 78 of 80 moves were blocked. Return −20.00.

[Protocol and route checks](results/protocol.json) · [Raw episodes](results/episodes.csv) · [Per-seed results](results/per_seed.csv) · [Summary and deltas](results/summary.csv) · [Training runs](results/training_runs.csv) · [Convergence](results/convergence.png) · [Robustness plot](results/robustness.png)

The 6×6 and 24×24 editions are separate checkpoints. The 12×12 edition is the final demo and university submission.

## Team discussion plan

[Contribution and review log](CONTRIBUTIONS.md) | [Egyptian Arabic presentation guide](discussion_guide_ar.md) | [Reproducible project verification](evidence/README.md)
