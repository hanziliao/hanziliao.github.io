"""Numerical illustration of the conceptual framework (Section 3 of the paper).

A province's students, of ability a ~ N(0, 1), split study time between exam
drill d (raises the Gaokao score) and exploration z (builds creative capital
psi(z) but does not raise the score).  A student is admitted iff
a + d + eps >= tau, eps ~ N(0, sigma^2).  The cutoff tau clears the quota:
the admitted share equals the admission rate q.  Competition is C = -log q.

    U(d, z) = V * [1 - G(tau - a - d)] + b * psi(z) - c(d + z)
    psi(z) = z^alpha / alpha,  c(e) = e^(1 + kappa) / (1 + kappa)

Everything here is theory: no data are used.  Run from any directory:

    python3 code/model_simulation.py --outdir paper/figures
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm


@dataclass(frozen=True)
class Params:
    V: float = 2.5  # value of admission
    sigma: float = 1.75  # exam noise s.d. (large enough for Assumption 2)
    b: float = 0.2  # weight on creative capital
    kappa: float = 1.0  # effort-cost curvature, c(e) = e^(1+kappa)/(1+kappa)
    alpha: float = 0.5  # creative-capital curvature, psi(z) = z^alpha/alpha

    @property
    def z0(self) -> float:
        """Exploration of a student who does no drilling: b z^(alpha-1) = z^kappa."""
        return self.b ** (1 / (1 + self.kappa - self.alpha))

    @property
    def M0(self) -> float:
        """Marginal stake below which the student stops drilling (d = 0)."""
        return self.z0**self.kappa

    @property
    def M_max(self) -> float:
        return self.V / (self.sigma * np.sqrt(2 * np.pi))

    def D_prime(self, M: np.ndarray) -> np.ndarray:
        k, a = self.kappa, self.alpha
        return (1 / k) * M ** (1 / k - 1) + (1 / (1 - a)) * self.b ** (
            1 / (1 - a)
        ) * M ** (-1 / (1 - a) - 1)

    def check_assumption_2(self) -> float:
        """Return V * sup|g'| * sup D'(M); Assumption 2 requires < 1."""
        sup_gprime = np.exp(-0.5) / (self.sigma**2 * np.sqrt(2 * np.pi))
        if self.M_max <= self.M0:
            return 0.0  # nobody ever drills; the condition is vacuous
        grid = np.linspace(self.M0, self.M_max, 2001)
        return float(self.V * sup_gprime * self.D_prime(grid).max())

    def rho_star(self) -> float:
        """Interior crossing point (1 - alpha) / (1 - alpha + alpha kappa)."""
        a, k = self.alpha, self.kappa
        return (1 - a) / (1 - a + a * k)


def policy(M: np.ndarray | float, p: Params):
    """Optimal (d, z, e) given the marginal stake M = V g(tau - a - d)."""
    M = np.asarray(M, dtype=float)
    interior = M >= p.M0
    Ms = np.maximum(M, 1e-12)
    z = np.where(interior, (p.b / Ms) ** (1 / (1 - p.alpha)), p.z0)
    e = np.where(interior, Ms ** (1 / p.kappa), p.z0)
    d = e - z
    return d, z, e


def solve_student(a: float, tau: float, p: Params) -> tuple[float, float, float]:
    """Fixed point d = D(V g(tau - a - d)); unique under Assumption 2."""

    def h(d: float) -> float:
        M = p.V * norm.pdf(tau - a - d, scale=p.sigma)
        return d - float(policy(M, p)[0])

    d_max = float(policy(p.V * norm.pdf(0, scale=p.sigma), p)[0]) + 1e-9
    if h(0.0) >= 0:  # corner: no drilling
        d = 0.0
    else:
        d = brentq(h, 0.0, d_max, xtol=1e-12)
    M = p.V * norm.pdf(tau - a - d, scale=p.sigma)
    d_, z, e = policy(M, p)
    return float(d_), float(z), float(e)


# Ability quadrature (Gauss-Hermite for a ~ N(0, 1)).
_nodes, _weights = np.polynomial.hermite_e.hermegauss(80)
_weights = _weights / _weights.sum()


def solve_province(tau: float, p: Params):
    sols = np.array([solve_student(a, tau, p) for a in _nodes])
    d, z, e = sols.T
    admit_prob = 1 - norm.cdf(tau - _nodes - d, scale=p.sigma)
    return d, z, e, admit_prob


def cutoff_for_rate(q: float, p: Params) -> float:
    def excess(tau: float) -> float:
        return float(_weights @ solve_province(tau, p)[3]) - q

    return brentq(excess, -6.0, 8.0, xtol=1e-10)


def productivity_log(e, z, rho, p: Params):
    """log y_j = (1 - rho_j) log e + rho_j log psi(z)."""
    return (1 - rho) * np.log(e) + rho * np.log(z**p.alpha / p.alpha)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outdir", default="paper/figures")
    args = ap.parse_args()
    out = Path(args.outdir)
    out.mkdir(parents=True, exist_ok=True)

    p = Params()
    a2 = p.check_assumption_2()
    assert a2 < 1, f"Assumption 2 violated: {a2:.3f}"

    plt.rcParams.update({"font.size": 10, "font.family": "serif"})

    # Figure 1: individual policies under low vs high competition.
    a_grid = np.linspace(-3, 3, 241)
    fig, axes = plt.subplots(1, 2, figsize=(8, 3.2), sharex=True)
    cases = [(0.40, "Admission rate 40%", "-"), (0.10, "Admission rate 10%", "--")]
    for q, label, ls in cases:
        tau = cutoff_for_rate(q, p)
        sols = np.array([solve_student(a, tau, p) for a in a_grid])
        axes[0].plot(a_grid, sols[:, 2], ls, color="black", label=label)
        axes[1].plot(a_grid, sols[:, 1], ls, color="black", label=label)
        for ax in axes:
            ax.axvline(tau, color="grey", lw=0.6, ls=ls)
    axes[0].set_title("Total study effort $e$")
    axes[1].set_title("Exploration $z$")
    for ax in axes:
        ax.set_xlabel("Ability $a$")
    axes[0].legend(frameon=False, loc="upper left")
    fig.tight_layout()
    fig.savefig(out / "fig_policies.pdf")
    plt.close(fig)

    # Figure 2: comparative statics in C = -log q for a fixed group
    # (top 20% of ability, i.e. no selection) and for the whole cohort.
    qs = np.exp(-np.linspace(0.2, 3.2, 31))
    C = -np.log(qs)
    top = _nodes >= norm.ppf(0.80)
    w_top = _weights * top / (_weights * top).sum()
    rows = []
    for q in qs:
        tau = cutoff_for_rate(q, p)
        d, z, e, pr = solve_province(tau, p)
        rows.append(
            dict(
                q=q,
                tau=tau,
                e_all=_weights @ e,
                z_all=_weights @ z,
                e_top=w_top @ e,
                z_top=w_top @ z,
                drill_share_all=_weights @ (d / e),
            )
        )
    res = {k: np.array([r[k] for r in rows]) for k in rows[0]}

    fig, axes = plt.subplots(1, 2, figsize=(8, 3.2), sharex=True)
    axes[0].plot(C, res["e_all"], "-", color="black", label="Whole cohort")
    axes[0].plot(C, res["e_top"], "--", color="black", label="Top 20% of ability")
    axes[1].plot(C, res["z_all"], "-", color="black", label="Whole cohort")
    axes[1].plot(C, res["z_top"], "--", color="black", label="Top 20% of ability")
    axes[0].set_title("Mean study effort $e$")
    axes[1].set_title("Mean exploration $z$")
    for ax in axes:
        ax.set_xlabel("Competition $C = -\\log q$")
    axes[0].legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / "fig_competition.pdf")
    plt.close(fig)

    # Figure 3: effect of competition on log productivity by creativity
    # intensity rho_j, for the top-20% group (the would-be graduate workforce),
    # moving from a 40% to a 20% admission rate, for several alpha.
    rhos = np.linspace(0, 1, 101)
    q_lo, q_hi = 0.40, 0.20
    dC = np.log(q_lo) - np.log(q_hi)  # = C_hi - C_lo
    fig, ax = plt.subplots(figsize=(4.8, 3.3))
    rho_stars = {}
    for alpha, ls in ((0.35, ":"), (0.5, "-"), (0.65, "--")):
        pa = Params(alpha=alpha)
        assert pa.check_assumption_2() < 1
        sol = {q: solve_province(cutoff_for_rate(q, pa), pa) for q in (q_lo, q_hi)}
        eff = np.array(
            [
                (
                    w_top @ productivity_log(sol[q_hi][2], sol[q_hi][1], rho, pa)
                    - w_top @ productivity_log(sol[q_lo][2], sol[q_lo][1], rho, pa)
                )
                / dC
                for rho in rhos
            ]
        )
        # eff is linear in rho; solve for its root exactly.
        rho_root = eff[0] / (eff[0] - eff[-1])
        rho_stars[alpha] = dict(numerical=float(rho_root), formula=pa.rho_star())
        ax.plot(rhos, eff, ls, color="black", label=f"$\\alpha={alpha}$")
    ax.axhline(0, color="grey", lw=0.6)
    ax.set_xlabel("Creativity intensity of industry $\\rho_j$")
    ax.set_ylabel("$\\Delta \\log y_j / \\Delta C$")
    ax.set_title("Productivity effect of competition, top 20%")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(out / "fig_industry.pdf")
    plt.close(fig)

    summary = dict(
        params=p.__dict__,
        assumption_2_value=a2,
        cutoff_by_rate={str(q): cutoff_for_rate(q, p) for q in (0.6, 0.4, 0.2, 0.1)},
        rho_star_by_alpha=rho_stars,
        e_all_peak_C=float(C[np.argmax(res["e_all"])]),
        e_top_peak_C=float(C[np.argmax(res["e_top"])]),
        z_all_min_C=float(C[np.argmin(res["z_all"])]),
    )
    (out / "model_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
