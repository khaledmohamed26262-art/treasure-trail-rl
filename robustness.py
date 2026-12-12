"""Train on the original game, then test frozen tables under one change at a time."""

import argparse
import csv
import hashlib
import json
import platform
from pathlib import Path
from statistics import mean, stdev

import matplotlib
import numpy as np

import agents
from environment import (
    COINS, COIN_BONUS, EVAL_CAP, GOAL, GOAL_BONUS, MAP, N_ACTIONS, N_STATES,
    START, STEP_COST, TreasureTrail, decode, encode, transition,
)

matplotlib.use("Agg")
from matplotlib import pyplot as plt

TRAIN_SEEDS = (11, 22, 33, 44, 55)
EPISODES = 100
ACTION_SEED_BASE = 71000
ENV_SEED_BASE = 91000
OUTPUT = Path(__file__).resolve().parent / "bonus_results"


def start_cells():
    pending = [encode(*START, 0)]
    seen = set(pending)
    cells = set()
    while pending:
        state = pending.pop()
        cell = decode(state)[:2]
        if cell == GOAL:
            continue
        if cell not in COINS:
            cells.add(cell)
        for action in range(N_ACTIONS):
            next_state, _, _ = transition(state, action)
            if next_state not in seen:
                pending.append(next_state)
                seen.add(next_state)
    return sorted(cells)


def protocol():
    original = dict(start_cells=[START], slip_probability=0.0, coin_bonus=COIN_BONUS)
    return dict(
        training_seeds=TRAIN_SEEDS, episodes_per_run_condition=EPISODES, map=MAP,
        actions=["left", "down", "right", "up"], step_cost=STEP_COST, goal_bonus=GOAL_BONUS,
        goal=GOAL, step_cap=EVAL_CAP, training_cap=None,
        policy_iteration_initialization="Seeded independent Dirichlet(1,1,1,1) rows",
        training_episodes=agents.EPISODES, gamma=agents.GAMMA,
        planning_tolerance=agents.TOLERANCE, tie_tolerance=agents.TIE_ATOL,
        q_alpha=agents.Q_ALPHA, epsilon_start=agents.EPSILON_START,
        epsilon_end=agents.EPSILON_END, epsilon_decay=agents.EPSILON_DECAY,
        reinforce_alpha=agents.REINFORCE_ALPHA,
        action_seed_base=ACTION_SEED_BASE, environment_seed_base=ENV_SEED_BASE,
        seed_rule="base + 100 * training_seed + (episode - 1); reuse across methods and conditions",
        start_sampling="Uniform over listed cells, zero-based coordinates, no coins collected",
        slip_sampling="Uniform over the other three actions when a slip occurs",
        conditions=dict(baseline=original, start=dict(original, start_cells=start_cells()),
                        dynamics=dict(original, slip_probability=0.20),
                        reward=dict(original, coin_bonus=2)),
        python=platform.python_version(), numpy=np.__version__, matplotlib=matplotlib.__version__,
    )


def save_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def train(output):
    tables, runs = {}, []
    for seed in TRAIN_SEEDS:
        for method, learner in zip(agents.METHODS, (None, agents.q_learning, agents.reinforce)):
            rounds, sweeps, training_steps, initial_hash = 0, 0, 0, ""
            if learner is None:
                rng = np.random.default_rng(seed)
                initial = rng.dirichlet(np.ones(N_ACTIONS), size=N_STATES)
                initial_hash = hashlib.sha256(initial.tobytes()).hexdigest()
                table, history = agents.policy_iteration(initial_policy=initial)
                rounds = len(history)
                sweeps = sum(row["sweeps"] for row in history)
            else:
                table, history = learner(seed)
                training_steps = sum(steps for _, steps in history)
            key = agents.policy_key(method, seed)
            tables[key] = table
            runs.append(dict(method=method, training_seed=seed, policy_key=key,
                             initial_policy_sha256=initial_hash, planning_rounds=rounds,
                             planning_sweeps=sweeps, training_steps=training_steps,
                             table_sha256=hashlib.sha256(table.tobytes()).hexdigest()))
    np.savez_compressed(output / "frozen_policies.npz", **tables)
    save_csv(output / "training_runs.csv", runs)


