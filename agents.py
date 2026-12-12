"""Three tabular algorithms with a common discounted start-state objective."""

from pathlib import Path

import numpy as np

from environment import N_ACTIONS, N_STATES, TreasureTrail, transition_model

GAMMA = 0.95
TOLERANCE = 1e-9
TIE_ATOL = 1e-8
EPISODES = 2000
SEEDS = (11, 22, 33)
DEMO_SEED = SEEDS[0]
Q_ALPHA = 0.20
EPSILON_START = 1.0
EPSILON_END = 0.05
EPSILON_DECAY = 1200
REINFORCE_ALPHA = 0.03

POLICIES_FILE = Path(__file__).resolve().parent / "results" / "policies.npz"
METHODS = ("Policy Iteration", "Q-learning", "REINFORCE")


def policy_key(method, seed):
    key = method.lower().replace(" ", "_").replace("-", "_")
    return key if seed is None else f"{key}_{seed}"


def softmax(preferences):
    exp = np.exp(preferences - np.max(preferences, axis=-1, keepdims=True))
    return exp / exp.sum(axis=-1, keepdims=True)


def action_probabilities(method, parameters):
    """Interpret the planner matrix, Q-values or REINFORCE preferences."""
    expected = (N_STATES, N_ACTIONS)
    if parameters.shape != expected:
        raise ValueError(f"{method} has table shape {parameters.shape}, expected {expected}. "
                         "Run python main.py to regenerate the saved policies.")
    if method == "Policy Iteration":
        return parameters
    if method == "Q-learning":
        return np.eye(N_ACTIONS)[np.argmax(parameters, axis=1)]
    return softmax(parameters)


def select_action(probabilities, state, rng):
    return int(rng.choice(N_ACTIONS, p=probabilities[state]))


def action_value(outcomes, values):
    total = 0.0
    for probability, next_state, reward, terminal in outcomes:
        continuation = 0.0 if terminal else GAMMA * values[next_state]
        total += probability * (reward + continuation)
    return total


def policy_iteration(initial_policy=None):
    model = transition_model()
    values = np.zeros(N_STATES)
    policy = np.full((N_STATES, N_ACTIONS), 1 / N_ACTIONS)
    if initial_policy is not None:
        policy = initial_policy.copy()
    history = []
    for iteration in range(1, 101):
        for sweeps in range(1, 2001):
            updated = np.zeros_like(values)
            for state, actions in enumerate(model):
                for action, outcomes in enumerate(actions):
                    updated[state] += policy[state, action] * action_value(outcomes, values)
            delta = float(np.max(np.abs(updated - values)))
            values = updated
            if delta < TOLERANCE:
                break
        else:
            raise RuntimeError("Policy evaluation did not converge")

        improved = np.zeros_like(policy)
        residual = 0.0
        for state, actions in enumerate(model):
            scores = np.array([action_value(outcomes, values) for outcomes in actions])
            best = float(scores.max())
            # First action within tolerance gives reproducible tie handling.
            action = np.flatnonzero(scores >= best - TIE_ATOL)[0]
            improved[state, action] = 1.0
            residual = max(residual, abs(best - values[state]))
        changed = int(np.any(improved != policy, axis=1).sum())
        history.append({"iteration": iteration, "sweeps": sweeps, "evaluation_delta": delta,
                        "optimality_residual": residual, "changed_rows": changed})
        if changed == 0:
            return policy, history
        policy = improved
    raise RuntimeError("Policy iteration did not stabilize")


def q_target(reward, terminated, next_values):
    return reward if terminated else reward + GAMMA * np.max(next_values)


def q_learning(seed):
    rng = np.random.default_rng(seed)
    env = TreasureTrail()
    table = np.zeros((N_STATES, N_ACTIONS))
    history = []
    for episode in range(EPISODES):
        fraction = min(episode / EPSILON_DECAY, 1)
        epsilon = EPSILON_START + fraction * (EPSILON_END - EPSILON_START)
        state = env.reset()
        reward_sum = 0.0
        while not env.terminated:
            action = int(np.argmax(table[state]))
            if rng.random() < epsilon:
                action = int(rng.integers(N_ACTIONS))
            next_state, reward, terminated, _ = env.step(action)
            target = q_target(reward, terminated, table[next_state])
            table[state, action] += Q_ALPHA * (target - table[state, action])
            reward_sum += reward
            state = next_state
        history.append((reward_sum, env.steps))
    return table, history


def reinforce_gradient(trajectory, probabilities):
    gradient = np.zeros_like(probabilities)
    return_to_go = 0.0
    for t in range(len(trajectory) - 1, -1, -1):
        state, action, reward = trajectory[t]
        return_to_go = reward + GAMMA * return_to_go
        # The score of log pi is one_hot(action) minus the sampling probabilities.
        score = -probabilities[state].copy()
        score[action] += 1.0
        gradient[state] += GAMMA ** t * return_to_go * score
    return gradient


def reinforce(seed):
    rng = np.random.default_rng(seed)
    env = TreasureTrail()
    preferences = np.zeros((N_STATES, N_ACTIONS))
    history = []
    for _ in range(EPISODES):
        probabilities = softmax(preferences)
        state = env.reset()
        trajectory = []
        reward_sum = 0.0
        while not env.terminated:
            action = select_action(probabilities, state, rng)
            next_state, reward, _, _ = env.step(action)
            trajectory.append((state, action, reward))
            state = next_state
            reward_sum += reward
        # Update once, after evaluating every score with the rollout policy.
        preferences += REINFORCE_ALPHA * reinforce_gradient(trajectory, probabilities)
        history.append((reward_sum, env.steps))
    return preferences, history
