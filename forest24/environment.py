"""Pure deterministic rules for the 24 by 24 forest."""

from collections import deque
from functools import lru_cache
from typing import NamedTuple

import numpy as np

SIZE, MAX_HP = 24, 3
START, GOAL = (2, 2), (20, 21)
COINS = ((4, 8), (19, 15))
MOVES = ((0, -1), (1, 0), (0, 1), (-1, 0))
DIRECTIONS = ("Left", "Down", "Right", "Up")
N_ACTIONS, N_STATES = 4, SIZE * SIZE * 4 * (MAX_HP + 1)
STEP_COST, COIN_BONUS, GOAL_BONUS, DEFEAT_COST = -.25, 4, 10, -10


def forest_map():
    grid = [["."] * SIZE for _ in range(SIZE)]
    for col, openings in ((5, {2, 8, 9, 15, 21}), (11, {4, 8, 14, 21}),
                          (17, {0, 11, 19, 22})):
        for row in range(SIZE):
            if row not in openings:
                grid[row][col] = "T" if row % 3 else "R"
    for row, col in ((3, 14), (5, 3), (6, 7), (7, 20), (9, 13), (10, 8),
                     (11, 21), (12, 2), (14, 19), (16, 8), (16, 14), (18, 3),
                     (20, 8), (21, 13), (21, 20), (22, 4), (23, 15)):
        grid[row][col] = "R"
    for row, col in ((8, 5), (4, 11), (11, 17), (19, 17), (3, 18), (7, 12),
                     (12, 14), (15, 8), (17, 16), (19, 18), (20, 19)):
        grid[row][col] = "^"
    for cell, label in zip((START, GOAL, *COINS), "SGAB"):
        grid[cell[0]][cell[1]] = label
    return tuple("".join(row) for row in grid)


MAP = forest_map()


def encode(row, col, coins, hp):
    return ((row * SIZE + col) * 4 + coins) * (MAX_HP + 1) + hp


def decode(state):
    position_mask, hp = divmod(state, MAX_HP + 1)
    position, coins = divmod(position_mask, 4)
    row, col = divmod(position, SIZE)
    return row, col, coins, hp


def transition(state, action):
    """One deterministic successor. HP and coin state change only on entry."""
    row, col, mask, hp = decode(state)
    if hp == 0 or (row, col) == GOAL or MAP[row][col] in "RT":
        return state, 0.0, True
    dr, dc = MOVES[action]
    nr, nc = row + dr, col + dc
    reward = STEP_COST
    if 0 <= nr < SIZE and 0 <= nc < SIZE and MAP[nr][nc] not in "RT":
        row, col = nr, nc
        tile = MAP[row][col]
        if tile == "^":
            hp -= 1
        if tile in "AB":
            bit = 1 if tile == "A" else 2
            if not mask & bit:
                mask |= bit
                reward += COIN_BONUS
        if hp == 0:
            reward += DEFEAT_COST
        if (row, col) == GOAL:
            reward += GOAL_BONUS
    return encode(row, col, mask, hp), reward, hp == 0 or (row, col) == GOAL


@lru_cache(maxsize=1)
def model():
    """One integer successor, reward, and terminal flag per state and action."""
    next_states = np.empty((N_STATES, N_ACTIONS), dtype=np.int32)
    rewards = np.empty_like(next_states, dtype=np.float64)
    terminal = np.empty_like(next_states, dtype=bool)
    for state in range(N_STATES):
        for action in range(N_ACTIONS):
            next_states[state, action], rewards[state, action], terminal[state, action] = transition(state, action)
    return next_states, rewards, terminal


def route(require_both=False, safe=False):
    start = encode(*START, 0, MAX_HP)
    queue = deque([(start, "")])
    seen = {start}
    while queue:
        state, path = queue.popleft()
        row, col, mask, hp = decode(state)
        if (row, col) == GOAL and (not require_both or mask == 3):
            return path
        if (row, col) == GOAL:
            continue
        for action in range(N_ACTIONS):
            candidate, _, _ = transition(state, action)
            new_hp = decode(candidate)[3]
            if candidate not in seen and new_hp and (not safe or new_hp == MAX_HP):
                seen.add(candidate)
                queue.append((candidate, path + "LDRU"[action]))
    raise ValueError("No playable route")


def valid_starts():
    """Safe floor connected to the original start without crossing a trap or the exit."""
    pending, seen = [START], {START}
    for row, col in pending:
        for dr, dc in MOVES:
            r, c = row + dr, col + dc
            if (0 <= r < SIZE and 0 <= c < SIZE and (r, c) not in seen
                    and MAP[r][c] not in "RT^G"):
                seen.add((r, c))
                pending.append((r, c))
    return tuple(sorted(seen - set(COINS)))


class Step(NamedTuple):
    state: int
    reward: float
    outcome: str
    intended: int
    executed: int
    damage: int
    coins: int


class Forest:
    def __init__(self, cap, condition, start=START, noise_seed=0):
        self.cap, self.condition = cap, condition
        self.state = encode(*start, 0, MAX_HP)
        self.steps, self.reward, self.outcome = 0, 0.0, ""
        rng = np.random.default_rng(noise_seed)
        # Indexed by step so the same event/offset stream is shared across agents.
        self.slips = rng.random(cap) < condition["slip_probability"]
        self.offsets = rng.integers(1, N_ACTIONS, size=cap)

    def preview(self, intended):
        executed = intended
        if self.slips[self.steps]:
            executed = int((intended + self.offsets[self.steps]) % N_ACTIONS)
        state, reward, _ = transition(self.state, executed)
        _, _, old_mask, old_hp = decode(self.state)
        row, col, mask, hp = decode(state)
        coins = (mask ^ old_mask).bit_count()
        reward += coins * (self.condition["coin_bonus"] - COIN_BONUS)
        outcome = ("Defeat" if hp == 0 else "Portal reached" if (row, col) == GOAL
                   else "Timeout" if self.steps + 1 == self.cap else "")
        return Step(state, reward, outcome, intended, executed, old_hp - hp, coins)

    def commit(self, step):
        self.state, self.outcome = step.state, step.outcome
        self.steps += 1
        self.reward += step.reward
