"""Phase 7, stage A: a rate-model stand-in for the spiking model (plan section 5).

Each neuron's firing rate is the LIF rate for the mean and variance of its
input, solved to a fixed point over the network:

  mu_i      = tau_s * sum_j w_ij r_j  +  bg_i * tau_m * r_bg * w_bg         (mV above rest)
  sigma_i^2 = K_syn * sum_j w_ij^2 r_j + bg_i * r_bg * w_bg^2 * tau_m / 2   (mV^2)
  r_i       = phi(mu_i, sigma_i)

w_ij is the kick to g (mV) per presynaptic spike, r in kHz (1/ms), tau_s = 5 ms,
tau_m = 20 ms. K_syn = integral of the squared PSP for a unit kick:
(tau_s / (tau_s - tau_m))^2 * (tau_s / 2 + tau_m / 2 - 2 tau_s tau_m / (tau_s + tau_m))
= 0.5 ms. Background kicks go straight to v, so their PSP is w e^(-t / tau_m).

phi is the Siegert formula (diffusion approximation) with threshold 7 mV
above rest, reset at rest, refractory period 2.2 ms and the Fourcaud-Brunel
shift for synaptic filtering (both bounds + alpha/2 * sqrt(tau_s / tau_m) * sigma,
alpha = sqrt(2) * |zeta(1/2)|). Stimulated neurons fire at the stimulus rate
(each of Shiu's input events forces a spike).

This is a stand-in, not the model being scored. It's used only if, at Shiu's
weights, it gives the spiking model's class on at least 90% of train rows
(the gate in plan section 5, comparing against spiking-model predictions,
never against outcomes): scripts/phase7_surrogate_gate.py.
"""
from __future__ import annotations

import math

import numpy as np
import scipy.sparse as sp
from scipy.special import erfcx

from sim_fast import PARAMS, Network

TAU_S = PARAMS["tau"]
TAU_M = PARAMS["t_mbr"]
THETA = PARAMS["v_th"] - PARAMS["v_0"]          # 7 mV
V_RESET = PARAMS["v_rst"] - PARAMS["v_0"]       # 0 mV
T_REF = PARAMS["t_rfc"]
K_SYN = (TAU_S / (TAU_S - TAU_M)) ** 2 * (TAU_S / 2 + TAU_M / 2 - 2 * TAU_S * TAU_M / (TAU_S + TAU_M))
ALPHA_FB = math.sqrt(2.0) * 1.4603545088095868     # sqrt(2) |zeta(1/2)|
FB_SHIFT = ALPHA_FB / 2 * math.sqrt(TAU_S / TAU_M)
_GL_X, _GL_W = np.polynomial.legendre.leggauss(24)


def siegert(mu, sigma):
    """LIF rate in kHz for mean mu and sd sigma (mV above rest), vectorized."""
    mu = np.asarray(mu, dtype=float)
    sigma = np.asarray(sigma, dtype=float)
    out = np.zeros_like(mu)
    ok = sigma > 1e-9
    # deterministic limit where there's no noise
    det = (~ok) & (mu > THETA)
    if det.any():
        out[det] = 1.0 / (T_REF + TAU_M * np.log((mu[det] - V_RESET) / (mu[det] - THETA)))
    if ok.any():
        m, s = mu[ok], sigma[ok]
        yt = (THETA - m) / s + FB_SHIFT
        yr = (V_RESET - m) / s + FB_SHIFT
        far = yt > 12.0                           # essentially silent
        a, b = yr[:, None], yt[:, None]
        u = 0.5 * (b - a) * _GL_X[None, :] + 0.5 * (b + a)
        integ = 0.5 * (yt - yr) * (erfcx(-u) @ _GL_W)
        r = 1.0 / (T_REF + TAU_M * math.sqrt(math.pi) * integ)
        r[far] = 0.0
        out[ok] = r
    return out


def calibrate_bg_var_factor(rate_hz, kick_mv, target_hz=10.0):
    """Factor on the background variance that makes an isolated neuron fire target_hz
    (the Gaussian approximation underestimates the rate for kicks this large). Uses
    only the isolated-neuron calibration of Phase 5, never benchmark rows."""
    lam = rate_hz * 1e-3
    mu = TAU_M * lam * kick_mv
    lo, hi = 0.5, 8.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        r = siegert(np.array([mu]), np.array([math.sqrt(mid * lam * kick_mv ** 2 * TAU_M / 2)]))[0] * 1e3
        lo, hi = (mid, hi) if r < target_hz else (lo, mid)
    return 0.5 * (lo + hi)


class RateNetwork:
    """Fixed-point rate model on a Network (whole brain or subcircuit)."""

    def __init__(self, net: Network, weight=None):
        w = net.weight if weight is None else weight
        pre = np.repeat(np.arange(net.n), np.diff(net.indptr))
        self.n = net.n
        self.net = net
        self.W = sp.csr_matrix((w, (net.indices, pre)), shape=(net.n, net.n))       # post x pre
        self.W2 = sp.csr_matrix((w * w, (net.indices, pre)), shape=(net.n, net.n))

    def solve(self, stim: dict, bg_idx=(), bg_rate_hz=0.0, bg_kick=0.0, iters=400, damp=0.5, tol=1e-7,
              bg_var_factor=1.0):
        """stim: {model index: rate in Hz}. Returns rates in Hz for every neuron."""
        n = self.n
        mu_bg = np.zeros(n)
        var_bg = np.zeros(n)
        bg_idx = np.asarray(bg_idx, dtype=np.int64)
        if bg_idx.size:
            lam = bg_rate_hz * 1e-3
            mu_bg[bg_idx] = TAU_M * lam * bg_kick
            var_bg[bg_idx] = bg_var_factor * lam * bg_kick ** 2 * TAU_M / 2
        s_idx = np.fromiter(stim.keys(), dtype=np.int64, count=len(stim))
        s_val = np.fromiter(stim.values(), dtype=float, count=len(stim)) * 1e-3
        r = np.zeros(n)
        r[s_idx] = s_val
        for it in range(iters):
            mu = TAU_S * (self.W @ r) + mu_bg
            var = K_SYN * (self.W2 @ r) + var_bg
            new = siegert(mu, np.sqrt(np.maximum(var, 0.0)))
            new[s_idx] = s_val
            step = new - r
            r = r + damp * step
            if np.max(np.abs(step)) < tol:
                break
        self.iterations = it + 1
        return r * 1e3
