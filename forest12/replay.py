"""A shared playback clock with separate simulations and RNGs for each agent."""

import numpy as np

import agents
from environment import Forest, START, decode
from experiment import CONDITIONS, STARTS, action_seed, environment_seed, key, start_for

MOVE_SECONDS = .16


class Runner:
    def __init__(self, table, method, seed, condition, start, noise_seed):
        self.env = Forest(agents.CAP, condition, start, noise_seed)
        self.cdf = agents.probabilities(agents.METHODS[method], table).cumsum(axis=1)
        self.rng = np.random.default_rng(action_seed(method, seed, 1))
        self.pending = None
        self.trail = [start]
        self.facing = 1
        self.last_slip = None
        self.effect_step = None
        self.effect = 0.0

    def begin(self):
        if self.env.outcome or self.pending is not None:
            return
        choice = agents.sample(self.cdf, self.env.state, self.rng)
        self.pending = self.env.preview(choice)
        col = decode(self.pending.state)[1]
        old = decode(self.env.state)[1]
        if old != col:
            self.facing = 1 if col > old else -1

    def finish(self):
        if self.pending is None:
            return ()
        step = self.pending
        self.env.commit(step)
        destination = decode(step.state)[:2]
        if destination != self.trail[-1]:
            self.trail.append(destination)
        if step.executed != step.intended:
            self.last_slip = step
        if step.coins or step.damage:
            self.effect_step = step
            self.effect = .48
        self.pending = None
        return tuple(event for active, event in ((step.coins, "coin"), (step.outcome == "Portal reached", "win"),
                      (step.outcome in ("Timeout", "Defeat"), "timeout")) if active)


class Demo:
    def __init__(self, tables, audio):
        self.tables, self.audio = tables, audio
        self.seed, self.selected, self.compare = agents.SEEDS[0], 0, False
        self.label, self.start, self.show_trails = "Original", START, True
        self.start_rng = np.random.default_rng(202612)
        self.restart()

    @property
    def active(self):
        return self.runners if self.compare else [self.runners[self.selected]]

    def restart(self):
        condition = CONDITIONS[self.label]
        noise = environment_seed(self.seed, 1)
        self.runners = [Runner(self.tables[key(i,self.seed)],i,self.seed,condition,self.start,noise)
                        for i in range(3)]
        self.progress = 0.0
        self.playing = self.once = self.started = False
        self.audio.reset()

    def condition(self, label):
        self.label = label
        self.start = start_for(CONDITIONS[label], environment_seed(self.seed, 1))
        self.restart()

    def new_start(self):
        self.label = "Changed Start"
        choices = [cell for cell in STARTS if cell != self.start]
        self.start = choices[int(self.start_rng.integers(len(choices)))]
        self.restart()

    def toggle(self):
        if self.once or all(run.env.outcome for run in self.active):
            return
        self.playing = not self.playing
        self.audio.sync(self.playing)
        if self.playing:
            self.start_sound()

    def start_sound(self):
        if not self.started:
            self.started = True
            self.audio.play("start")

    def single_step(self):
        if self.playing or self.once or all(run.env.outcome for run in self.active):
            return
        self.once = True
        self.start_sound()

    def update(self, dt):
        for runner in self.active:
            runner.effect = max(0, runner.effect - dt)
        if not (self.playing or self.once):
            return
        for runner in self.active:
            runner.begin()
        self.progress += dt / MOVE_SECONDS
        if self.progress >= 1:
            sounds = {sound for runner in self.active for sound in runner.finish()}
            for sound in ("coin", "win", "timeout"):
                if sound in sounds:
                    self.audio.play(sound)
            self.progress = 0
            self.once = False
            if all(run.env.outcome for run in self.active):
                self.playing = False
                self.audio.sync(False)
