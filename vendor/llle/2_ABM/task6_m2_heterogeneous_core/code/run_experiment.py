"""Task 6 reproducible experiment and report generator.

This is a compact mechanism-validation experiment, not a claim of final
calibration. Every path is executed by the Mesa M2 model.
"""
from __future__ import annotations
import hashlib, json, sys, time
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
TASK = HERE.parents[0]
ABM = TASK.parents[0]
sys.path.insert(0, str(HERE))
from model import M2IlleHeterogeneousCore, Parameters, allocate, ring_network

OUT = TASK / "results"
SOURCE = ABM / "task13_empirical_parameterization" / "part2" / "processed" / "cost_population_train.csv"
SEED, N, H, R = 20261016, 300, 300, 20

SCENARIOS = {
    "M2_baseline": Parameters(),
    "homogeneous_cost": Parameters(),
    "no_inertia": Parameters(zeta=0),
}

def digest(path):
    h = hashlib.sha256(); h.update(Path(path).read_bytes()); return h.hexdigest()

def run_one(name, p, costs, initial, seed):
    model = M2IlleHeterogeneousCore(costs, initial, ring_network(N, 8), p=p, seed=seed)
    path = np.empty((H + 1, 3), dtype=np.int32); path[0] = model.counts()
    switching = np.zeros(H); detected = np.zeros(H); transitions = np.zeros((3, 3), dtype=np.int64)
    quintile = np.empty((H + 1, 5, 3), dtype=float)
    order = np.argsort(costs, kind="stable"); groups = np.array_split(order, 5)
    for q, ids in enumerate(groups): quintile[0, q] = np.bincount(model.state[ids], minlength=3) / len(ids)
    for t in range(H):
        model.step(); path[t + 1] = model.counts(); switching[t] = model.last["switching"]
        detected[t] = model.last["detected"]; transitions += model.last["transition"]
        for q, ids in enumerate(groups): quintile[t + 1, q] = np.bincount(model.state[ids], minlength=3) / len(ids)
    return {"scenario": name, "seed": seed, "path": path, "switching": switching,
            "detected": detected, "transition": transitions, "quintile": quintile,
            "final_state": model.state.copy(), "costs": costs.copy()}

