"""Reproduce the final 12×12 project checks without changing the experiment."""

import argparse
import csv
import hashlib
import json
from pathlib import Path
from statistics import mean, stdev
import sys

import numpy as np
import pygame as pg

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
sys.path.insert(0, str(ROOT))

import agents
import game
from environment import DIRECTIONS, MAX_HP, START, STEP_COST, Forest, decode, encode, model, transition
from experiment import CONDITIONS, STARTS, key, trial
from replay import Demo, MOVE_SECONDS

SEED = 11


def read_rows(filename):
    with (RESULTS / filename).open(newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)
        return [(reader.line_num, row) for row in reader]


def unpack(state):
    row, col, mask, hp = decode(int(state))
    return dict(state=int(state), row=row, col=col, coin_mask=mask, hp=hp)


def trap_check():
    env = Forest(agents.CAP, CONDITIONS["Original"], (3, 3))
    log = []
    for action in (2, 1):
        before = env.state
        step = env.preview(action)
        env.commit(step)
        assert transition(before, action) == (step.state, step.reward, False)
        log.append(dict(action=DIRECTIONS[action], before=unpack(before),
                        after=unpack(env.state), damage=step.damage, reward=step.reward))
    assert [step["damage"] for step in log] == [1, 0]
    assert [step["after"]["hp"] for step in log] == [2, 2]
    assert log[1]["before"] == log[1]["after"]
    assert all(step["reward"] == STEP_COST for step in log)
    return dict(condition="Original", fixture="Start at (3,3) with no coins and three hearts",
                trace=log)


def decision_replay(tables, rows, method, condition, episode):
    name = agents.METHODS[method]
    line, row = next((line, row) for line, row in rows
                     if (row["method"], row["condition"], int(row["seed"]), int(row["episode"]))
                     == (name, condition, SEED, episode))
    table = tables[key(method, SEED)]
    policy = agents.probabilities(name, table)
    cdf = policy.cumsum(axis=1)
    assert {k: str(v) for k, v in trial(cdf, method, SEED, episode, condition,
                                      CONDITIONS[condition]).items()} == row
    start = (int(row["start_row"]), int(row["start_col"]))
    env = Forest(agents.CAP, CONDITIONS[condition], start, int(row["environment_seed"]))
    rng = np.random.default_rng(int(row["action_seed"]))
    trace = []
    while not env.outcome:
        state = env.state
        # Replay the same RNG draw the existing sampler consumes.
        chosen = agents.sample(cdf, state, rng)
        step = env.preview(chosen)
        env.commit(step)
        index = env.steps - 1
        assert "LDRU"[chosen] == row["intended"][index]
        assert "LDRU"[step.executed] == row["executed"][index]
        trace.append(dict(step=env.steps, before=unpack(state), after=unpack(step.state),
                          intended=DIRECTIONS[chosen], executed=DIRECTIONS[step.executed],
                          parameters=table[state].tolist(), probabilities=policy[state].tolist(),
                          reward=step.reward))
    return dict(csv_line=line, policy_key=key(method, SEED), episode_record=row), trace


def planner_check(tables, rows):
    record, trace = decision_replay(tables, rows, 0, "Noisy Dynamics", 3)
    move = next(step for step in trace if step["intended"] != step["executed"])
    state = move["before"]["state"]
    action = DIRECTIONS.index(move["intended"])
    successors, rewards, terminals = model()
    expected = (int(successors[state, action]), float(rewards[state, action]), bool(terminals[state, action]))
    assert expected == transition(state, action)
    actual = transition(state, DIRECTIONS.index(move["executed"]))
    assert actual[:2] == (move["after"]["state"], move["reward"])
    matches = [(line, row) for line, row in read_rows("convergence.csv")
               if row["method"] == "Policy Iteration" and int(row["seed"]) == SEED]
    conv_line, conv = matches[-1]
    assert float(conv["value"]) <= agents.PI_TOL
    return dict(**record, decision=move,
                model_expected=dict(after=unpack(expected[0]), reward=expected[1], terminal=expected[2]),
                convergence_csv_line=conv_line, convergence_record=conv)


def q_check(tables, rows):
    record, trace = decision_replay(tables, rows, 1, "Changed Start", 3)
    move = trace[2]
    q = np.array(move["parameters"])
    tied = np.flatnonzero(q == q.max()).tolist()
    assert len(tied) > 1 and move["intended"] == DIRECTIONS[tied[0]] == move["executed"]
    return dict(**record, decision=move, tied_action_indices=tied)


