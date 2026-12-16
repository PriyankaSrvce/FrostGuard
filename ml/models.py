"""Small PyTorch models and helpers shared by experiments and by scripts/train_models.py."""
import numpy as np, torch
from torch import nn

torch.set_num_threads(4)

class LSTMClassifier(nn.Module):
    def __init__(self, channels, hidden=32):
        super().__init__(); self.lstm = nn.LSTM(channels, hidden, batch_first=True); self.out = nn.Linear(hidden, 1)
    def forward(self, x):
        h, _ = self.lstm(x); return self.out(h[:, -1]).squeeze(-1)

class LSTMAutoencoder(nn.Module):
    def __init__(self, channels, hidden=16):
        super().__init__(); self.enc = nn.LSTM(channels, hidden, batch_first=True); self.dec = nn.LSTM(hidden, hidden, batch_first=True); self.out = nn.Linear(hidden, channels)
    def forward(self, x):
        _, (h, _) = self.enc(x); z = h[-1].unsqueeze(1).repeat(1, x.shape[1], 1); d, _ = self.dec(z); return self.out(d)

def fit_lstm_classifier(S, y, seed, epochs=6, batch=256, lr=2e-3):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    m = LSTMClassifier(S.shape[2]); opt = torch.optim.Adam(m.parameters(), lr=lr)
    pos = max(1.0, (len(y) - y.sum()) / max(1, y.sum())); loss_fn = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(min(pos, 20.0), dtype=torch.float32))
    Xt, yt = torch.tensor(S, dtype=torch.float32), torch.tensor(y, dtype=torch.float32)
    for _ in range(epochs):
        order = rng.permutation(len(yt))
        for i in range(0, len(order), batch):
            idx = order[i:i + batch]; opt.zero_grad(); loss_fn(m(Xt[idx]), yt[idx]).backward(); opt.step()
    return m.eval()

def predict_lstm(m, S, batch=4096):
    out = []
    with torch.no_grad():
        for i in range(0, len(S), batch): out.append(torch.sigmoid(m(torch.tensor(S[i:i + batch], dtype=torch.float32))).numpy())
    return np.concatenate(out) if out else np.zeros(0)

def fit_autoencoder(S, seed, epochs=8, batch=256, lr=3e-3):
    torch.manual_seed(seed); rng = np.random.default_rng(seed)
    m = LSTMAutoencoder(S.shape[2]); opt = torch.optim.Adam(m.parameters(), lr=lr); Xt = torch.tensor(S, dtype=torch.float32)
    for _ in range(epochs):
        order = rng.permutation(len(Xt))
        for i in range(0, len(order), batch):
            b = Xt[order[i:i + batch]]; opt.zero_grad(); ((m(b) - b) ** 2).mean().backward(); opt.step()
    return m.eval()

def reconstruction_error(m, S, batch=4096):
    out = []
    with torch.no_grad():
        for i in range(0, len(S), batch):
            b = torch.tensor(S[i:i + batch], dtype=torch.float32); out.append(((m(b) - b) ** 2).mean((1, 2)).numpy())
    return np.concatenate(out) if out else np.zeros(0)
