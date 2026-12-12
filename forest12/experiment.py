"""Train only on the original forest and test the frozen policies."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean, stdev
from time import perf_counter

import matplotlib
import numpy as np

import agents
from environment import COINS, COIN_BONUS, DEFEAT_COST, GOAL, GOAL_BONUS, MAP, START, STEP_COST, Forest, decode, route, transition, encode, valid_starts, model

matplotlib.use("Agg")
from matplotlib import pyplot as plt

OUTPUT = Path(__file__).resolve().parent / "results"
FROZEN = OUTPUT / "frozen_policies.npz"
STARTS = valid_starts()
ORIGINAL = dict(slip_probability=0.0, coin_bonus=COIN_BONUS, random_start=False)
CONDITIONS = {
    "Original": ORIGINAL,
    "Changed Start": dict(ORIGINAL, random_start=True),
    "Noisy Dynamics": dict(ORIGINAL, slip_probability=.20),
    "Lower Coin Reward": dict(ORIGINAL, coin_bonus=2),
}
TRIALS = 100


def key(method, seed):
    return f"agent{method}_seed{seed}"


def action_seed(method, seed, episode):
    return 710000 + 10000*method + 100*seed + episode - 1


def environment_seed(seed, episode):
    return 910000 + 100*seed + episode - 1


def start_for(condition, seed):
    if condition["random_start"]:
        return STARTS[int(np.random.default_rng(seed).integers(len(STARTS)))]
    return START


def csv_out(output, name, rows):
    with (output / f"{name}.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def path_check():
    examples = []
    for both in (False, True):
        for safe in (True, False):
            path = route(both, safe)
            state = encode(*START, 0, 3)
            total = 0
            for direction in path:
                state, reward, _ = transition(state, "LDRU".index(direction))
                total += reward
            row, col, mask, hp = decode(state)
            assert (row, col) == GOAL and hp and (not both or mask == 3) and len(path) < agents.CAP
            examples.append(dict(both_required=both, safe_required=safe, path=path,
                                 steps=len(path), hp=hp, coins=mask.bit_count(), total_return=total))
    return examples


def train(output):
    model()  # Measured times below exclude the shared table construction.
    tables, runs, history = {}, [], []
    for method, learner in enumerate((agents.policy_iteration, agents.q_learning, agents.reinforce)):
        for seed in agents.SEEDS:
            start = perf_counter()
            table, curve = learner(seed)
            elapsed = perf_counter() - start
            tables[key(method, seed)] = table
            runs.append(dict(method=agents.METHODS[method], seed=seed, seconds=round(elapsed, 4),
                             rounds_or_episodes=len(curve), sweeps=curve[-1][1] if method == 0 else "",
                             training_steps=sum(row[1] for row in curve) if method else "",
                             table_sha256=hashlib.sha256(table.tobytes()).hexdigest()))
            for iteration, (metric, work) in enumerate(curve, 1):
                history.append(dict(method=agents.METHODS[method], seed=seed, iteration=iteration,
                                    metric="Bellman residual" if method == 0 else "Episode return",
                                    value=metric, sweeps_or_steps=work))
            print(f"{agents.METHODS[method]} seed {seed}: {elapsed:.2f}s", flush=True)
    np.savez_compressed(output / "frozen_policies.npz", **tables)
    csv_out(output, "training_runs", runs)
    csv_out(output, "convergence", history)
    return history


def trial(cdf, method, seed, episode, label, condition):
    seed_env = environment_seed(seed, episode)
    seed_action = action_seed(method, seed, episode)
    start = start_for(condition, seed_env)
    rng = np.random.default_rng(seed_action)
    env = Forest(agents.CAP, condition, start, seed_env)
    intended, executed = [], []
    blocked = 0
    while not env.outcome:
        choice = agents.sample(cdf, env.state, rng)
        step = env.preview(choice)
        blocked += decode(env.state)[:2] == decode(step.state)[:2]
        env.commit(step)
        intended.append("LDRU"[choice])
        executed.append("LDRU"[step.executed])
    row, col, coins, hp = decode(env.state)
    return dict(method=agents.METHODS[method], condition=label, seed=seed, episode=episode,
                action_seed=seed_action, environment_seed=seed_env, start_row=start[0], start_col=start[1],
                final_row=row, final_col=col, total_return=env.reward, success=int(env.outcome=="Portal reached"),
                outcome=env.outcome, steps=env.steps, coins=coins.bit_count(), damage=3-hp, blocked=blocked,
                slips=sum(a!=b for a,b in zip(intended, executed)), intended="".join(intended), executed="".join(executed))


def evaluate(output):
    rows, seeds, summary = [], [], []
    metrics = ("return", "success_pct", "steps", "coins", "damage", "defeat_pct", "timeout_pct")
    with np.load(output / "frozen_policies.npz", allow_pickle=False) as frozen:
        for method, name in enumerate(agents.METHODS):
            baseline = {}
            for label, condition in CONDITIONS.items():
                batch = []
                for seed in agents.SEEDS:
                    cdf = agents.probabilities(name, frozen[key(method, seed)]).cumsum(axis=1)
                    trials = [trial(cdf, method, seed, e, label, condition) for e in range(1, TRIALS+1)]
                    rows.extend(trials)
                    outcome = dict(method=name, condition=label, seed=seed, episodes=TRIALS)
                    outcome.update(zip(metrics, (
                        mean(r["total_return"] for r in trials), 100*mean(r["success"] for r in trials),
                        mean(r["steps"] for r in trials), mean(r["coins"] for r in trials),
                        mean(r["damage"] for r in trials), 100*mean(r["outcome"]=="Defeat" for r in trials),
                        100*mean(r["outcome"]=="Timeout" for r in trials))))
                    if label == "Original":
                        baseline[seed] = outcome
                    seeds.append(outcome)
                    batch.append(outcome)
                agg = dict(method=name, condition=label, runs=len(batch), episodes=TRIALS*len(batch))
                for metric in metrics:
                    agg[f"mean_{metric}"] = mean(r[metric] for r in batch)
                agg["return_sd"] = stdev(r["return"] for r in batch)
                agg["success_sd_pp"] = stdev(r["success_pct"] for r in batch)
                agg["return_delta"] = mean(r["return"]-baseline[r["seed"]]["return"] for r in batch)
                agg["success_delta_pp"] = mean(r["success_pct"]-baseline[r["seed"]]["success_pct"] for r in batch)
                summary.append(agg)
    assert len(rows) == 6000
    for name, data in (("episodes",rows),("per_seed",seeds),("summary",summary)):
        csv_out(output,name,data)
    return summary


def plots(output, summary, history):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, metric, sd, ylabel in zip(axes, ("mean_return","mean_success_pct"),
                                      ("return_sd","success_sd_pp"), ("Total reward","Goal success (%)")):
        for i, method in enumerate(agents.METHODS):
            rows = [r for r in summary if r["method"] == method]
            ax.errorbar(np.arange(4)+.10*(i-1), [r[metric] for r in rows],
                        yerr=[r[sd] for r in rows], fmt="os^"[i], capsize=3, label=method)
        ax.set(xticks=range(4), xticklabels=("Original","Start","Dynamics","Reward"), ylabel=ylabel)
        ax.grid(alpha=.25)
    axes[0].legend(fontsize=8)
    fig.suptitle("12 × 12 forest   |   Mean ± sample SD across five training seeds")
    fig.savefig(output / "robustness.png", dpi=160)
    plt.close(fig)
    fig, axes = plt.subplots(1,3,figsize=(11,3.3),layout="constrained")
    for i,(ax,method) in enumerate(zip(axes,agents.METHODS)):
        for seed in agents.SEEDS:
            values = np.asarray([r["value"] for r in history if r["method"]==method and r["seed"]==seed])
            if i:
                ax.plot(np.arange(100,len(values)+1), np.convolve(values,np.ones(100)/100,mode="valid"),label=seed)
            else:
                ax.semilogy(np.arange(1,len(values)+1),np.maximum(values,1e-12),label=seed)
        ax.set(title=method,xlabel="Training episode" if i else "Improvement round",
               ylabel="100-episode mean reward" if i else "Bellman residual (floor 1e-12)")
        ax.grid(alpha=.25)
    axes[-1].legend(title="Seed",fontsize=7)
    fig.savefig(output / "convergence.png", dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    output = parser.parse_args().output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    config = dict(map=MAP, start=START, goal=GOAL, coins=COINS, start_cells=STARTS,
                  conditions=CONDITIONS, cap=agents.CAP, training_episodes=agents.EPISODES,
                  training_seeds=agents.SEEDS, eval_episodes=TRIALS, hp=3, step_cost=STEP_COST,
                  exit_bonus=GOAL_BONUS, defeat_cost=DEFEAT_COST, gamma=agents.GAMMA,
                  q_alpha=agents.ALPHA_Q, reinforce_alpha=agents.ALPHA_RE,
                  q_epsilon_start=1, q_epsilon_end=agents.EPSILON_END, q_epsilon_decay=agents.DECAY,
                  pi_initial="Seeded Dirichlet(1,1,1,1) rows", pi_tolerance=agents.PI_TOL,
                  action_seed="710000+10000*method_index+100*seed+episode-1",
                  environment_seed="910000+100*seed+episode-1",
                  rng="NumPy default_rng; start and slip schedules use separate generators",
                  numpy=np.__version__, route_checks=path_check())
    (output / "protocol.json").write_text(json.dumps(config, indent=2)+"\n",encoding="utf-8")
    history = train(output)
    summary = evaluate(output)
    plots(output,summary,history)
    print(f"6,000 episodes saved in {output}", flush=True)


if __name__ == "__main__":
    main()