def reinforce_check(tables, rows):
    for condition in ("Original", "Changed Start", "Noisy Dynamics"):
        for episode in range(1, 101):
            record, trace = decision_replay(tables, rows, 2, condition, episode)
            for move in trace:
                if DIRECTIONS[np.argmax(move["probabilities"])] != move["intended"]:
                    return dict(**record, decision=move)
    raise AssertionError("No sampled decision differed from the largest probability.")


def bonus_check(rows):
    buckets = {seed: [] for seed in agents.SEEDS}
    for _, row in rows:
        if row["method"] == "Q-learning" and row["condition"] == "Changed Start":
            buckets[int(row["seed"])].append(row)
    data = []
    for seed, episodes in buckets.items():
        assert len(episodes) == 100
        successes = sum(int(e["success"]) for e in episodes)
        data.append(dict(seed=seed, episodes=len(episodes), successes=successes,
                         mean_return=mean(float(e["total_return"]) for e in episodes),
                         success_pct=100 * successes / len(episodes)))
    calculated = dict(mean_return=mean(r["mean_return"] for r in data),
                      mean_success_pct=mean(r["success_pct"] for r in data),
                      return_sd=stdev(r["mean_return"] for r in data),
                      success_sd_pp=stdev(r["success_pct"] for r in data))
    line, summary = next((line, row) for line, row in read_rows("summary.csv")
                         if row["method"] == "Q-learning" and row["condition"] == "Changed Start")
    assert all(np.isclose(value, float(summary[k]), atol=1e-12, rtol=0)
               for k, value in calculated.items())
    return dict(method="Q-learning", condition="Changed Start", per_seed=data,
                episodes=sum(r["episodes"] for r in data), successes=sum(r["successes"] for r in data),
                recomputed=calculated, summary_csv_line=line, saved_summary=summary)


class SilentAudio:
    """The logic check does not open a window or require an audio device."""
    def reset(self):
        pass

    def play(self, event):
        pass

    def sync(self, playing):
        pass


def new_start_check(tables):
    demo = Demo(tables, SilentAudio())
    demo.compare = True
    demo.single_step()
    demo.update(MOVE_SECONDS)
    assert [r.env.steps for r in demo.active] == [1, 1, 1]
    event = pg.event.Event(pg.MOUSEBUTTONDOWN, button=1, pos=game.NEW_START.center)
    game.control(demo, event, event.pos)

    def snapshot():
        return [dict(method=name, **unpack(r.env.state), steps=r.env.steps, reward=r.env.reward,
                     outcome=r.env.outcome, trail=r.trail.copy())
                for name, r in zip(agents.METHODS, demo.runners)]

    dropped = snapshot()
    assert demo.label == "Changed Start" and demo.start != START and demo.start in STARTS
    assert not demo.playing and not demo.once
    assert len({id(r.env) for r in demo.runners}) == len({id(r.trail) for r in demo.runners}) == 3
    assert all((r["row"], r["col"]) == demo.start and r["hp"] == MAX_HP and
               r["coin_mask"] == r["steps"] == r["reward"] == 0 and r["outcome"] == "" and
               r["trail"] == [demo.start] for r in dropped)
    # Advance exactly one runner using a genuine action from its frozen policy.
    demo.runners[0].begin()
    demo.runners[0].finish()
    advanced = snapshot()
    assert advanced[0]["steps"] == 1 and advanced[0]["reward"] == STEP_COST
    assert advanced[1:] == dropped[1:]
    return dict(condition=demo.label, training_seed=demo.seed, old_start=START,
                new_start=demo.start, paused=True, independent_environments_and_trails=True,
                after_new_start=dropped, after_policy_iteration_only_moved=advanced)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("verification.json"))
    output = parser.parse_args().output.resolve()
    if output.is_relative_to(RESULTS):
        parser.error("The verification record must stay outside the frozen results folder.")
    rows = read_rows("episodes.csv")
    assert len(rows) == 6000
    with np.load(RESULTS / "frozen_policies.npz", allow_pickle=False) as data:
        tables = dict(data)
    verification = dict(
        attribution="Project verification conducted for the final 12×12 submission.",
        action_order=DIRECTIONS,
        result_sha256={file.name: hashlib.sha256(file.read_bytes()).hexdigest()
                       for file in sorted(RESULTS.iterdir()) if file.is_file()},
        trap=trap_check(), planner=planner_check(tables, rows), q_learning=q_check(tables, rows),
        reinforce=reinforce_check(tables, rows), bonus=bonus_check(rows), new_start=new_start_check(tables),
    )
    output.write_text(json.dumps(verification, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Five project verification tasks passed, including independent New Start. Saved {output}.")


if __name__ == "__main__":
    main()
