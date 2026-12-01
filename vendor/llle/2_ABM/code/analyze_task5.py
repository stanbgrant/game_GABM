"""Summaries, long-run validation, paper figures and Task 5 report."""
import csv,json,hashlib,sys,os
from pathlib import Path
from collections import defaultdict
from minimal_abm import np
from run_task5 import OUT,ABM_ROOT,design,signature,save
from scipy.stats import ks_2samp


def write_csv(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def wilson(k,n):
    z=1.959963984540054;p=k/n;den=1+z*z/n
    center=(p+z*z/(2*n))/den
    half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return max(0.,min(p,center-half)),min(1.,max(p,center+half))


def load():
    rows=list(csv.DictReader((OUT/'tables/replicates.csv').open(encoding='utf-8')))
    for row in rows:
        for k,v in row.items():
            if k not in ['scenario','engine']:row[k]=float(v) if v else None
    groups=defaultdict(list)
    for row in rows:groups[row['scenario'],row['engine']].append(row)
    return groups


def summarize(groups):
    rows=[];lookup={}
    for (scenario,engine),data in groups.items():
        n=len(data);fixed=[r for r in data if r['fixation_time']>=0]
        row={'scenario':scenario,'engine':engine,'replicates':n,'n':int(data[0]['n']),'H':int(data[0]['H']),
             'fixation_probability':len(fixed)/n,'fixation_low95':wilson(len(fixed),n)[0],
             'fixation_high95':wilson(len(fixed),n)[1],
             'conditional_absorption_mean':float(np.mean([r['fixation_time'] for r in fixed])) if fixed else None,
             'conditional_absorption_median':float(np.median([r['fixation_time'] for r in fixed])) if fixed else None,
             'restricted_absorption_mean':float(np.mean([r['restricted_absorption_time'] for r in data])),
             'T_TW_survival_probability':sum(r['final_T']>0 and r['final_TW']>0 for r in data)/n,
             'coexistence_class_probability':sum(r['mean_T']>=.01 and r['mean_TW']>=.01 and r['mean_N']<=.01 for r in data)/n}
        for s in ['T','TW','N']:
            vals=np.array([r['mean_'+s] for r in data]);row['mean_'+s]=float(vals.mean());row['se_'+s]=float(vals.std(ddof=1)/np.sqrt(n))
            k=sum(r['extinction_'+s]>=0 for r in data)
            row['extinction_'+s]=k/n;row['extinction_'+s+'_low95'],row['extinction_'+s+'_high95']=wilson(k,n)
            code=['T','TW','N'].index(s);row['fixation_'+s]=sum(r['fixation_strategy']==code for r in data)/n
            row['within_window_variance_'+s]=float(np.mean([r['variance_'+s] for r in data]))
        for key in ['switching_all','switching_terminal','switching_before_absorption']:
            row[key]=None if data[0][key] is None else float(np.mean([r[key] for r in data]))
        rows.append(row);lookup[scenario,engine]=row
    write_csv(OUT/'tables/summary.csv',rows)
    return lookup


def long_validation(groups):
    fields=['mean_T','mean_TW','mean_N','switching_all','switching_terminal','restricted_absorption_time','fixation_strategy']
    threshold=.01/(len(design())*len(fields));rows=[]
    for spec in design():
        name=spec['name'];a=groups[name,'Mesa_M1'];b=groups[name,'NumPy_M1']
        for field in fields:
            test=ks_2samp([r[field] for r in a],[r[field] for r in b],method='exact')
            rows.append({'scenario':name,'field':field,'KS_D':float(test.statistic),'p_value':float(test.pvalue),
                         'bonferroni_threshold':threshold,'passed':bool(test.pvalue>=threshold)})
    write_csv(OUT/'validation/long_run_comparison.csv',rows)
    save(OUT/'validation/long_run_gate.json',{'passed':all(r['passed'] for r in rows),'tests':len(rows),
         'family_alpha':.01,'method':'Two-sample KS; Bonferroni; discrete data conservative. Non-rejection is not a universal equivalence proof.',
         'minimum_p':min(r['p_value'] for r in rows)})
    return rows


def one_step_interpretation():
    """Present conditional transition probabilities and drift in model units."""
    data=json.loads((OUT/'validation/validation.json').read_text(encoding='utf-8'))
    rows=[]
    for test in data['one_step']:
        counts=np.asarray(test['state']);q=counts/counts.sum()
        for engine,key in [('Mesa','mesa_mean'),('NumPy','numpy_mean')]:
            values=np.asarray(test[key]);joint=values[5:14].reshape(3,3)
            conditional=[[float(v/q[i]) for v in joint[i]] if q[i]>0 else [None]*3 for i in range(3)]
            rows.append({'state':test['state'],'parameters':test['parameters'],'engine':engine,
                'TW_detection_rate':float(values[0]),'payoff_class_order':['T','TW_nd','TW_d','N'],
                'payoff_class_masses':values[1:5].tolist(),'transition_probabilities_origin_T_TW_N':conditional,
                'expected_one_step_share_change':(values[14:17]-q).tolist(),
                'absent_origin': 'null means no firms of that origin; probability not estimated'})
    save(OUT/'validation/one_step_interpretation.json',rows)


def figures(summary):
    sys.path.insert(0,str(ABM_ROOT))
    os.environ.setdefault('MPLCONFIGDIR',str(ABM_ROOT/'.cache/matplotlib'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from shared.plotting.style import apply_paper_style,save_figure
    from shared.plotting.palette import STRATEGY_COLORS
    apply_paper_style()
    fig,axes=plt.subplots(2,4,figsize=(10,5.5),sharex=True,sharey=True)
    for col,case in enumerate('abcd'):
        for row,engine in enumerate(['Historical_M0','Mesa_M1']):
            folder=ABM_ROOT/f'task3_benchmark/data/runs/{case}_M0_realized' if row==0 else OUT/f'data/mesa/{case}'
            data=[]
            for path in sorted(folder.glob('rep_*.npz')):
                with np.load(path) as d:data.append(d['counts']/2700)
            mean=np.mean(data,axis=0);lo,hi=np.quantile(data,[.1,.9],axis=0)
            ax=axes[row,col];t=np.arange(len(mean))
            for k,s in enumerate(['T','TW','N']):
                ax.plot(t,mean[:,k],color=STRATEGY_COLORS[s],label=s)
                ax.fill_between(t,lo[:,k],hi[:,k],color=STRATEGY_COLORS[s],alpha=.12)
            ax.set_xscale('symlog',linthresh=10);ax.set_ylim(-.025,1.025)
            if row==0:ax.set_title(f'Case {case}')
            if col==0:ax.set_ylabel(('M0 realized' if row==0 else 'Mesa M1 core')+'\nStrategy share')
            if row==1:ax.set_xlabel('Round (symlog)')
    axes[0,3].legend(loc='center right');fig.tight_layout();save_figure(fig,OUT/'figures/benchmark_paths');plt.close(fig)
    names=[s['name'] for s in design()[:8]];labels=['a','b','c','d','slow','small T','extinct.','strong ext.']
    fig,axes=plt.subplots(1,2,figsize=(9,3.2))
    for offset,engine,label,color in [(-.18,'Historical_M0','M0 realized','#5E7387'),(.18,'Mesa_M1','Mesa M1','#B94A48')]:
        data=[summary[name,engine] for name in names];x=np.arange(8)+offset
        axes[0].bar(x,[d['mean_T'] for d in data],width=.35,color=color,label=label)
        vals=np.array([d['fixation_probability'] for d in data]);low=np.array([d['fixation_low95'] for d in data]);high=np.array([d['fixation_high95'] for d in data])
        axes[1].bar(x,vals,width=.35,color=color,label=label)
        axes[1].errorbar(x,vals,yerr=[vals-low,high-vals],fmt='none',ecolor='black',capsize=2,lw=.7)
    axes[0].set_ylabel('Terminal T share');axes[1].set_ylabel('Pure fixation probability (95% CI)')
    for ax in axes:ax.set_xticks(np.arange(8),labels,rotation=30);ax.set_ylim(0,1.08)
    axes[0].legend();fig.tight_layout();save_figure(fig,OUT/'figures/regime_comparison');plt.close(fig)


def report(summary,validation):
    main=[]
    for spec in design()[:8]:
        for engine,label in [('Historical_M0','M0 realized（原存档）'),('Mesa_M1','Mesa M1'),('NumPy_M1','NumPy M1')]:
            d=summary[spec['name'],engine];tm=d['conditional_absorption_mean']
            main.append(f"| {spec['name']} | {label} | {d['mean_T']:.4f}/{d['mean_TW']:.4f}/{d['mean_N']:.4f} | {d['fixation_probability']:.0%} | {'—' if tm is None else f'{tm:.1f}'} | {d['T_TW_survival_probability']:.0%} |")
    robust=[]
    for spec in design()[8:]:
        a=summary[spec['name'],'Mesa_M1'];b=summary[spec['name'],'NumPy_M0_supplement']
        robust.append(f"| {spec['name']} | {spec['n']} | {spec['H']} | {spec['R']} | {a['mean_T']:.4f}/{a['mean_TW']:.4f}/{a['mean_N']:.4f} | {a['fixation_probability']:.0%} | {b['mean_T']:.4f} | {b['fixation_probability']:.0%} |")
    switching=[]
    for spec in design()[:8]:
        old='Historical_M0' if spec['name'] in 'abcd' else 'NumPy_M0_supplement'
        a=summary[spec['name'],old];b=summary[spec['name'],'Mesa_M1']
        switching.append(f"| {spec['name']} | {a['switching_all']:.6f} | {b['switching_all']:.6f} | {a['switching_terminal']:.6f} | {b['switching_terminal']:.6f} | {a['switching_before_absorption']:.6f} | {b['switching_before_absorption']:.6f} |")
    mech=json.loads((OUT/'validation/validation.json').read_text(encoding='utf-8'))
    complete=json.loads((OUT/'metadata/complete.json').read_text(encoding='utf-8'))
    text=f'''# Task 5：Mesa Simple Baseline ABM 与 NumPy 交叉验证

完成日期：2026-10-06。冻结版本：`M1_core-1.0.0`。本任务只研究策略更新规则的替换，不开展正式参数敏感性或校准。

## 1. 结论与适用范围

**仅替换策略更新规则就改变了本组基础模型的长期 regime。** 在 n=2700、H=10000、每点 50 次重复、初值 (0.04,0.03,0.93) 下，Mesa M1 的 a、b、c 均吸收为 TW，d 吸收为 T；四个代表性边界点也全部吸收为 TW。原 M0 的 a 为 N、b 为 T/TW 共存。因而本次 a–d 基准不再重现原来的四类结果，case b 共存在观察时域内消失。

此结论限定于冻结的全局可见、实现收益、无记忆模型及所选点，**不证明整个参数域中 N 或共存绝不可能存在**。不能用 50 次全部吸收宣称真实吸收概率严格为 1；50/50 的 Wilson 95% 区间为 [{wilson(50,50)[0]:.4f},1]，0/50 的上界为 {wilson(0,50)[1]:.4f}。

## 2. 模型与唯一变更

三策略 T/TW/N，固定 phi、sigma、c、g、mu、rho、nu、beta。识破率 alpha=y^beta/(x^beta+y^beta)，theta=max(alpha-nu,0)。无声明者 x=y=0 时约定 alpha=0。收益分别为 phi(1+sigma-c+g)、phi、phi(1+sigma-mu)、phi(1-rho)。被识破 TW 不重复扣 mu；没有外部收益噪声。

当期 s_t 决定识破与收益，所有企业结算后确定全局最高实现收益 M_t。将达到最高收益的企业当前策略组成集合 S*（包含自己）；仅当 S* 为单一策略时，非该策略的企业以 **1-pi_i/M_t** 的概率模仿，否则留在原策略。跨策略精确并列最优时所有企业保持原策略；同策略多人并列不妨碍模仿。等号使用精确浮点相等，未引入近似并列容差。

基础 m=1、zeta=0；全局可见；peer、profit-scale feedback、动态 c/nu/g、声誉、长期惩罚、突变均关闭。当前结算收益就是一期窗口，不读取初始化利润历史。Mesa AgentSet 按 settle → choose → commit 三阶段同步激活；choose 不修改任何当前策略。每次识破仅影响本期 TW 收益。

| 项目 | M0_realized | M1_core |
|---|---|---|
| 收益与识破 | 相同 | 相同 |
| 参照 | 随机全局企业，可抽到自己 | 全局最高实现收益企业策略集合，含自己 |
| 概率 | lambda × max(pi_j-pi_i,0)/收益范围，lambda=0.1 | 唯一最佳策略时 1-pi_i/M_t |
| 同步时序 | 当期结算后同步选择 | 相同 |
| 记忆、网络及动态机制 | 关闭 | 关闭 |

因此吸收速度变化归因于**整个更新规则**，其中同时包含参照选择与概率归一化的改变。没有额外把 M0 的 lambda=0.1 乘入 Ille 公式，也没有声称已单独识别“最佳对象选择”在匹配更新强度后的作用。

Ille 口径遵循项目 [Task1 机制审计](../docs/Task1_Ille原论文ABM机制表.md) 的 4.5–4.8 节，采用其已声明的收益口径一致化和均匀阈值约定，不称为原作者完整代码复现。Mesa 框架使用官方 [AgentSet 激活接口](https://mesa.readthedocs.io/v3.5.1/tutorials/2_agent_activation.html)，锁定 3.5.1。

## 3. 三层验证

1. **机制级**：24 个案例–状态组合，与已验证 M0 NumPy 结算函数对照 alpha、theta、四类收益、识破掩码，并检查人口守恒、转移矩阵行列、策略缺席、跨策略并列、识破时点与下一期处罚不延续。另检验 beta 的极端值。全部通过。
2. **单步统计**：5 个固定群体条件，每套实现每条件 6000 次独立一步抽样。比较 TW 识破率、四类收益分布质量、完整 3×3 转移矩阵频率及下一期份额（减去相同初值即预期单步变化）。检验阈值为 6×均值差标准误+1/R；该部分为正态近似诊断。同时以识破理论概率为外部参照。全部通过。
3. **完整分布补强**：4 个 n=6 小人口条件，逐项穷举识破子集与个体选择，得到精确联合计数分布；Mesa 与 NumPy 计数核分别 12000 次抽样。使用 Weissman L1 分布无关界，8 个检验总 alpha=0.01，全部通过。M0 边界补测核另在 4 个条件各 30000 次抽样对照原 M0 个体转移律，全部通过。
4. **长期交叉验证**：15 个场景的 Mesa 与 NumPy M1 各 {complete['mesa_runs']} 次路径，比较末期三份额、全期/末期 switching、受限吸收时间和吸收策略。共 {len(validation)} 个双样本 KS 检验，Bonferroni 总 alpha=0.01，最小 p={min(r['p_value'] for r in validation):.6g}，全部通过。离散分布下 KS 较保守；未拒绝分布一致不等于证明任意参数、任意时域的数值等价。

代码不是 Mesa 外壳调用 NumPy 内核：Mesa 的收益、识破、最优集合和个体切换独立实现；NumPy 个体参考与四收益类别计数核单独实现。只共享参数容器与实验初始化约定。随机流不同，不要求同 seed 逐个 agent 路径一致。

详见 [机制及统计结果](validation/validation.json)、[条件转移概率与一步漂移](validation/one_step_interpretation.json)、[长期逐项检验](validation/long_run_comparison.csv)、[测试源码](../tests/test_task5.py)。

## 4. 实验设计与历史基准复用

固定 phi=100、sigma=0.4、c=0.6、mu=0.15、rho=0.3、beta=1。主实验 n=2700、H=10000、末期窗口 s_9000,…,s_9999、R=50；状态 s_H 单列为终态。初始人数按最大余数法分配为 (108,81,2511)。

| 点 | g | nu | 来源 |
|---|---:|---:|---|
| a | .10 | .30 | Task3 |
| b | .30 | .40 | Task3 |
| c | .30 | .85 | Task3 |
| d | .50 | .50 | Task3 |
| edge_slow | .10 | .55 | Task4 慢收敛诊断 |
| edge_small_T | .30 | .725 | Task4 极小共存份额诊断 |
| edge_extinction | .24 | .60 | Task4 随机灭绝诊断 |
| edge_strong_extinction | .36 | .825 | Task4 高灭绝诊断 |

Task3–4 没有重新扫描、重写或覆盖。直接读取原 a–d 个体路径和 Task4 四点存档作为 M0 主比较。Task4 未存 switching，因此仅在这四点增加独立 Task5 M0 补测，用于 switching 表；它不是原存档 seed 的恢复。七个 b 附近轻量稳健性场景另跑 M0 对照。总表含 {complete['runs']} 条路径记录，其中 400 条来自历史存档，其余为 Task5 新计算。

NumPy 高性能核按当期 TW 识破人数分成 T/TW未识破/TW识破/N 四类，再条件独立抽样切换人数；不使用期望收益替代实现收益。纯策略吸收后群体构成精确延长到 H，switching=0；不把未模拟的吸收后识破事件当作已观察数据。

## 5. a–d 与边界结果

末期份额是末期窗口均值的跨重复均值。“吸收”严格指纯策略人数达到 n，不使用 99% 分类阈值。吸收时间从 s_0 计，更新一次后成为 s_1；未吸收到 H 为右删失。下表时间为**已吸收样本条件均值**，“—”表示无人吸收。另在汇总表报告 min(tau,H) 的跨样本均值，不把删失者当作在 H 吸收。

| 点 | 实现 | 末期 T/TW/N | 纯策略吸收概率 | 条件平均吸收时间 | 终态 T与TW同时存活 |
|---|---|---|---:|---:|---:|
{chr(10).join(main)}

![a–d 路径](figures/benchmark_paths.png)

图：每点 50 次均值及 10%–90% 路径分位带；横轴 symlog，0–10 线性，此后对数。色彩在 M0/M1 间保持一致。

![regime 对照](figures/regime_comparison.png)

图：末期 T 份额与严格吸收概率；误差棒为点态 Wilson 95% 区间。

### Switching 的口径

每期切换率为改变策略的人数/n。同策略模仿不算切换。全期均值含吸收后的零值，不能单独表示行为更新速度；因此另报告末期窗口和吸收前均值（未吸收者使用全期）。边界 M0 行为独立补测，其他 M0 行为原路径。

| 点 | M0全期 | M1全期 | M0末期 | M1末期 | M0吸收前 | M1吸收前 |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(switching)}

逐重复的 T/TW/N 灭绝时点、吸收类型和时间、窗口波动与切换率均保存在 [replicates.csv](tables/replicates.csv)，灭绝与固定概率及区间保存在 [summary.csv](tables/summary.csv)。边界概率差比较的是有限 H 的不同机制结果，不是对原理论相图边界的重新拟合。

## 6. 为什么 case b 共存消失

case b 的四收益为 T=110、TW未识破=125、TW识破=70、N=100。当期至少一名 TW 未被识破时，TW 是唯一全局最佳策略。因此 T 以 1-110/125=0.12、N 以 1-100/125=0.20 的概率转向 TW；当期被识破 TW 也不会因为同策略模仿而离开 TW。识破对 TW 的低收益只有在所有 TW 同时被识破、最佳策略发生改变时才会促使它退出。

固定状态下该例外事件概率为 theta^(n_TW)。初始 theta=3/7-0.4≈0.02857、n_TW=81，该概率极小。群体较大时，全局最高收益选择会持续看到幸运的未识破 TW，明显弱化原 M0 中平均收益差形成的负反馈。这里的“弱化”是行为规则造成的，并没有修改识破率或惩罚金额。

结果回答四个问题：①原四类 regime 未在 a–d 同时保留；②本组点 M1 更快进入纯策略，但速度差含概率归一化差异；③case b 共存显著脆弱并消失；④四个所选边界点的 TW 吸收概率均为 100%，其中三个较原 M0 上升，一个原本已为 100% 而吸收明显加快。由于不是边界全扫描，不能声称已证明整个边界上的系统规律。

## 7. 轻量稳健性

仅以 b 为中心，分别改变人口、时域、重复数，以及 g/nu/rho 各一个小扰动。R100 是独立新批次，不是从主样本挑选。没有网格、全局灵敏度指数、参数排序或经验校准。

| 场景 | n | H | R | Mesa末期 T/TW/N | Mesa吸收概率 | M0末期T | M0吸收概率 |
|---|---:|---:|---:|---|---:|---:|---:|
{chr(10).join(robust)}

g029 表示 g=.29，nu041 表示 nu=.41，rho031 表示 rho=.31，其余经济参数保持 b。所检查扰动下 M1 的 TW 吸收结果保持；只支持这些局部检查，不能当作正式敏感性结论。

## 8. 冻结、复现与下一阶段接口

独立入口：`python code/m1_core.py --n 2700 --steps 1000 --seed 20261005`。Python 接口为 `M1Core(strategies, CoreParameters(...), seed)`；调用 `model.step()` 后读取 `model.last` 与 `model.counts()`。Mesa 的 step 包装器不传回用户方法返回值，调用者不依赖其返回值。

在 `2_ABM` 目录使用隔离环境安装 `requirements-task5.txt` 后：

```powershell
python tests/test_task5.py
python code/run_task5.py --workers 4
python code/analyze_task5.py
```

运行器检查验证源码签名，拒绝复用源码或设计不一致的数据。固定代码、参数设计、随机种子、软件版本与校验值分别在 [manifest.json](metadata/manifest.json) 和 [freeze.json](metadata/freeze.json)。[冻结规范](../docs/Task5_M1_core冻结规范.md) 明确下一阶段只校准参数，不默默改变行为规则。

后续 calibration 可以把该版本作为 simple baseline；但必须正视它在这些基准点表现出的全局极值选择与快速 TW 吸收。如果经验目标要求长期 T/TW 共存，不能假定这个冻结规则天然满足，或把不匹配简单归因于 Mesa。改变信息范围、记忆、惯性等应新建模型版本并另行验证。
'''
    (OUT/'Task5_结果报告.md').write_text(text,encoding='utf-8')


def freeze(validation):
    if not all(r['passed'] for r in validation):raise RuntimeError('Long-run validation failed; baseline not frozen')
    manifest=json.loads((OUT/'metadata/manifest.json').read_text(encoding='utf-8'))
    if manifest['source_hashes']!=signature():raise RuntimeError('Source changed after experiment')
    files=[ABM_ROOT/'code/m1_core.py',ABM_ROOT/'code/m1_numpy_reference.py',ABM_ROOT/'code/run_task5.py',
           ABM_ROOT/'code/analyze_task5.py',ABM_ROOT/'tests/test_task5.py',ABM_ROOT/'requirements-task5.txt',
           OUT/'metadata/manifest.json',OUT/'validation/validation.json',OUT/'tables/replicates.csv',OUT/'tables/summary.csv',OUT/'Task5_结果报告.md',
           ABM_ROOT/'docs/Task5_M1_core冻结规范.md']
    save(OUT/'metadata/freeze.json',{'version':'M1_core-1.0.0','status':'frozen_for_parameter_calibration',
         'date':'2026-10-06','all_validation_passed':True,'experiment_signature':manifest['signature'],
         'sha256':{str(p.relative_to(ABM_ROOT)).replace('\\','/'):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}})


if __name__=='__main__':
    groups=load();summary=summarize(groups);validation=long_validation(groups)
    if not all(r['passed'] for r in validation):raise RuntimeError('Long validation failed')
    one_step_interpretation();figures(summary);report(summary,validation);freeze(validation)
    print('Task5 report, figures, long validation and freeze complete.')
