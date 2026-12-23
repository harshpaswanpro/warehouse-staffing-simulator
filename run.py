"""Find the cheapest warehouse team that still dispatches orders on time."""
import heapq
from collections import deque

import numpy as np
import pandas as pd

from style import *

SHIFT_MIN = 600                       # 10-hour shift
PICK_MEAN, PACK_MEAN = 6.0, 3.5       # minutes per order
SLA_MIN = 120                         # order must be packed within 2 hours
WAGE_PER_SHIFT = 900                  # assumed cost of one worker per shift, in rupees
TARGET = .95


def arrival_rate(t):
    """Orders per minute: a steady base with an evening-sale peak."""
    return 1.5 + 2.2 * np.exp(-((t - 330) / 75) ** 2)


def make_demand(seed):
    """Random arrivals (by thinning) with each order's pick and pack time."""
    rng = np.random.default_rng(seed)
    peak = 3.7
    t = np.cumsum(rng.exponential(1 / peak, int(peak * SHIFT_MIN * 1.4)))
    t = t[t < SHIFT_MIN]
    t = t[rng.random(len(t)) < arrival_rate(t) / peak]
    return t, rng.gamma(4, PICK_MEAN / 4, len(t)), rng.gamma(4, PACK_MEAN / 4, len(t))


def simulate(demand, pickers, packers):
    """Discrete-event simulation of two queues in a row. Returns finish times and queue history."""
    arrive, pick, pack = demand
    n = len(arrive)
    events = [(t, 0, i) for i, t in enumerate(arrive)]    # 0 arrive, 1 picked, 2 packed
    heapq.heapify(events)
    pick_q, pack_q, done = deque(), deque(), np.zeros(n)
    free_pick, free_pack, history = pickers, packers, []
    while events:
        now, kind, i = heapq.heappop(events)
        if kind == 0:
            pick_q.append(i)
        elif kind == 1:
            free_pick += 1; pack_q.append(i)
        else:
            free_pack += 1; done[i] = now
        while free_pick and pick_q:
            j = pick_q.popleft(); free_pick -= 1
            heapq.heappush(events, (now + pick[j], 1, j))
        while free_pack and pack_q:
            j = pack_q.popleft(); free_pack -= 1
            heapq.heappush(events, (now + pack[j], 2, j))
        history.append((now, len(pick_q), len(pack_q)))
    return done, np.array(history)


def on_time(demand, pickers, packers):
    done, _ = simulate(demand, pickers, packers)
    return float(np.mean(done - demand[0] <= SLA_MIN))


def sweep(picker_range, packer_range, replications=6):
    """Every plan faces the same random days, so differences come from staffing alone."""
    days = [make_demand(100 + r) for r in range(replications)]
    rows = [(a, b, np.mean([on_time(d, a, b) for d in days]), (a + b) * WAGE_PER_SHIFT)
            for a in picker_range for b in packer_range]
    return pd.DataFrame(rows, columns=["pickers", "packers", "on_time", "cost"])


