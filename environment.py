"""Deterministic grid rules shared by the planner, training and the game."""

MAP = (
    "S...R.",
    ".RR...",
    ".....G",
    ".AR.T.",
    "..R...",
    "B...R.",
)
SIZE = len(MAP)
COIN_BITS = {"A": 1, "B": 2}
N_MASKS = 1 << len(COIN_BITS)
N_STATES = N_MASKS * SIZE * SIZE
MOVES = ((0, -1), (1, 0), (0, 1), (-1, 0))
N_ACTIONS = len(MOVES)
STEP_COST = -0.25
COIN_BONUS = 4
GOAL_BONUS = 10
EVAL_CAP = 60


def locate(symbol):
    return next((r, row.index(symbol)) for r, row in enumerate(MAP) if symbol in row)


START, GOAL = (locate(symbol) for symbol in "SG")
COINS = tuple(locate(symbol) for symbol in COIN_BITS)


def encode(row, col, coin_mask):
    """Four IDs per cell encode neither coin, A only, B only, or both."""
    return N_MASKS * (row * SIZE + col) + coin_mask


def decode(state):
    cell, coin_mask = divmod(state, N_MASKS)
    row, col = divmod(cell, SIZE)
    return row, col, coin_mask


def transition(state, action):
    """Return next state, reward and true termination for one MDP action."""
    row, col, coin_mask = decode(state)
    if (row, col) == GOAL:
        return state, 0.0, True
    if MAP[row][col] in "RT":
        return state, 0.0, False  # Unreachable table rows for blocked cells.

    dr, dc = MOVES[action]
    new_row, new_col = row + dr, col + dc
    if (0 <= new_row < SIZE and 0 <= new_col < SIZE
            and MAP[new_row][new_col] not in "RT"):
        row, col = new_row, new_col

    reward = STEP_COST
    coin_bit = COIN_BITS.get(MAP[row][col], 0)
    if coin_bit and not (coin_mask & coin_bit):
        reward += COIN_BONUS
        coin_mask |= coin_bit
    terminated = (row, col) == GOAL
    if terminated:
        reward += GOAL_BONUS
    return encode(row, col, coin_mask), reward, terminated


def transition_model():
    """One probability-one outcome per state/action, in the lab's P format."""
    return [
        [[(1.0, *transition(state, action))] for action in range(N_ACTIONS)]
        for state in range(N_STATES)
    ]


class TreasureTrail:
    """Optional time limit for evaluation and playback."""

    def __init__(self, max_steps=None):
        self.max_steps = max_steps
        self.reset()

    def reset(self):
        self.state = encode(*START, 0)
        self.steps = 0
        self.terminated = self.truncated = False
        return self.state

    def step(self, action):
        if self.terminated or self.truncated:
            return self.state, 0.0, self.terminated, self.truncated
        if not 0 <= action < N_ACTIONS:
            raise ValueError(f"Invalid action {action}")
        self.state, reward, self.terminated = transition(self.state, action)
        self.steps += 1
        self.truncated = (not self.terminated and self.max_steps is not None
                          and self.steps >= self.max_steps)
        return self.state, reward, self.terminated, self.truncated
