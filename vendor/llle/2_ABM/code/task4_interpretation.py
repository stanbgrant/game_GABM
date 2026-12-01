"""Data-driven narrative and attribution tables for the completed sweep."""
import csv
from minimal_abm import np

def add_interpretation(out,lines,rows,metrics):
    formal=[r for r in rows if 'coarse' in r['tags'] and r['theory_regime']!='Critical']
    headline=['**结论：本次网格检验支持理论四分区的整体结构，但边界附近的偏差包含慢收敛、分类分辨率和随机灭绝三种不同现象，不能统称为同一种噪声效应。**','',
        '主扫描为 162700 次点–模式–seed 实验；另外完成四个基准点的两组预设规则诊断共 800 次，以及四个边界点的两组探索性诊断共 800 次。总计 164300 次。以下结论限定于所扫描参数、人口、初值及有限时域，不构成整个连续参数平面或无限时域的数学证明。','']
    lines[4:4]=headline
    extra=['','## 6. 对偏差来源的具体解释','',
        '所有存在失配的粗网格点均位于理论有效边界一个粗网格距离内；距离超过两个网格单位的 1079 个非临界点，在两种模式及三种分类阈值下均未观察到失配。“未观察到”不表示相应真实概率严格为零。','',
        'Expected 的 15 个有失配粗网格点中，10 个位于 g<0.20、nu=0.55：TW 略占优，但 H=10000 时仍残留传统企业，窗口均值继续移动。其余 5 个点的理论 T 共存份额低于 1%，按预设阈值被分到 TW；这 5 点按同一阈值处理理论份额后失配为零，而且基准 expected 未发生纯策略吸收。','',
        '因此，不能把“分类为 TW”直接解释成“T 已灭绝”。逐点表中 classification 与 fixation 分别记录。','',
        '| 模式 | 原始理论标签失配率 | 同阈值理论份额分类后的失配率 |','|---|---:|---:|']
    for mode in ['M0_expected','M0_realized']:
        selected=[r for r in formal if r['mode']==mode]
        extra.append(f"| {mode} | {np.mean([r['mismatch_probability'] for r in selected]):.3%} | {np.mean([r['epsilon_aware_mismatch'] for r in selected]):.3%} |")
    extra+=['','Realized 中，即使理论 T 份额高于 1%，靠近共存边界仍可能吸收为 TW。例如 (g,nu)=(0.24,0.60)，理论 x*=0.01818，基准 n=2700、H=10000 下，35/50 次已吸收为 TW。这个差异不能由 1% 分类阈值单独解释。', '',
        '### 6.1 时域与人口的探索性对照','',
        '以下四点是在观察主扫描后选取，仍各用 50 个独立 seeds；它们是解释性诊断，未用于修改主结果或重新挑选分类阈值。不同批次使用独立种子，比例差异也有 Monte Carlo 不确定性。', '',
        '| 模式 | g | nu | 条件 | 失配率 | 吸收比例 |','|---|---:|---:|---|---:|---:|']
    file=out/'tables/exploratory_boundary_diagnostics.csv'
    if file.exists():
        for r in csv.DictReader(file.open(encoding='utf-8-sig')):
            condition='H=20000,n=2700' if r['cohort']=='edge_longer_horizon' else 'H=10000,n=5400'
            extra.append(f"| {r['mode']} | {r['g']} | {r['nu']} | {condition} | {float(r['followup_mismatch']):.0%} | {float(r['followup_fixation']):.0%} |")
    else:extra+=['','探索性诊断文件尚未生成。']
    extra+=['',
        '在 (0.10,0.55)，expected 延长至 H=20000 后失配从 100% 降至 0%，但只增大人口仍为 100%，支持有限时域慢收敛的解释。Realized 对应失配从 88% 降至 2%。', '',
        '在 (0.24,0.60)，realized 延长时域后吸收比例由 70% 升至 96%；保持 H=10000 并将 n 增至 5400，吸收比例降至 20%。在 (0.36,0.825) 也观察到方向一致的变化。更长时域给随机灭绝更多机会，不能笼统预期随机模型“越久越接近确定性共存”。', '',
        '在 (0.30,0.725)，expected 的极小共存份额约为 0.00227；延时或增大人口均不改变 1% 阈值下的分类失配。Realized 在这几批次中则均吸收为 TW，两个模式的同一个分类标签具有不同机制。', '',
        '预设规则选择的四个原 Task 3 基准点，在 H=20000 和 n=5400 两项对照中仍均未观察到分类失配。它们支持内部区域的稳健性，但不能代表对整个参数平面的完整人口/时域稳健性扫描。', '',
        '### 6.2 对后续研究的含义','',
        '可以把 Task 4 作为“固定 M0 的整体相图与理论结构一致”的有限样本证据，进而进入 Task 5 更新规则对照。后续对照必须保留相同的临界点、分类阈值、时域及吸收统计口径，否则更新规则的效应可能与有限期/有限人口效应混淆。', '',
        '特别是共存区域，应同时保留无条件末期份额、存活条件下的末期份额和吸收概率；不得删除灭绝运行来提高理论匹配率，也不得将这些有限期条件统计称为已证明的无限期准平稳分布。']
    return lines+extra
