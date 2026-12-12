"""Tabular versions of the three Treasure Trail agents, scaled to the HP state."""

import numpy as np

from environment import MAX_HP, N_ACTIONS, N_STATES, START, encode, model

METHODS = ("Policy Iteration", "Q-learning", "REINFORCE")
SEEDS = (11, 22, 33, 44, 55)
GAMMA, ALPHA_Q, ALPHA_RE = .99, .20, .03
EPISODES, DECAY, EPSILON_END = 2000, 1200, .05
CAP, PI_TOL = 80, 1e-8


def sample(cdf, state, rng):
    return min(int(np.searchsorted(cdf[state], rng.random(), side="right")), N_ACTIONS-1)


def softmax(logits):
    e = np.exp(logits - logits.max(axis=1, keepdims=True))
    return e / e.sum(axis=1, keepdims=True)


def probabilities(method, table):
    if method == METHODS[0]:
        return table
    if method == METHODS[1]:
        return np.eye(N_ACTIONS)[table.argmax(axis=1)]
    return softmax(table)


def policy_iteration(seed):
    nxt, rewards, terminal = model()
    discount = GAMMA * ~terminal
    rng = np.random.default_rng(seed)
    policy = rng.dirichlet(np.ones(N_ACTIONS), size=N_STATES)
    values = np.zeros(N_STATES)
    history, sweeps = [], 0
    for _ in range(100):
        while True:
            updated = (policy * (rewards + discount * values[nxt])).sum(axis=1)
            sweeps += 1
            if np.max(np.abs(updated - values)) < PI_TOL:
                values = updated
                break
            values = updated
        scores = rewards + discount * values[nxt]
        best = scores.max(axis=1)
        improved = np.eye(N_ACTIONS)[(scores >= best[:, None] - PI_TOL).argmax(axis=1)]
        history.append((float(np.max(np.abs(best-values))), sweeps))
        if np.array_equal(policy, improved):
            return policy, history
        policy = improved
    raise RuntimeError("Policy improvement did not converge")


def q_learning(seed):
    nxt, rewards, terminal = model()
    rng = np.random.default_rng(seed)
    table = np.zeros((N_STATES, N_ACTIONS))
    history = []
    start = encode(*START, 0, MAX_HP)
    for episode in range(EPISODES):
        epsilon = max(EPSILON_END, 1 - episode * (1-EPSILON_END) / DECAY)
        state, total = start, 0.0
        for step in range(1, CAP+1):
            action = (int(rng.integers(N_ACTIONS)) if rng.random() < epsilon
                      else int(table[state].argmax()))
            successor, reward = nxt[state, action], rewards[state, action]
            target = reward
            if not terminal[state, action]:
                target += GAMMA * table[successor].max()
            table[state, action] += ALPHA_Q * (target - table[state, action])
            total += reward
            if terminal[state, action]:
                break
            state = successor
        history.append((total, step))
    return table, history


def reinforce(seed):
    nxt, rewards, terminal = model()
    rng = np.random.default_rng(seed)
    logits = np.zeros((N_STATES, N_ACTIONS))
    history = []
    start = encode(*START, 0, MAX_HP)
    discounts = GAMMA ** np.arange(CAP)
    for _ in range(EPISODES):
        policy = softmax(logits)
        cdf = policy.cumsum(axis=1)
        state = start
        states, actions, earned = [], [], []
        for _ in range(CAP):
            action = sample(cdf, state, rng)
            states.append(state)
            actions.append(action)
            earned.append(rewards[state, action])
            if terminal[state, action]:
                break
            state = nxt[state, action]
        returns = np.empty(len(states))
        running = 0.0
        for t in range(len(states)-1, -1, -1):
            running = earned[t] + GAMMA * running
            returns[t] = running
        scores = -policy[states]
        scores[np.arange(len(states)), actions] += 1
        weights = ALPHA_RE * discounts[:len(states)] * returns
        np.add.at(logits, states, weights[:, None] * scores)
        history.append((sum(earned), len(states)))
    return logits, history
