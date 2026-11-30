"""Train fixed runs, reload their parameters, and evaluate on fresh episodes."""

import csv
import json
import platform
from collections import deque
from time import perf_counter

import matplotlib
import numpy as np

import agents
from environment import (
    COIN_BONUS, EVAL_CAP, GOAL, GOAL_BONUS, MAP, N_ACTIONS, N_MASKS, N_STATES,
    START, STEP_COST, TreasureTrail, decode, encode, transition,
)

matplotlib.use("Agg")
from matplotlib import pyplot as plt

RESULTS = agents.POLICIES_FILE.parent
EVAL_EPISODES = 100
EVAL_SEED = 14641
CURVE_WINDOW = 100


def write_csv(name, rows):
    with (RESULTS / name).open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def shortest_routes():
    """Find one shortest goal route per coin mask using the actual transition rule."""
    start = encode(*START, 0)
    queue = deque([(start, "", 0.0, 0.0)])
    visited = {start}
    routes = {}
    while queue:
        state, actions, total, discounted = queue.popleft()
        row, col, mask = decode(state)
        if (row, col) == GOAL:
            routes[mask] = dict(coin_mask=mask, actions=actions, steps=len(actions),
                                total_reward=total, discounted_return=discounted)
            continue
        for action in range(N_ACTIONS):
            next_state, reward, _ = transition(state, action)
            if next_state not in visited:
                visited.add(next_state)
                queue.append((next_state, actions + "LDRU"[action], total + reward,
                              discounted + agents.GAMMA ** len(actions) * reward))
    if len(routes) != N_MASKS:
        raise ValueError("The portal must be reachable with each coin combination.")
    return [routes[mask] for mask in range(N_MASKS)]


def evaluate(method, parameters, seed):
    rng_seed = EVAL_SEED + (seed or 0)
    rng = np.random.default_rng(rng_seed)
    probabilities = agents.action_probabilities(method, parameters)
    env = TreasureTrail(max_steps=EVAL_CAP)
    rows = []
    for episode in range(1, EVAL_EPISODES + 1):
        state = env.reset()
        done = False
        total = 0.0
        discounted = 0.0
        while not done:
            action = agents.select_action(probabilities, state, rng)
            state, reward, terminated, truncated = env.step(action)
            total += reward
            discounted += agents.GAMMA ** (env.steps - 1) * reward
            done = terminated or truncated
        mask = decode(state)[2]
        rows.append(dict(method=method, training_seed=seed, evaluation_seed=rng_seed,
                         episode=episode, total_reward=total, discounted_return=discounted,
                         steps=env.steps,
                         success=int(terminated), truncated=int(truncated),
                         coin_mask=mask, coins_collected=mask.bit_count()))
    return rows


def make_plots(curves, planning, routes):
    plt.rcParams.update({
        "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
        "axes.labelcolor": "#263d31", "axes.titlecolor": "#183c2d",
        "xtick.color": "#263d31", "ytick.color": "#263d31", "grid.alpha": 0.22,
    })
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.25), sharey=True, layout="constrained")
    for ax, (method, histories) in zip(axes, curves.items()):
        for seed, returns, color in zip(agents.SEEDS, histories, ("#14734c", "#a96924", "#5d61a1")):
            smooth = np.convolve(returns, np.ones(CURVE_WINDOW) / CURVE_WINDOW, mode="valid")
            ax.plot(np.arange(CURVE_WINDOW, len(returns) + 1), smooth, label=f"Seed {seed}",
                    color=color, linewidth=1.3)
        ax.set(title=method, xlabel="Training episode")
        ax.axhline(max(route["total_reward"] for route in routes), color="#84938a",
                   linestyle=":", linewidth=1)
        ax.grid(axis="y")
    axes[0].set_ylabel("Mean total reward (100 episodes)")
    axes[1].legend(frameon=False, loc="lower right")
    fig.savefig(RESULTS / "training.png", dpi=180)
    plt.close(fig)

    residuals = [row["optimality_residual"] for row in planning]
    iterations = [row["iteration"] for row in planning]
    fig, ax = plt.subplots(figsize=(6.2, 2.55), layout="constrained")
    ax.plot(iterations, residuals, "o-", color="#14734c")
    ax.set_yscale("symlog", linthresh=0.001)
    ax.set(title="Policy Iteration convergence", xlabel="Policy improvement rounds",
           ylabel="Maximum Bellman residual", xticks=iterations)
    ax.grid(axis="y")
    fig.savefig(RESULTS / "planning.png", dpi=180)
    plt.close(fig)