def evaluate_episode(probabilities, settings, action_seed, environment_seed):
    action_rng = np.random.default_rng(action_seed)
    env_rng = np.random.default_rng(environment_seed)
    env = TreasureTrail(EVAL_CAP)
    starts = settings["start_cells"]
    start = starts[int(env_rng.integers(len(starts)))] if len(starts) > 1 else starts[0]
    env.state = encode(*start, 0)
    intended, executed = [], []
    total, blocked = 0.0, 0
    row, col, mask = decode(env.state)
    while not (env.terminated or env.truncated):
        choice = agents.select_action(probabilities, env.state, action_rng)
        action = choice
        if settings["slip_probability"] and env_rng.random() < settings["slip_probability"]:
            offset = int(env_rng.integers(1, N_ACTIONS))
            action = (choice + offset) % N_ACTIONS
        state, reward, _, _ = env.step(action)
        next_row, next_col, next_mask = decode(state)
        blocked += (row, col) == (next_row, next_col)
        total += reward + (next_mask ^ mask).bit_count() * (settings["coin_bonus"] - COIN_BONUS)
        row, col, mask = next_row, next_col, next_mask
        intended.append("LDRU"[choice])
        executed.append("LDRU"[action])
    return dict(action_seed=action_seed, environment_seed=environment_seed,
                start_row=start[0], start_col=start[1], final_row=row, final_col=col,
                total_return=total, success=int(env.terminated), steps=env.steps,
                coins=mask.bit_count(), termination="goal" if env.terminated else "step_limit",
                blocked_steps=blocked, slips=sum(a != b for a, b in zip(intended, executed)),
                intended_actions="".join(intended), executed_actions="".join(executed))


def evaluate(output, conditions):
    rows = []
    with np.load(output / "frozen_policies.npz", allow_pickle=False) as tables:
        for method in agents.METHODS:
            for condition, settings in conditions.items():
                for seed in TRAIN_SEEDS:
                    policy = agents.action_probabilities(method, tables[agents.policy_key(method, seed)])
                    for episode in range(1, EPISODES + 1):
                        offset = 100 * seed + episode - 1
                        result = evaluate_episode(policy, settings, ACTION_SEED_BASE + offset,
                                                  ENV_SEED_BASE + offset)
                        rows.append(dict(method=method, condition=condition, training_seed=seed,
                                         episode=episode, **result))
    return rows


def summarize(episodes):
    groups = {}
    for row in episodes:
        key = row["method"], row["condition"], row["training_seed"]
        groups.setdefault(key, []).append(row)
    per_seed, summary = {}, []
    for (method, condition, seed), rows in groups.items():
        assert len(rows) == EPISODES
        per_seed[method, condition, seed] = dict(
            method=method, condition=condition, training_seed=seed, episodes=len(rows),
            mean_return=mean(row["total_return"] for row in rows),
            success_pct=100 * mean(row["success"] for row in rows),
            mean_steps=mean(row["steps"] for row in rows), mean_coins=mean(row["coins"] for row in rows),
        )
    for method in agents.METHODS:
        for condition in protocol()["conditions"]:
            runs = [per_seed[method, condition, seed] for seed in TRAIN_SEEDS]
            baseline = [per_seed[method, "baseline", seed] for seed in TRAIN_SEEDS]
            returns, successes = ([r[key] for r in runs] for key in ("mean_return", "success_pct"))
            summary.append(dict(method=method, condition=condition, runs=len(runs),
                                episodes=len(runs) * EPISODES, mean_return=mean(returns),
                                return_sd=stdev(returns), success_pct=mean(successes),
                                success_sd_pp=stdev(successes),
                                return_change=mean(r-b["mean_return"] for r, b in zip(returns, baseline)),
                                success_change_pp=mean(s-b["success_pct"] for s, b in zip(successes, baseline)),
                                mean_steps=mean(row["mean_steps"] for row in runs),
                                mean_coins=mean(row["mean_coins"] for row in runs)))
    return list(per_seed.values()), summary


def plot(output, summary):
    fig, axes = plt.subplots(1, 2, figsize=(9.6, 3.6), layout="constrained")
    for ax, metric, spread, label in zip(
        axes, ("mean_return", "success_pct"), ("return_sd", "success_sd_pp"),
        ("Total episode return", "Goal success (%)")
    ):
        for index, (method, marker) in enumerate(zip(agents.METHODS, ("o", "s", "^"))):
            rows = [row for row in summary if row["method"] == method]
            x = np.arange(len(rows)) + (index - 1) * 0.12
            ax.errorbar(x, [r[metric] for r in rows], yerr=[r[spread] for r in rows],
                        fmt=marker, capsize=4, label=method)
        ax.set(xticks=range(4), xticklabels=("Baseline", "Start", "Dynamics", "Reward"), ylabel=label)
        ax.grid(axis="y", alpha=.25)
    axes[0].legend(loc="lower left", fontsize=8)
    fig.suptitle("Frozen-policy robustness   |   Mean ± sample SD across five runs")
    fig.savefig(output / "robustness.png", dpi=170)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT, help="Separate output folder")
    output = parser.parse_args().output.resolve()
    if output == agents.POLICIES_FILE.parent.resolve():
        parser.error("Use a separate output folder from the original results.")
    output.mkdir(parents=True, exist_ok=True)
    settings = protocol()
    (output / "protocol.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
    train(output)
    episodes = evaluate(output, settings["conditions"])
    assert len(episodes) == 6000
    per_seed, summary = summarize(episodes)
    for name, rows in (("episodes", episodes), ("per_seed", per_seed), ("summary", summary)):
        save_csv(output / f"{name}.csv", rows)
    plot(output, summary)
    print(f"Saved {len(episodes)} evaluation episodes and {len(summary)} aggregates in {output}")


if __name__ == "__main__":
    main()
