"""Read saved runs, solve the replicator independently, export figures and report."""
from paths import CODE_DIR, TEST_DIR, TASK3_DIR, CACHE_DIR, artifact, prepare, require_writable_run
from pathlib import Path
import csv
import json
import os
import sys
import hashlib
import numpy as np
from minimal_abm import ROOT, Parameters, expected_payoffs, theory_drift
from run_task3 import OUTPUT, save_json
from scipy.integrate import solve_ivp
from scipy.special import softmax
os.environ.setdefault("MPLCONFIGDIR", str(CACHE_DIR / "matplotlib"))
import matplotlib
matplotlib.use("Agg")

MODES=("M0_expected","M0_realized")
NAMES=("T","TW","N")


def write_csv(path, rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def ode_reference(q0, p, h, tolerance):
    # Log ratios avoid spurious negative ODE shares near simplex boundaries.
    # This independently writes the theory payoff equations, not engine drift.
    start=np.log(np.asarray(q0[:2])/q0[2])
    scale=p.intensity/p.bound
    def rhs(t, logits):
        q=softmax([logits[0],logits[1],0.0])
        # Stable public suspicion from log(y/x) even after q underflows.
        from scipy.special import expit
        alpha=expit(p.beta*(logits[1]-logits[0]))
        net_t=p.sigma+p.gain-p.cost
        net_w=p.sigma-p.mu-(p.sigma-p.mu+p.rho)*max(alpha-p.nu,0)
        return np.array([net_t,net_w])*p.phi*scale
    sol=solve_ivp(rhs,(0,h),start,method="DOP853",rtol=tolerance,atol=tolerance*.01,max_step=5.0,t_eval=np.arange(h+1))
    if not sol.success:raise RuntimeError(sol.message)
    return softmax(np.vstack([sol.y,np.zeros(h+1)]),axis=0).T


def fixation_interval(k,n):
    # Wilson descriptive interval; exact one-sided zero-event bound reported separately.
    z=1.959963984540054; den=1+z*z/n; center=(k/n+z*z/(2*n))/den
    half=z*np.sqrt((k/n)*(1-k/n)/n+z*z/(4*n*n))/den
    return [float(max(0,center-half)),float(min(1,center+half))]


def summarize(out):
    require_writable_run(out)
    prepare(out)
    manifest=json.loads((artifact(out, "manifest.json")).read_text(encoding="utf-8"))
    groups={}; rows=[]; replicate_rows=[]; b_rows=[]; ode_checks={}
    for case in "abcd":
        for mode in MODES:
            key=f"{case}_{mode}"; cfg=manifest["configs"][key]
            h=cfg["run"]["horizon"]; window=cfg["run"]["terminal_window"]; n=cfg["population"]["n"]
            paths=sorted((artifact(out, "runs")/key).glob("rep_[0-9][0-9][0-9].npz"))
            if len(paths)!=cfg["run"]["replicates"]:raise ValueError("Incomplete run set")
            arrays=[]; switches=[]; profits=[]; detections=[]; metas=[]
            for path in paths:
                with np.load(path,allow_pickle=False) as d:
                    meta=json.loads(str(d["meta"]));metas.append(meta)
                    if meta["config"]!=cfg or meta["engine_sha256"]!=manifest["engine_sha256"]:raise ValueError("Mixed provenance")
                    counts=d["counts"]
                    if not np.all(counts.sum(axis=1)==n):raise ValueError("Population not conserved")
                    if np.any(counts<0):raise ValueError("Negative population")
                    if not np.all(d["transitions"].sum(axis=(1,2))==n):raise ValueError("Transition conservation")
                    if not np.array_equal(d["transitions"].sum(axis=2),counts[:-1]):raise ValueError("Old-strategy row counts")
                    if not np.array_equal(d["transitions"].sum(axis=1),counts[1:]):raise ValueError("New-strategy column counts")
                    arrays.append(counts/n);switches.append(d["switches"]/n);profits.append(d["mean_profit"])
                    if mode=="M0_realized":detections.append(d["detections"])
            q=np.stack(arrays); sw=np.stack(switches); r=len(q)
            p=Parameters.from_config(cfg)
            ode=ode_reference(q[0,0],p,h,1e-11)
            tighter=ode_reference(q[0,0],p,h,1e-13)
            ode_error=float(np.max(np.abs(ode-tighter)))
            if ode_error>1e-7:raise ValueError(f"ODE not resolved: {ode_error}")
            # Independent discrete mean-field map identifies time discretization error.
            discrete=np.empty_like(ode);discrete[0]=q[0,0]
            for t in range(h):discrete[t+1]=discrete[t]+theory_drift(discrete[t],p)
            ode_checks[key]={"tolerance_check_max_abs":ode_error,"discrete_map_vs_ode_max_abs":float(np.max(abs(discrete-ode))),"dtau":p.intensity/p.bound}
            terminal=q[:,h-window:h]
            averages=terminal.mean(axis=1)
            mean=averages.mean(axis=0);se=averages.std(axis=0,ddof=1)/np.sqrt(r)
            fix=[m["fixation_strategy"] for m in metas]
            fix_count=sum(x is not None for x in fix)
            half=window//2
            split=terminal[:,half:].mean(axis=1)-terminal[:,:half].mean(axis=1)
            g={"q":q,"ode":ode,"discrete":discrete,"cfg":cfg,"metas":metas,"terminal":terminal,"means":averages,
               "se":se,"switches":sw,"fix_count":fix_count,"split":split,"ode_checks":ode_checks[key]}
            groups[key]=g
            curve_rows=[]
            mean_path=q.mean(axis=0); low,high=np.quantile(q,[.025,.975],axis=0)
            for t in range(h+1):
                row={"round":t,"replicator_time":t*p.intensity/p.bound}
                for k,name in enumerate(NAMES):
                    row[f"mean_{name}"]=mean_path[t,k];row[f"p025_{name}"]=low[t,k];row[f"p975_{name}"]=high[t,k]
                    row[f"ode_{name}"]=ode[t,k];row[f"discrete_map_{name}"]=discrete[t,k]
                curve_rows.append(row)
            write_csv(artifact(out, f"paths_{key}.csv"),curve_rows)
            row={"case":case,"mode":mode,"replicates":r,"n":n,"horizon":h,"window":window,
                 "fixed_by_H":fix_count,"fixed_T":fix.count(0),"fixed_TW":fix.count(1),"fixed_N":fix.count(2),
                 "mean_terminal_switch_rate":float(sw[:,h-window:h].mean()),
                 "mean_path_rmse_vs_ode":float(np.sqrt(np.mean((mean_path-ode)**2))),
                 "mean_path_max_abs_vs_ode":float(np.max(abs(mean_path-ode)))}
            for k,name in enumerate(NAMES):
                row[f"mean_{name}"]=float(mean[k]);row[f"se_{name}"]=float(se[k])
                row[f"ci95_low_{name}"]=float(mean[k]-1.96*se[k]);row[f"ci95_high_{name}"]=float(mean[k]+1.96*se[k])
                row[f"ode_window_{name}"]=float(ode[h-window:h,k].mean())
                row[f"split_half_difference_{name}"]=float(split[:,k].mean())
            rows.append(row)
            for i,meta in enumerate(metas):
                rr={"case":case,"mode":mode,"replicate":meta["replicate"],"fixation_time":meta["fixation_time"],"fixation_strategy":meta["fixation_strategy"]}
                for k,name in enumerate(NAMES):
                    rr[f"terminal_mean_{name}"]=float(averages[i,k]);rr[f"final_{name}"]=float(q[i,-1,k])
                    rr[f"extinction_{name}"]=meta["extinction_times"][k]
                replicate_rows.append(rr)
            if case=="b":
                alive=(q[:,-1,0]>0)&(q[:,-1,1]>0)
                # Uniform over survivor runs and their fixed terminal windows;
                # this explicitly conditions on survival through H.
                conditional=terminal[alive]; condmean=conditional.mean(axis=1)
                survive=int(alive.sum()); pooled=conditional.reshape(-1,3)
                br={"mode":mode,"survivors_T_and_TW_at_H":survive,"total":r,"fixed_by_H":fix_count,
                    "coexistence_exit_by_H":int(r-survive),"N_extinct_all_terminal_periods":int(np.all(terminal[:,:,2]==0,axis=1).sum()),
                    "fixation_wilson95":fixation_interval(fix_count,r),
                    "zero_fixation_one_sided95_upper":float(1-.05**(1/r)) if fix_count==0 else None,
                    "conditional_definition":"T and TW both present at H; pool t=H-L,...,H-1 equally within each surviving run",
                    "pooled_observations_are_not_independent":True,
                    "early_late_terminal_mean_difference":split[alive].mean(axis=0).tolist() if survive else None,
                    "previous_vs_last_window_mean_difference":(averages[alive]-q[alive,h-2*window:h-window].mean(axis=1)).mean(axis=0).tolist() if survive else None,
                    "quantile_levels":[.025,.25,.5,.75,.975],
                    "pooled_share_quantiles":np.quantile(pooled,[.025,.25,.5,.75,.975],axis=0).tolist() if survive else None,
                    "pooled_share_sd":pooled.std(axis=0,ddof=1).tolist() if survive else None,
                    "conditional_terminal_mean":condmean.mean(axis=0).tolist() if survive else None,
                    "conditional_terminal_mean_se":(condmean.std(axis=0,ddof=1)/np.sqrt(survive)).tolist() if survive>1 else None,
                    "terminal_switch_rate":float(sw[alive,h-window:h].mean()) if survive else None}
                b_rows.append(br);g["alive"]=alive;g["b_summary"]=br
                # Every run remains the independent cluster for uncertainty calculations.
                np.savez_compressed(artifact(out, f"case_b_terminal_{mode}.npz"),terminal_counts=np.rint(terminal*n).astype(np.int32),survived_to_H=alive,replicate_ids=np.array([m["replicate"] for m in metas]))
    write_csv(artifact(out, "terminal_summary.csv"),rows);write_csv(artifact(out, "replicate_summary.csv"),replicate_rows)
    save_json(artifact(out, "case_b_quasi_stationary.json"),b_rows);save_json(artifact(out, "ode_validation.json"),ode_checks)
    save_json(artifact(out, "terminal_summary.json"),rows)
    return groups,rows,b_rows,ode_checks


def figures(out,groups):
    from task3_plotting import figures as paper_figures
    return paper_figures(out, groups)


def report(out,rows,brows,checks):
    drift=json.loads((artifact(out, "drift_test.json")).read_text(encoding="utf-8"))
    lines=["# Task 3：Minimal Tech-washing ABM 实现与验证报告","",
           "日期：2026-10-03；模型版本：TW-ABM-1.0；范围：仅 M0_expected 与 M0_realized。","",
           "## 1. 完成内容与解释边界","",
           "已完成可复现的个体级同步 ABM 引擎、21 项确定性单元测试、TW28 单步 Monte Carlo 漂移检验，以及 Figure 1 的 a–d 四组参数实验。每个案例、每种模式均运行 50 个独立 replicate，共 400 次；每次 n=2700、H=10000，无提前停止。所有机制开关关闭，phi、c、g、nu 固定，处罚只持续识破当期。主实验收益噪声 e=0；realized 模式的随机性来自事件识破与策略模仿，expected 模式仍存在随机模仿。","",
           "终态与末期平均是有限时间结果。案例 b 的 quasi-stationary 一词在本报告中指存活条件下的末期窗口经验分布，不是已经证明存在或已数值识别的唯一准平稳极限分布（QSD）。","",
           "## 2. 实现与时序","",
           "本轮按旧策略 s_t 计算全局怀疑、识破及利润；随后全体企业独立均匀选择一个参考企业（允许自身），以 lambda*[profit_j-profit_i]_+/R 模仿；统一写入 s_{t+1}。参考企业的策略和利润均来自旧快照，不发生循环内连锁更新。固定 lambda=0.1。R 在 a–c 为55，在d为60；不使用每期样本极差。","",
           "保存技术经历和识破历史仅用于计数与检查点，不将它们反馈到收益。没有实现 M1 的网络、记忆模仿、同伴效应或其他学习机制。expected 模式没有识破事件数组，元数据明确记为 null，而非假称识破次数为0。","",
           "## 3. 验证结果","",
           "21项确定性测试覆盖 V01、V02、V13、V15、V16 与 M0 行为：收益四状态、公众怀疑边界、精确配额、同步快照、排列等变性、自我比较、同收益不切换、缺失策略不再生、单期处罚、历史开关无反馈、独立随机流消耗、种子复现、检查点恢复和非法配置拒绝。还对三家企业的所有参考对象组合与识破状态做了精确求和，检验 realized 模式的单步漂移。M1 专属 V04–V12 等测试没有冒充已实现。","",
           f"TW28 Monte Carlo 检验：{drift['conditions']} 个条件，每条件独立重复 {drift['draws_per_condition']} 次，合计 {drift['coordinates']} 个坐标比较；固定组成后重复抽取一轮，而不是把演化路径相邻轮当作独立样本。包括四案例的内部组成和初始组成、b的理论共存组成，以及 realized 的e=0.05附加条件。全部通过。最大绝对标准化误差为 {drift['max_abs_z']:.4f}；预设 Bonferroni 正态近似临界值为 {drift['bonferroni_normal_critical_z']:.4f}（族错误率0.01）。零方差坐标另以1e-12绝对容差处理。通过不等于证明任何有限样本实现无误，但与确定性枚举形成互补证据。","",
           "复制动态使用 SciPy DOP853 在 log(x/z)、log(y/z) 坐标独立积分，以避免靠近单形边界时出现数值负份额。对照时间严格取 tau=t*lambda/R，不能把模拟轮次t直接当作理论时间。积分相对容差从1e-11收紧至1e-13，最大步长限制为5轮后，所有输出时点的最大份额差均小于1e-7。另计算离散平均映射 q_{t+1}=q_t+TW28(q_t)，区分时间离散误差与有限人口噪声。","",
           "## 4. a–d：有限期长期分布","",
           "初始份额(0.04,0.03,0.93)，恰好分配(108,81,2511)家企业。末期窗口为 t=9000,…,9999，q_10000另存、不计入窗口。下表区间为50个独立运行的窗口均值之均值±1.96×跨运行标准误；未把50000个相关时点当作50000个独立样本。","",
           "| 案例 | 模式 | T窗口均值 | TW窗口均值 | N窗口均值 | 到H单策略吸收次数 |",
           "|---|---|---:|---:|---:|---:|"]
    for r in rows:
        cells=[f"{r['mean_'+k]:.6f} ± {1.96*r['se_'+k]:.6f}" for k in NAMES]
        lines.append(f"| {r['case']} | {r['mode']} | {' | '.join(cells)} | {r['fixed_by_H']}/50 |")
    lines += ["","±后为95%区间半宽，不是运行间标准差。零半宽只表示本批样本的窗口均值相同，不表示吸收概率已被确定为1。理论 a=(0,0,1)、b=(18/55,37/55,0)、c=(0,1,0)、d=(1,0,0) 只用于参照；完整有限期ODE窗口结果保存在terminal_summary.csv。","",
              f"![Time paths](figures/time_paths.png)","","时间图实线为expected均值、虚线为realized均值、点线为复制动态；阴影是realized跨运行2.5%–97.5%分位带，不是均值置信区间。横轴用symlog保留初期变化，并显示完整10000轮。","",
              "| 案例 | 模式 | 全时段均值路径RMSE（对ODE） | 最大绝对偏差 |",
              "|---|---|---:|---:|"]
    for r in rows:lines.append(f"| {r['case']} | {r['mode']} | {r['mean_path_rmse_vs_ode']:.6g} | {r['mean_path_max_abs_vs_ode']:.6g} |")
    lines += ["","RMSE对全部时点和三策略平均，长时间平稳段会稀释早期偏差，应结合最大偏差和图查看。TW28是一轮条件平均漂移等式，不保证跨期均值轨迹精确等于非线性ODE解。","",
              f"![Terminal distributions](figures/terminal_distributions.png)","","## 5. 案例 b：存活条件下的末期分布与吸收","",
              "定义 S_H={T与TW在H时均存在}，计算 P_emp(q_t | S_H)，t在[9000,9999]均匀抽取、运行在存活者中等权抽取。由于无突变，存活至H也保证末期窗口内两者始终存在。这是以H为生存终点的明确条件分布；不是默认等同于每个时点单独条件的理论QSD。","",
              "| 模式 | T/TW存活至H | N在整个窗口已灭绝 | 单策略吸收 | 条件T均值 | 条件T时点分布SD | T时点2.5%–97.5% |",
              "|---|---:|---:|---:|---:|---:|---|"]
    for b in brows:
        quant=b["pooled_share_quantiles"]
        lines.append(f"| {b['mode']} | {b['survivors_T_and_TW_at_H']}/50 | {b['N_extinct_all_terminal_periods']}/50 | {b['fixed_by_H']}/50 | {b['conditional_terminal_mean'][0]:.6f} | {b['pooled_share_sd'][0]:.6f} | [{quant[0][0]:.6f}, {quant[-1][0]:.6f}] |")
    lines += ["","上表时点分布SD刻画末期状态波动，不是均值标准误；时点分位区间也不是理论均衡的置信区间。完整T/TW/N条件均值、跨运行标准误、分位数、窗口变化及存活掩码均已保存。","",
              "| 模式 | T窗口后半减前半 | T最后窗口减上一窗口 | 末期每轮策略切换比例 |",
              "|---|---:|---:|---:|"]
    for b in brows:
        lines.append(f"| {b['mode']} | {b['early_late_terminal_mean_difference'][0]:.6g} | {b['previous_vs_last_window_mean_difference'][0]:.6g} | {b['terminal_switch_rate']:.6g} |")
    for b in brows:
        if b["fixed_by_H"]==0:
            lines += ["",f"{b['mode']}：本批50次运行未观察到截至H的单策略吸收；其有限H吸收概率的一侧95%精确零事件上界为 {b['zero_fixation_one_sided95_upper']:.4%}。它不限制H之后的吸收概率，也不能推出无限期永不吸收。"]
    lines += ["","expected 与 realized 即使具有相同条件平均漂移，也不具有相同转移方差。接近b的理论均衡时，expected中的真实与洗白期望收益趋同，模仿概率很小；realized仍有未识破125与被识破70的企业利润差，因而保留个体转换和群体波动。这是两个模式末期分布宽度不同的机制解释。","",
              "有限人口expected模式还应注意：若某人口规模恰可表示一个所有在场策略收益严格相等的混合状态，比例模仿可在该混合状态停止。不能笼统宣称所有纯模仿有限模型最终一定单策略吸收。本次n=2700不能精确表示18/55的份额，且停留若干轮不等于已证明吸收。","",
              f"![Case b](figures/case_b_quasi_stationary.png)","",
              "## 6. 原始结果、复现与局限","",
              "- `data/runs/<case>_<mode>/rep_XXX.npz`：所有10001个群体状态、10000轮转换矩阵、利润均值、切换数、realized识破数和每次运行元数据。",
              "- `data/checkpoints/<case>_<mode>/` 下同名 `_checkpoint.npz`：完整可续跑终态与6个RNG状态；不使用pickle读取。",
              "- `tables/paths/paths_*.csv`：每轮跨运行均值、分位带、ODE和离散平均映射；`tables/replicate_summary.csv`：每次窗口均值、终态与灭绝/吸收时点。",
              "- `data/case_b/case_b_terminal_*.npz`：b全部末期整数计数与H存活掩码，便于独立重算条件分布。",
              "- `metadata/manifest.json`：展开配置、软件版本、随机种子规则和源代码哈希；`validation/validation.json` 为实验门禁。",
              "- `validation/` 中的 `drift_test.csv/json`、`unit_tests.txt`、`ode_validation.json`：可审计验证记录。","",
              "核心实验并未进行人口规模、lambda或时长的系统敏感性扫描，也不进行经验校准。对b的结果仅作有限H条件分布与吸收观察，不将其写成无限期均衡证明。主实验的e=0隔离了识破抽样效应；带e=.05仅在漂移验证中测试，不能据此声称已完成带外部利润噪声的全部长期实验。","",
              "复现（Python需numpy；报告另需scipy、matplotlib，脚本自动将项目.python_packages加入搜索路径）：","",
              "工作目录为 2_ABM；重新实验须指定独立输出目录：",
              "```powershell","python tests/test_minimal_abm.py","python code/run_task3.py --phase validate --output task3_benchmark/reproductions/run_001","python code/run_task3.py --phase experiments --workers 4 --output task3_benchmark/reproductions/run_001","python code/analyze_task3.py --output task3_benchmark/reproductions/run_001","```","",
              "实验文件按配置及引擎哈希检查后复用，配置或引擎改变时拒绝复用旧文件；应选择新的输出目录。所有计算完成后重新读取400个文件核对人口守恒及转换矩阵的行列守恒。"]
    lines += ["", "[完整图注与视觉编码说明](captions.md)"]
    (artifact(out, "Task3_验证与结果报告.md")).write_text("\n".join(lines)+"\n",encoding="utf-8")


def main():
    import argparse
    parser=argparse.ArgumentParser(description="Analyze a new run, or inspect the preserved benchmark with --check.")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--check", action="store_true")
    args=parser.parse_args()
    out=args.output
    if args.check:
        from check_task3 import check
        print(json.dumps(check(out),ensure_ascii=False,indent=2))
        return
    require_writable_run(out)
    prepare(out)
    if not (artifact(out, "experiment_complete.json")).exists():raise RuntimeError("Experiments incomplete")
    groups,rows,brows,checks=summarize(out)
    figures(out,groups);report(out,rows,brows,checks)
    save_json(artifact(out, "analysis_complete.json"),{"groups":len(groups),"runs":sum(len(g["metas"]) for g in groups.values()),
                                         "analysis_source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                                         "all_conservation_checks_passed":True,"ode_max_tolerance_error":max(v["tolerance_check_max_abs"] for v in checks.values())})
    print(json.dumps({"summary":rows,"case_b":brows},ensure_ascii=False,indent=2))


if __name__=="__main__":main()