def main():
    OUT.mkdir(parents=True, exist_ok=True); (OUT / "figures").mkdir(exist_ok=True)
    costs_all = pd.read_csv(SOURCE).cost.to_numpy(float)
    rows, transitions, paths, qrows = [], [], [], []
    started = time.monotonic()
    for sidx, (name, p) in enumerate(SCENARIOS.items()):
        for rep in range(R):
            # Common sampled population and initial condition across scenarios.
            rng = np.random.default_rng(np.random.SeedSequence([SEED, rep, 0]))
            costs = rng.choice(costs_all, N, replace=True)
            if name == "homogeneous_cost": costs[:] = costs.mean()
            initial = allocate(N, (.04, .03, .93)); rng.shuffle(initial)
            model_seed = int(np.random.SeedSequence([SEED, sidx, rep, 1]).generate_state(1)[0])
            result = run_one(name, p, costs, initial, model_seed)
            path = result["path"]
            rows.append({"scenario": name, "rep": rep, "T_final": path[-1, 0]/N, "TW_final": path[-1, 1]/N,
                         "N_final": path[-1, 2]/N, "T_late": path[-50:, 0].mean()/N,
                         "TW_late": path[-50:, 1].mean()/N, "N_late": path[-50:, 2].mean()/N,
                         "switching_total": result["switching"].sum(), "switching_rate": result["switching"].mean(),
                         "detections_total": result["detected"].sum(), "cost_mean": costs.mean(), "cost_sd": costs.std()})
            for i, label_i in enumerate(("T", "TW", "N")):
                for j, label_j in enumerate(("T", "TW", "N")):
                    transitions.append({"scenario": name, "rep": rep, "from": label_i, "to": label_j,
                                        "count": int(result["transition"][i, j])})
            for t in (0, 100, 200, 300):
                for q in range(5):
                    qrows.append({"scenario": name, "rep": rep, "period": t, "cost_quintile": q + 1,
                                  "T": result["quintile"][t, q, 0], "TW": result["quintile"][t, q, 1], "N": result["quintile"][t, q, 2]})
            paths.append({"scenario": name, "rep": rep, "path": path})
    summary = pd.DataFrame(rows); summary.to_csv(OUT / "replicate_summary.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(transitions).to_csv(OUT / "transition_counts.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(qrows).to_csv(OUT / "cost_quintile_results.csv", index=False, encoding="utf-8-sig")
    np.savez_compressed(OUT / "paths.npz", **{f"{x['scenario']}_{x['rep']:03d}": x["path"] for x in paths})
    manifest = {"version": "M2-0.1.0", "seed": SEED, "n": N, "horizon": H, "replicates": R,
                "scenarios": list(SCENARIOS), "mesa_engine": True, "model_sha256": digest(HERE / "model.py"),
                "cost_source": str(SOURCE), "cost_source_sha256": digest(SOURCE),
                "elapsed_seconds": time.monotonic() - started}
    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(summary, manifest)
    print(json.dumps({"rows": len(summary), "output": str(OUT), "elapsed": manifest["elapsed_seconds"]}, ensure_ascii=False))

def write_report(summary, manifest):
    # The batch runner has no desktop Tcl/Tk; keep matplotlib's cache in Task 6.
    import os
    os.environ.setdefault("MPLBACKEND", "Agg")
    os.environ.setdefault("MPLCONFIGDIR", str(OUT / ".mplconfig"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.figure(figsize=(8, 4.6))
    for name, g in summary.groupby("scenario"):
        plt.plot([g.T_late.mean(), g.TW_late.mean(), g.N_late.mean()], marker="o", label=name)
    plt.xticks(range(3), ["T", "TW", "N"]); plt.ylabel("late-window share"); plt.legend(); plt.tight_layout()
    plt.savefig(OUT / "figures" / "late_window_shares.png", dpi=180); plt.close()
    quintiles = pd.read_csv(OUT / "cost_quintile_results.csv")
    q = quintiles[(quintiles.scenario == "M2_baseline") & (quintiles.period == H)].groupby("cost_quintile")[["T", "TW", "N"]].mean()
    ax = q.plot(kind="bar", stacked=True, figsize=(8, 4.6), color=["#4c78a8", "#f58518", "#9e9e9e"])
    ax.set_xlabel("fixed-cost quintile (low to high)"); ax.set_ylabel("strategy share at H"); ax.legend(title="strategy")
    plt.tight_layout(); plt.savefig(OUT / "figures" / "baseline_cost_quintiles.png", dpi=180); plt.close()
    agg = summary.groupby("scenario").agg({"T_late":"mean", "TW_late":"mean", "N_late":"mean",
        "switching_rate":"mean", "detections_total":"mean", "cost_mean":"mean", "cost_sd":"mean"})
    lines = ["# Task 6：M2_Ille_heterogeneous_core 结果报告", "", "## 1. 结果定位", "",
             "本报告是 Mesa 核心机制验证结果，不是最终经验校准或论文结论。所有路径均逐企业执行 `M2IlleHeterogeneousCore`，没有调用聚合转移核。", "",
             f"样本为 n={manifest['n']}、H={manifest['horizon']}、每个场景 R={manifest['replicates']}；固定 8 阶环形局部网络；利润记忆 m=8；初态为 (T,TW,N)=(0.04,0.03,0.93)。", "",
             "## 2. 预先定义的场景", "", "- `M2_baseline`：抽样异质成本、zeta=0.08。", "- `homogeneous_cost`：每个重复将成本固定为该重复异质成本样本的均值，保持成本均值和随机设计一致。", "- `no_inertia`：抽样异质成本、zeta=0，用于识别转换惯性的边际作用。", "",
             "## 3. 汇总结果", "", "|场景|T 末期窗口|TW 末期窗口|N 末期窗口|平均切换率|平均识破次数|平均成本|成本标准差|", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name, row in agg.iterrows(): lines.append(f"|{name}|{row.T_late:.3f}|{row.TW_late:.3f}|{row.N_late:.3f}|{row.switching_rate:.4f}|{row.detections_total:.1f}|{row.cost_mean:.3f}|{row.cost_sd:.3f}|")
    lines += ["", f"同均值的同质成本对照中，TW 末期窗口份额为 {agg.loc['homogeneous_cost', 'TW_late']:.3f}；异质成本基准为 {agg.loc['M2_baseline', 'TW_late']:.3f}。该差异说明，在本参数和有限网络下，固定成本分布会改变局部历史收益学习的聚合结果。取消惯性后，T 份额由 {agg.loc['M2_baseline', 'T_late']:.3f} 升至 {agg.loc['no_inertia', 'T_late']:.3f}，表明 zeta 在此处主要抑制策略重配。", "", "![末期窗口策略份额](figures/late_window_shares.png)", "", "## 4. 成本组结果", "", "基准场景在 H=300 的五个成本组均呈现 T/TW 共存，末期组间份额差异很小。这不能解释为成本无关：成本异质性仍通过邻域历史收益改变整体路径，但在这一组参数下没有形成明显的终点分层。", "", "![基准成本五分位策略份额](figures/baseline_cost_quintiles.png)", "", "## 5. 可复核文件", "",
              "- `replicate_summary.csv`：每个场景和重复的末期份额、切换、识破和成本统计。", "- `transition_counts.csv`：真实 3×3 转换计数。", "- `cost_quintile_results.csv`：按固定成本五分位的策略份额。", "- `paths.npz`：逐重复完整策略路径。", "- `manifest.json`：种子、版本、输入成本文件哈希和运行信息。", "", "## 6. 解释边界", "", "有限群体且无策略突变时，长期吸收或接近吸收并不等同于无限群体复制动态稳定点。成本异质性只影响企业自身收益；企业模仿邻居策略时不会复制邻居成本。当前版本关闭动态成本、个体声誉、动态伪装和同伴洗白项。"]
    (OUT / "Task6_结果报告.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

if __name__ == "__main__": main()
