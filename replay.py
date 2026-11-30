"""Animate one saved policy action at a time and commit it on arrival."""

import numpy as np

import agents
import art
from environment import EVAL_CAP, TreasureTrail, decode, transition

STEP_SECONDS = 0.49
MOVE_SECONDS = 0.32
COIN_EFFECT_SECONDS = 0.48
PORTAL_GLOW_SECONDS = 0.98
TIMEOUT_EFFECT_SECONDS = 0.65


class Replay:
    def __init__(self, audio, seed=322):
        self.audio = audio
        self.env = TreasureTrail(EVAL_CAP)
        self.rng = np.random.default_rng(seed)
        self.selected = 1
        self.trail_visible = False
        with np.load(agents.POLICIES_FILE) as saved:
            self.policies = [
                agents.action_probabilities(method, saved[agents.policy_key(method, policy_seed)])
                for method, policy_seed in zip(agents.METHODS, (None, agents.DEMO_SEED, agents.DEMO_SEED))
            ]
        self.restart()

    @property
    def finished(self):
        return self.env.terminated or self.env.truncated

    def restart(self):
        start = self.env.reset()
        self.audio.reset()
        self.playing = self.single_step = self.round_started = False
        self.pending_action = None
        self.elapsed = STEP_SECONDS - MOVE_SECONDS
        self.coin_cell = decode(start)[:2]
        self.origin = self.target = art.cell_center(*self.coin_cell)
        self.facing = 1
        self.reward = 0.0
        self.footprints = []
        self.coin_effect = self.finish_effect = 0.0
        self.coin_index = None

    def select(self, index):
        if index != self.selected:
            self.selected = index
            self.restart()

    def start_round(self):
        if not self.round_started:
            self.round_started = True
            self.audio.play("start")

    def toggle(self):
        if self.finished or self.single_step:
            return
        self.playing = not self.playing
        self.audio.sync(self.playing)
        if self.playing:
            self.start_round()

    def step_once(self):
        if self.playing or self.single_step or self.finished:
            return
        self.single_step = True
        self.start_round()
        if self.pending_action is None:
            # A manual step skips the idle gap but uses the same movement timing.
            self.elapsed = STEP_SECONDS - MOVE_SECONDS

    def advance(self, dt):
        self.coin_effect = max(0.0, self.coin_effect - dt)
        self.finish_effect = max(0.0, self.finish_effect - dt)
        if not (self.playing or self.single_step):
            return

        self.elapsed += dt
        if self.pending_action is None and self.elapsed >= STEP_SECONDS - MOVE_SECONDS:
            self.pending_action = agents.select_action(self.policies[self.selected],
                                                       self.env.state, self.rng)
            next_state, _, _ = transition(self.env.state, self.pending_action)
            self.origin = art.cell_center(*decode(self.env.state)[:2])
            self.target = art.cell_center(*decode(next_state)[:2])
            if self.target[0] != self.origin[0]:
                self.facing = 1 if self.target[0] > self.origin[0] else -1

        if self.elapsed >= STEP_SECONDS:
            self.finish_move()

    def finish_move(self):
        old_row, old_col, old_mask = decode(self.env.state)
        state, reward, reached_goal, timed_out = self.env.step(self.pending_action)
        row, col, mask = decode(state)
        self.reward += reward
        if (row, col) != (old_row, old_col):
            self.footprints.append((row, col, row-old_row, col-old_col))
        if mask != old_mask:
            self.coin_effect = COIN_EFFECT_SECONDS
            self.coin_cell = row, col
            self.coin_index = (mask ^ old_mask).bit_length() - 1
            self.audio.play("coin")

        self.pending_action = None
        self.single_step = False
        self.elapsed -= STEP_SECONDS
        self.origin = self.target
        if reached_goal or timed_out:
            self.playing = False
            self.audio.sync(False)
            self.finish_effect = PORTAL_GLOW_SECONDS if reached_goal else TIMEOUT_EFFECT_SECONDS
            self.audio.play("win" if reached_goal else "timeout")

    def explorer_pose(self):
        moving = self.pending_action is not None and self.origin != self.target
        progress = 0.0
        if moving:
            progress = min(1, (self.elapsed - (STEP_SECONDS - MOVE_SECONDS)) / MOVE_SECONDS)
        eased = progress * progress * (3 - 2 * progress)
        x = self.origin[0] + (self.target[0] - self.origin[0]) * eased
        y = self.origin[1] + (self.target[1] - self.origin[1]) * eased
        return x, y, progress, self.facing, moving