def main():
    RESULTS.mkdir(exist_ok=True)
    routes = shortest_routes()
    write_csv("routes.csv", routes)
    for route in routes:
        print(f"Route mask {route['coin_mask']}: {route['steps']} steps, "
              f"reward {route['total_reward']:.2f}, actions {route['actions']}")
    manifest = dict(
        version=2, map=MAP, states=N_STATES, actions=N_ACTIONS,
        step_cost=STEP_COST, coin_bonus=COIN_BONUS, goal_bonus=GOAL_BONUS,
        gamma=agents.GAMMA, planning_tolerance=agents.TOLERANCE, tie_tolerance=agents.TIE_ATOL,
        training_seeds=agents.SEEDS, training_episodes=agents.EPISODES, training_cap=None,
        q_alpha=agents.Q_ALPHA, epsilon_start=agents.EPSILON_START, epsilon_end=agents.EPSILON_END,
        epsilon_decay=agents.EPSILON_DECAY, reinforce_alpha=agents.REINFORCE_ALPHA,
        evaluation_episodes_per_policy=EVAL_EPISODES, evaluation_max_steps=EVAL_CAP,
        evaluation_seed_base=EVAL_SEED, demo_training_seed=agents.DEMO_SEED,
        python=platform.python_version(), numpy=np.__version__, matplotlib=matplotlib.__version__,
        system=platform.platform(), processor=platform.processor(),
    )
    (RESULTS / "settings.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    runs = []
    parameters = {}
    training_rows = []
    curves = {method: [] for method in agents.METHODS[1:]}
    started = perf_counter()
    table, planning = agents.policy_iteration()
    runs.append(dict(method=agents.METHODS[0], seed=None, seconds=perf_counter() - started,
                     planning_rounds=len(planning), planning_sweeps=sum(row["sweeps"] for row in planning),
                     training_episodes=0, training_steps=0))
    parameters[agents.policy_key(agents.METHODS[0], None)] = table
    for method, train in zip(agents.METHODS[1:], (agents.q_learning, agents.reinforce)):
        for seed in agents.SEEDS:
            started = perf_counter()
            table, history = train(seed)
            elapsed = perf_counter() - started
            runs.append(dict(method=method, seed=seed, seconds=elapsed, planning_rounds=0,
                             planning_sweeps=0, training_episodes=len(history),
                             training_steps=sum(steps for _, steps in history)))
            parameters[agents.policy_key(method, seed)] = table
            curves[method].append([reward for reward, _ in history])
            for episode, (reward, steps) in enumerate(history, 1):
                training_rows.append(dict(method=method, seed=seed, episode=episode,
                                          total_reward=reward, steps=steps))
            print(f"Trained {method} (seed {seed}) in {elapsed:.2f}s", flush=True)

    # The held-out rollout uses the exact parameters that are shipped with the game.
    np.savez_compressed(agents.POLICIES_FILE, **parameters)
    evaluations = []
    with np.load(agents.POLICIES_FILE) as saved:
        for run in runs:
            method, seed = run["method"], run["seed"]
            key = agents.policy_key(method, seed)
            assert np.array_equal(saved[key], parameters[key])
            evaluations.extend(evaluate(method, saved[key], seed))

    comparison = []
    for method in agents.METHODS:
        episodes = [row for row in evaluations if row["method"] == method]
        method_runs = [run for run in runs if run["method"] == method]
        rewards = [row["total_reward"] for row in episodes]
        times = [run["seconds"] for run in method_runs]
        comparison.append(dict(
            method=method, runs=len(method_runs), episodes=len(episodes),
            mean_reward=np.mean(rewards), reward_sd=np.std(rewards),
            mean_discounted_return=np.mean([row["discounted_return"] for row in episodes]),
            success_pct=100 * np.mean([row["success"] for row in episodes]),
            mean_coins=np.mean([row["coins_collected"] for row in episodes]),
            mean_steps=np.mean([row["steps"] for row in episodes]),
            seconds_per_run=np.mean(times), time_sd=np.std(times),
        ))
    for name, rows in (("runs.csv", runs), ("training.csv", training_rows),
                       ("planning.csv", planning), ("evaluation.csv", evaluations),
                       ("comparison.csv", comparison)):
        write_csv(name, rows)
    make_plots(curves, planning, routes)
    for row in comparison:
        print(f"{row['method']:17} mean {row['mean_reward']:5.2f} | "
              f"success {row['success_pct']:6.2f}% | n={row['episodes']}")


if __name__ == "__main__":
    main()