def main():
    grid = sweep(range(10, 21), range(5, 13))
    grid.round(4).to_csv(RESULTS / "staffing_grid.csv", index=False)
    ok = grid[grid.on_time >= TARGET]
    best = ok.sort_values(["cost", "on_time"], ascending=[True, False]).iloc[0]
    a, b = int(best.pickers), int(best.packers)
    # Confirm on fresh days that were not used to choose the plan
    fresh = [make_demand(900 + r) for r in range(30)]
    check = np.array([on_time(d, a, b) for d in fresh])
    minus = np.mean([on_time(d, a - 1, b) for d in fresh])
    average_plan = (int(np.ceil(1.5 * PICK_MEAN * 1.05)), int(np.ceil(1.5 * PACK_MEAN * 1.05)))
    avg_result = np.mean([on_time(d, *average_plan) for d in fresh])

    # 1. Heatmap
    from matplotlib.colors import LinearSegmentedColormap
    p = grid.pivot(index="packers", columns="pickers", values="on_time") * 100
    fig, ax = plt.subplots(figsize=(9, 4.8))
    im = ax.imshow(p, origin="lower", aspect="auto", cmap=LinearSegmentedColormap.from_list("b", ["#cce3fd", "#338ced", "#0e3d7e"]), vmin=0, vmax=100)
    for (r, c), v in np.ndenumerate(p.values):
        ax.text(c, r, f"{v:.0f}", ha="center", va="center", fontsize=8.5, color="white" if v > 50 else INK)
    ax.add_patch(plt.Rectangle((a - 10 - .5, b - 5 - .5), 1, 1, fill=False, ec=ORANGE, lw=3))
    ax.set_xticks(range(p.shape[1]), p.columns); ax.set_yticks(range(p.shape[0]), p.index); ax.grid(False)
    ax.set(title=f"Orders packed within 2 hours (%). Cheapest plan that meets 95%: {a} pickers, {b} packers", xlabel="Pickers", ylabel="Packers")
    fig.colorbar(im, ax=ax, label="On time (%)")
    save(fig, "1_staffing_grid.png")

    # 2. Cost against service
    frontier = grid.sort_values("on_time", ascending=False).drop_duplicates("cost").sort_values("cost")
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.plot(frontier.cost / 1000, 100 * frontier.on_time, "o-", color=BLUE, ms=6)
    ax.axhline(95, color=MUTED, ls="--"); ax.text(frontier.cost.min() / 1000, 96.5, "95% target", color=SECONDARY)
    ax.plot(best.cost / 1000, 100 * best.on_time, "o", color=ORANGE, ms=11)
    ax.annotate(f"{a} + {b} workers", (best.cost / 1000, 100 * best.on_time), xytext=(8, -20), textcoords="offset points", fontweight="bold", color=INK)
    ax.set(title="Each extra worker helps a lot, until it does not", xlabel="Labour cost per shift (thousand rupees)", ylabel="Best on-time rate (%)", ylim=(0, 105))
    save(fig, "2_cost_vs_service.png")

    # Demo: queues during one shift, average-based plan against the chosen plan
    day = fresh[0]
    runs = [(f"Staffed for average demand: {average_plan[0]} pickers, {average_plan[1]} packers", simulate(day, *average_plan)[1]),
            (f"Chosen plan: {a} pickers, {b} packers", simulate(day, a, b)[1])]
    top = max(h[:, 1:].max() for _, h in runs) * 1.1
    times = np.linspace(20, 760, 50)
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), sharey=True)

    def frame(k):
        for ax, (name, h) in zip(axes, runs):
            ax.clear()
            s = h[h[:, 0] <= times[k]]
            ax.plot(s[:, 0] / 60, s[:, 1], color=BLUE, label="Waiting to be picked")
            ax.plot(s[:, 0] / 60, s[:, 2], color=ORANGE, label="Waiting to be packed")
            ax.set(xlim=(0, 12.7), ylim=(0, top), xlabel="Hours into shift"); ax.set_title(name, fontsize=10)
        axes[0].set_ylabel("Orders in queue"); axes[0].legend(loc="upper left")
    frame(49); fig.tight_layout(); fig.savefig(ASSETS / "3_queues.png", facecolor="white")
    save_gif(fig, frame, 50, fps=10)

    save_metrics({
        "plans_tested": len(grid), "orders_per_shift": round(np.mean([len(d[0]) for d in fresh])), "pickers": a, "packers": b,
        "cost_rupees": int(best.cost), "on_time_pct": round(100 * check.mean(), 1), "worst_day_pct": round(100 * check.min(), 1),
        "one_less_picker_pct": round(100 * minus, 1), "avg_pickers": average_plan[0], "avg_packers": average_plan[1], "avg_plan_pct": round(100 * avg_result, 1),
    })


if __name__ == "__main__":
    main()
