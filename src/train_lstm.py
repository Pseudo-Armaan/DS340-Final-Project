"""
Step 13b: sequence model (a small GRU, the "LSTM" of the plan) on each pair's last 24
months of features, in order.

Two versions, both fine-tuned on y_label and scored by the same code as every other model
(src/train_gbm.py: Scorer):
    lstm        pretrained on y_signal (thousands of positives), then fine-tuned on y_label
    lstm_nopre  trained on y_label only (same architecture, same seed, same data)
Pretraining uses only y_signal rows from the split's FIT window (months <= Dec Y-3), so
it never sees a label, nor anything from the calib or test years.

Sequence of a row at month m: the pair's rows at m-23 .. m (rows of other pairs are
zero-padded and flagged by a mask channel). pair_month_full has a row for every month
in which the pair has >= 1 case, so rows are consecutive months except where the count
fell back to 0.

Inputs are standardised with the mean / sd of the FIRST split's fit rows (2015-2016), so
no later data shapes the scaling of any model.
"""

import numpy as np
import pandas as pd

from src import config

SEQ_LEN = 24
SEQ_FEATS = ["log_a", "log_drug_n", "log_event_n", "drug_share", "event_share", "log_prr",
             "log_prr_lo", "log_ror_lo", "log_chi2", "is_signal", "share_serious", "share_hp",
             "share_consumer", "drug_n_events", "drug_n_signals", "gnn_score"]
HIDDEN, BATCH, LR = 32, 512, 1e-3
PRETRAIN_EPOCHS, MAX_EPOCHS, PATIENCE = 3, 8, 2
PREDICT_CHUNK = 200_000


def seq_feats(feats: list[str]) -> list[str]:
    return [f for f in SEQ_FEATS if f in feats]


def windows_of(X: np.ndarray, pair: np.ndarray, pos: np.ndarray) -> np.ndarray:
    """(len(pos), SEQ_LEN, F+1): the SEQ_LEN rows ending at each position, same pair only.

    X: (n, F) features of a frame sorted by pair then month; pair: (n,) pair codes.
    The last channel is 1 where the step belongs to the pair, 0 for padding.
    """
    offs = np.arange(-SEQ_LEN + 1, 1)
    idx = pos[:, None] + offs[None, :]
    ok = idx >= 0
    idx_c = np.where(ok, idx, 0)
    ok &= pair[idx_c] == pair[pos][:, None]
    out = np.where(ok[:, :, None], X[idx_c], 0.0)
    return np.concatenate([out, ok[:, :, None]], axis=2).astype(np.float32)


