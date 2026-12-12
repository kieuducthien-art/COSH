"""Replay transitions at trip decision points, including interrupted picks."""
from collections import deque
from random import Random

from .features import encode
from .model import DoubleDQN


def train(episodes, config, *, policy="Double-DQN", history=None):
    model = DoubleDQN(config["seed"])
    random = Random(config["seed"])
    replay = deque(maxlen=3000)
    params = config["dqn"]
    for number, env in enumerate(episodes):
        choices = env.actions()
        while choices:
            x = encode(env, choices)
            epsilon = max(.08, 1 - number / config["explore_episodes"])
            i = random.randrange(len(choices)) if random.random() < epsilon else model.scores(x).argmax()
            before = env.score
            env.execute(choices[i], policy)
            choices = env.actions()
            next_x = encode(env, choices) if choices else []
            replay.append((x[i], (env.score - before) / 100, next_x))
            if len(replay) >= params["batch_size"]:
                for _ in range(3):
                    batch = random.sample(replay, params["batch_size"])
                    model.learn(batch, params["gamma"], params["learning_rate"])
                    if model.updates % 50 == 0:
                        model.sync()
        if history is not None:
            history.append(dict(episode=number+1, seed=env.case.seed, width=env.grid.cols,
                                policy=policy, updates=model.updates, status=env.status,
                                net=round(env.score, 4), ticks=env.tick, expanded=env.expanded))
    return model
