"""Small shared Q(s, candidate) network and a lagged Double-DQN target."""
import numpy as np

from .features import FEATURES


class DoubleDQN:
    def __init__(self, seed=17, hidden=48, inputs=len(FEATURES)):
        rng = np.random.default_rng(seed)
        self.online = [rng.normal(0, .22, (inputs, hidden)), np.zeros(hidden),
                       rng.normal(0, .15, hidden), np.zeros(1)]
        self.sync()
        self.m = [np.zeros_like(p) for p in self.online]
        self.v = [np.zeros_like(p) for p in self.online]
        self.updates = 0

    def sync(self):
        self.target = [p.copy() for p in self.online]

    def scores(self, x, *, target=False):
        w, b, out, bias = self.target if target else self.online
        return np.maximum(0, x @ w + b) @ out + bias

    def bootstrap(self, candidates):
        # Online selects the next action. The frozen network evaluates that action.
        if len(candidates) == 0:
            return 0.
        choice = self.scores(candidates).argmax()
        return self.scores(candidates[choice:choice+1], target=True)[0]

    def learn(self, batch, gamma, rate):
        x = np.stack([e[0] for e in batch])
        y = np.array([reward + gamma * self.bootstrap(next_x)
                      for _, reward, next_x in batch])
        w, b, out, bias = self.online
        hidden = np.maximum(0, x @ w + b)
        error = hidden @ out + bias - y
        delta = np.clip(error, -1, 1) / len(batch)
        dh = delta[:, None] * out * (hidden > 0)
        gradients = (x.T @ dh, dh.sum(axis=0), hidden.T @ delta, delta.sum())
        self.updates += 1
        for p, grad, m, v in zip(self.online, gradients, self.m, self.v):
            m[:] = .9 * m + .1 * grad
            v[:] = .999 * v + .001 * grad ** 2
            p -= rate * (m / (1 - .9 ** self.updates)) / (
                np.sqrt(v / (1 - .999 ** self.updates)) + 1e-8)

    def save(self, path):
        np.savez(path, *self.online)

    @classmethod
    def load(cls, path):
        with np.load(path, allow_pickle=False) as data:
            model = cls(hidden=len(data["arr_1"]), inputs=data["arr_0"].shape[0])
            model.online = [data[f"arr_{i}"] for i in range(4)]
        model.sync()
        return model