def raw_matrix(df: pd.DataFrame, feats: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """(features as float32 with NaN, pair codes). df must be sorted by pair, then month."""
    X = df[feats].to_numpy(dtype=np.float32)
    pair = df.groupby(["ingredient", "level", "event"], sort=False).ngroup().to_numpy()
    return X, pair


class Scaler:
    def __init__(self, X: np.ndarray):
        self.mu = np.nanmean(X, axis=0)
        sd = np.nanstd(X, axis=0)
        self.sd = np.where(sd > 0, sd, 1.0)
        self.mu = np.nan_to_num(self.mu)

    def __call__(self, X: np.ndarray) -> np.ndarray:
        return np.nan_to_num((X - self.mu) / self.sd).astype(np.float32)

    def windows(self, raw: np.ndarray) -> np.ndarray:
        """Scale stored raw windows (n, L, F+1); padded steps stay exactly 0, as in predict."""
        f = raw.shape[2] - 1
        mask = raw[:, :, f:].astype(np.float32)
        return np.concatenate([self(raw[:, :, :f].astype(np.float32)) * mask, mask], axis=2)


def _net(n_in: int):
    import torch

    class Net(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.gru = torch.nn.GRU(n_in, HIDDEN, batch_first=True)
            self.signal_head = torch.nn.Linear(HIDDEN, 1)
            self.label_head = torch.nn.Linear(HIDDEN, 1)

        def forward(self, x, head="label"):
            _, h = self.gru(x)
            return getattr(self, f"{head}_head")(h[-1]).squeeze(-1)

    return Net()


def _batches(n, rng, shuffle=True):
    order = rng.permutation(n) if shuffle else np.arange(n)
    for i in range(0, n, BATCH):
        yield order[i:i + BATCH]


def _logits(net, seqs, head):
    import torch

    out = []
    with torch.no_grad():
        for i in range(0, len(seqs), 8192):
            out.append(net(torch.from_numpy(seqs[i:i + 8192]), head).numpy())
    return np.concatenate(out) if out else np.zeros(0)


def _train(net, head, seqs, y, w, epochs, rng, val=None):
    """Weighted BCE; with val=(seqs, y, w) keeps the epoch with the lowest weighted val log-loss."""
    import torch

    params = list(net.gru.parameters()) + list(getattr(net, f"{head}_head").parameters())
    opt = torch.optim.Adam(params, lr=LR)
    w = w / w.mean()
    best, best_state, bad = -np.inf, None, 0
    for _ in range(epochs):
        net.train()
        for b in _batches(len(seqs), rng):
            x = torch.from_numpy(seqs[b])
            loss = torch.nn.functional.binary_cross_entropy_with_logits(
                net(x, head), torch.from_numpy(y[b].astype(np.float32)),
                weight=torch.from_numpy(w[b].astype(np.float32)))
            opt.zero_grad()
            loss.backward()
            opt.step()
        if val is None:
            continue
        net.eval()
        vs, vy, vw = val
        z = torch.from_numpy(_logits(net, vs, head))
        score = -float(torch.nn.functional.binary_cross_entropy_with_logits(
            z, torch.from_numpy(vy.astype(np.float32)), weight=torch.from_numpy((vw / vw.mean()).astype(np.float32))))
        if score > best:
            best, bad = score, 0
            best_state = {k: v.clone() for k, v in net.state_dict().items()}
        else:
            bad += 1
            if bad >= PATIENCE:
                break
    if best_state is not None:
        net.load_state_dict(best_state)
    return net


def pretrain(seqs, y, w, seed=config.RANDOM_SEED):
    """GRU + signal head trained on y_signal. Returns the state dict."""
    import torch

    torch.manual_seed(seed)
    net = _net(seqs.shape[2])
    _train(net, "signal", seqs, y, w, PRETRAIN_EPOCHS, np.random.default_rng(seed))
    return net.state_dict()


def finetune(fit, cal, init_state=None, seed=config.RANDOM_SEED):
    """fit / cal: (seqs, y, w). init_state: pretrained weights or None."""
    import torch

    torch.manual_seed(seed)
    net = _net(fit[0].shape[2])
    if init_state is not None:
        net.load_state_dict(init_state)
    _train(net, "label", *fit, MAX_EPOCHS, np.random.default_rng(seed),
           val=cal if cal is not None and cal[1].sum() >= 5 else None)
    net.eval()
    return net


class LSTMModel:
    """Adapter for the shared Scorer: probability for rows `pos` of a sorted frame `df`."""

    def __init__(self, net, scaler: Scaler, feats: list[str]):
        # Training weights are normalised to mean 1, which only rescales the loss, so
        # sigmoid(logit) is on the weighted (= population) scale, like the trees.
        self.net, self.scaler, self.feats = net, scaler, feats

    def predict(self, sub: pd.DataFrame, df: pd.DataFrame, pos: np.ndarray, ctx: dict) -> np.ndarray:
        key = ("lstm_X", id(self.scaler))
        if key not in ctx:
            X, pair = raw_matrix(df, self.feats)
            ctx[key] = (self.scaler(X), pair)
        X, pair = ctx[key]
        out = []
        for i in range(0, len(pos), PREDICT_CHUNK):
            out.append(_logits(self.net, windows_of(X, pair, pos[i:i + PREDICT_CHUNK]), "label"))
        z = np.concatenate(out) if out else np.zeros(0)
        return 1.0 / (1.0 + np.exp(-z))
