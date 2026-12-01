"""Theory comparison and paper figures for the finite-horizon Task 4 sweep."""
import argparse,csv,json,hashlib,os,sys
from pathlib import Path
from minimal_abm import np
from paths import ABM_ROOT,CACHE_DIR
from task4_design import OUT,REGIMES,theory,classify,boundary_distance
from run_task4 import save,execute
sys.path.insert(0,str(ABM_ROOT));os.environ.setdefault('MPLCONFIGDIR',str(CACHE_DIR/'matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap,BoundaryNorm
from matplotlib.patches import Patch
from shared.plotting.style import apply_paper_style,style_axes,save_figure,add_panel_label,FOUR_PANEL
from shared.plotting.palette import REGIME_COLORS,BOUNDARY_LINESTYLES
from shared.plotting.labels import LABELS,MODE_LABELS

def csvwrite(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)

def load(out):
    manifest=json.loads((out/'metadata/manifest.json').read_text(encoding='utf-8'))
    assert json.loads((out/'metadata/complete.json').read_text(encoding='utf-8'))['signature']==manifest['signature']
    cfg=manifest['config'];groups={}
    for mode in cfg['modes']:
        files=sorted((out/'data/seeds').glob(mode+'_seed_*.npz'));assert len(files)==cfg['replicates']
        records=[]
        for p in files:
            with np.load(p,allow_pickle=False) as d:
                assert str(d['signature'])==manifest['signature']
                np.testing.assert_array_equal(d['point_ids'],[p['id'] for p in manifest['points']])
                assert np.all(d['final_counts']>=0) and np.all(d['final_counts'].sum(axis=-1)==cfg['population'])
                assert np.all(d['terminal_sum'].sum(axis=-1)==cfg['population']*cfg['terminal_window'])
                assert np.all(d['snapshots'].sum(axis=-1)==cfg['population'])
                records.append({k:d[k].copy() for k in ['terminal_sum','terminal_squares','early_sum','late_sum','previous_sum','final_counts','fixation_time','extinction_times']})
        group={k:np.stack([r[k] for r in records]) for k in records[0]}
        n=cfg['population'];w=cfg['terminal_window'];group['means']=group['terminal_sum']/(n*w)
        group['classes']=classify(group['means'],cfg['epsilon'])
        group['within_var']=np.maximum(group['terminal_squares']/(w*n*n)-group['means']**2,0)
        group['split']=(group['late_sum']-group['early_sum'])/(n*(w//2))
        group['previous_diff']=group['means']-group['previous_sum']/(n*w)
        groups[mode]=group
    return manifest,groups

def wilson(k,n):
    z=1.959963984540054;p=k/n;d=1+z*z/n
    center=(p+z*z/(2*n))/d;half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0,float(center-half)),min(1,float(center+half))

def summarize(out,manifest,groups):
    pts=manifest['points'];cfg=manifest['config'];rows=[];metrics=[]
    truths=[theory(p['g'],p['nu']) for p in pts];codes=np.array([REGIMES.index(t['regime']) for t in truths])
    distances=np.array([boundary_distance(p['g'],p['nu']) for p in pts]);coarse=np.array(['coarse' in p['tags'] for p in pts]);critical=codes==5
    for mode,d in groups.items():
        q=d['means'];classes=d['classes'];r=len(q);counts=np.stack([(classes==j).sum(axis=0) for j in range(5)],axis=-1)
        winners=counts.argmax(axis=1);consensus=counts.max(axis=1)/r;winners[consensus<cfg['point_consensus']]=4
        mismatch=np.mean(classes!=codes,axis=0);mismatch[critical]=np.nan
        d.update({'mismatch':mismatch,'map':winners,'truth':codes,'distances':distances,'coarse':coarse})
        for j,p in enumerate(pts):
            th=truths[j];alive=(d['final_counts'][:,j,0]>0)&(d['final_counts'][:,j,1]>0)
            totalfix=int((d['fixation_time'][:,j]>=0).sum());matched=int((classes[:,j]==codes[j]).sum())
            ci=wilson(r-matched,r) if not critical[j] else (None,None)
            theor_class=int(classify(th['shares'],cfg['epsilon'])) if th['shares'] is not None else None
            row={'point_id':p['id'],'g':p['g'],'nu':p['nu'],'tags':'|'.join(p['tags']),'mode':mode,'theory_regime':th['regime'],
                'critical_boundary':th['boundary'],'ABM_consensus_regime':REGIMES[winners[j]],'consensus_probability':float(consensus[j]),
                'mismatch_probability':None if critical[j] else float(mismatch[j]),'mismatch_wilson95_low':ci[0],'mismatch_wilson95_high':ci[1],
                'theory_class_at_epsilon':REGIMES[theor_class] if theor_class is not None else None,
                'epsilon_aware_mismatch':float(np.mean(classes[:,j]!=theor_class)) if theor_class is not None else None,
                'boundary_distance_grid_units':float(distances[j]),'replicates':r,'n':cfg['population'],'horizon':cfg['horizon'],
                'fixation_count':totalfix,'fixation_probability':totalfix/r,'T_TW_survival_probability':float(alive.mean()),
                'fixation_zero_event_one_sided95_upper':float(1-.05**(1/r)) if totalfix==0 else None,
                'split_window_max_abs_mean_change':float(np.max(abs(d['split'][:,j].mean(axis=0)))),
                'previous_window_max_abs_mean_change':float(np.max(abs(d['previous_diff'][:,j].mean(axis=0))))}
            for k,name in enumerate(['T','TW','N']):
                row['mean_'+name]=float(q[:,j,k].mean());row['se_'+name]=float(q[:,j,k].std(ddof=1)/np.sqrt(r))
                row['theory_'+name]=th['shares'][k] if th['shares'] is not None else None
                row['within_window_variance_'+name]=float(d['within_var'][:,j,k].mean())
                row['survivor_conditional_mean_'+name]=float(q[alive,j,k].mean()) if np.any(alive) else None
            for k,label in enumerate(REGIMES[:5]):row['prob_'+label]=float(counts[j,k]/r)
            rows.append(row)
        for eps in cfg['epsilon_sensitivity']:
            cls=classify(q,eps);mm=(cls!=codes)
            for region,mask in [('all',coarse&~critical),('near_le_1',coarse&~critical&(distances<=1)),('far_gt_2',coarse&~critical&(distances>2))]:
                perseed=mm[:,mask].mean(axis=1)
                metrics.append({'mode':mode,'epsilon':eps,'region':region,'points':int(mask.sum()),
                    'mean_mismatch_probability':float(perseed.mean()),'seed_cluster_se':float(perseed.std(ddof=1)/np.sqrt(r)),
                    'points_with_any_mismatch':int(np.any(mm[:,mask],axis=0).sum())})
    csvwrite(out/'tables/point_summary.csv',rows);csvwrite(out/'tables/mismatch_summary.csv',metrics)
    save(out/'tables/mismatch_summary.json',metrics)
    return rows,metrics

def boundaries(ax):
    ax.plot([.2,.2],[0,.3/.55],color='black',lw=1.2,ls=BOUNDARY_LINESTYLES['g=c-sigma'])
    ax.plot([.45,.45],[0,1],color='black',lw=1.2,ls=BOUNDARY_LINESTYLES['g=c-mu'])
    ax.plot([0,.2],[.3/.55]*2,color='black',lw=1.2,ls=BOUNDARY_LINESTYLES['nu2_star'])
    g=np.linspace(.2,.45,101);ax.plot(g,(g+.1)/.55,color='black',lw=1.2,ls=BOUNDARY_LINESTYLES['nu1_star'])
    ax.set_xlim(0,.7);ax.set_ylim(0,1);ax.set_xlabel(r'Technology gain, $g$');ax.set_ylabel(r'Mimicry efficiency, $\nu$');style_axes(ax)

def matrix(pts,values):
    result=np.full((41,36),np.nan)
    for p,v in zip(pts,values):
        if 'coarse' in p['tags']:result[round(p['nu']/.025),round(p['g']/.02)]=v
    return result

def plots(out,manifest,groups):
    apply_paper_style();pts=manifest['points'];gx=np.linspace(0,.7,36);ny=np.linspace(0,1,41)
    colors=[REGIME_COLORS[k] for k in REGIMES[:4]]+['#999999','#FFFFFF'];cmap=ListedColormap(colors);norm=BoundaryNorm(np.arange(-.5,6.5),6)
    fig,axs=plt.subplots(1,3,figsize=(7.2,3.5),constrained_layout=True)
    fields=[next(iter(groups.values()))['truth'],groups['M0_expected']['map'],groups['M0_realized']['map']]
    for ax,data,title,label in zip(axs,fields,['Theory','Expected','Realized'],'abc'):
        ax.pcolormesh(gx,ny,matrix(pts,data),cmap=cmap,norm=norm,shading='nearest',rasterized=False);boundaries(ax);ax.set_title(title);add_panel_label(ax,label)
        for xx,yy,name in [(.08,.25,'N'),(.12,.83,'TW'),(.32,.28,'T/TW'),(.58,.5,'T')]:
            ax.text(xx,yy,name,ha='center',va='center',fontsize=9,color='black')
    fig.legend(handles=[Patch(facecolor=c,edgecolor='#555555',label=l) for c,l in zip(colors,REGIMES)],loc='outside lower center',ncol=3)
    save_figure(fig,out/'figures/theory_vs_abm_phase');plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(7,3.5),constrained_layout=True)
    for ax,(mode,d),label in zip(axs,groups.items(),'ab'):
        im=ax.pcolormesh(gx,ny,matrix(pts,d['mismatch']),cmap='Greys',vmin=0,vmax=1,shading='nearest',rasterized=False)
        boundaries(ax);ax.set_title(MODE_LABELS[mode]);add_panel_label(ax,label)
        ax.axvline(.2,color='#888888',lw=2,alpha=.5)
    fig.colorbar(im,ax=axs,label='Mismatch probability',shrink=.9)
    save_figure(fig,out/'figures/mismatch_map');plt.close(fig)
    fig,axs=plt.subplots(2,3,figsize=FOUR_PANEL,constrained_layout=True)
    for i,(mode,d) in enumerate(groups.items()):
        for k,name in enumerate(['T','TW','N']):
            ax=axs[i,k];im=ax.pcolormesh(gx,ny,matrix(pts,d['means'].mean(axis=0)[:,k]),cmap='viridis',vmin=0,vmax=1,shading='nearest',rasterized=False)
            boundaries(ax);ax.set_title(f'{MODE_LABELS[mode]}: {name}');add_panel_label(ax,'abcdef'[i*3+k])
            if k>0:ax.set_ylabel('')
    fig.colorbar(im,ax=axs.ravel().tolist(),label='Terminal-window mean share',shrink=.8)
    save_figure(fig,out/'figures/terminal_share_heatmaps');plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(7,3.5),constrained_layout=True)
    refined=np.array(['refined' in p['tags'] for p in pts]);g=np.array([p['g'] for p in pts]);nu=np.array([p['nu'] for p in pts])
    for ax,(mode,d),label in zip(axs,groups.items(),'ab'):
        im=ax.scatter(g[refined],nu[refined],c=d['mismatch'][refined],cmap='Greys',vmin=0,vmax=1,s=18,edgecolors='#777777',linewidths=.4)
        boundaries(ax);ax.set_title(MODE_LABELS[mode]);add_panel_label(ax,label)
    fig.colorbar(im,ax=axs,label='Mismatch probability',shrink=.9)
    save_figure(fig,out/'figures/refined_boundary_checks');plt.close(fig)

def boundary_table(out,manifest,groups):
    pts=manifest['points'];rows=[];rng=np.random.default_rng(40404)
    def crossing(axis,prob):
        indices=np.where(prob>=.5)[0]
        if not len(indices) or indices[0]==0:return None
        j=indices[0];return (axis[j-1]+axis[j])/2,axis[j-1],axis[j]
    for mode,d in groups.items():
        slices=[]
        for g in np.linspace(0,.44,23):
            if abs(g-.2)<1e-8:continue
            ids=[i for i,p in enumerate(pts) if 'coarse' in p['tags'] and abs(p['g']-g)<1e-8]
            slices.append(('nu2' if g<.2 else 'nu1','g',float(g),'nu',ids,1,.3/.55 if g<.2 else (g+.1)/.55))
        for nu in np.linspace(0,1,41):
            ids=[i for i,p in enumerate(pts) if 'coarse' in p['tags'] and abs(p['nu']-nu)<1e-8]
            slices.append(('g_upper','nu',float(nu),'g',ids,3,.45))
            if nu<.3/.55:slices.append(('g_lower','nu',float(nu),'g',ids,-1,.2))
        for boundary,fixed,value,var,ids,target,truth in slices:
            ids=sorted((i for i in ids if theory(pts[i]['g'],pts[i]['nu'])['regime']!='Critical'),key=lambda i:pts[i][var]);axis=np.array([pts[i][var] for i in ids])
            labels=d['classes'][:,ids];event=(labels==target) if target>=0 else (labels!=0)
            prob=event.mean(axis=0);cross=crossing(axis,prob)
            boots=[]
            for _ in range(200):
                b=crossing(axis,event[rng.integers(0,len(event),len(event))].mean(axis=0))
                if b:boots.append(b[0])
            rows.append({'mode':mode,'boundary':boundary,'fixed_parameter':fixed,'fixed_value':value,'scan_parameter':var,'theory_boundary':truth,
                'crossing_estimate':float(cross[0]) if cross else None,'bracket_low':float(cross[1]) if cross else None,'bracket_high':float(cross[2]) if cross else None,
                'signed_error':float(cross[0]-truth) if cross else None,'absolute_error':float(abs(cross[0]-truth)) if cross else None,
                'theory_inside_bracket':bool(cross[1]-1e-10<=truth<=cross[2]+1e-10) if cross else None,
                'bootstrap_low':float(np.quantile(boots,.025)) if boots else None,'bootstrap_high':float(np.quantile(boots,.975)) if boots else None,
                'valid_bootstraps':len(boots),'downward_probability_steps':int(np.sum(np.diff(prob)<-.001)),
                'interpretation':'First empirical 50% classification crossing after excluding critical parameter points; threshold/horizon dependent, not a consistent phase-boundary estimator'})
    csvwrite(out/'tables/boundary_error_summary.csv',rows)
    return rows

def diagnostics(out,manifest,groups,workers):
    pts=manifest['points'];d=next(iter(groups.values()));risk=np.maximum(groups['M0_expected']['mismatch'],groups['M0_realized']['mismatch'])
    candidates=[i for i in range(len(pts)) if np.isfinite(risk[i]) and risk[i]>0 and d['distances'][i]>2]
    ids=sorted(candidates,key=lambda i:(-risk[i],i))[:12]
    reason='highest off-boundary mismatch probability'
    if not ids:
        ids=[i for i,p in enumerate(pts) if (p['g'],p['nu']) in [(.1,.3),(.3,.4),(.3,.85),(.5,.5)]];reason='no off-boundary mismatches; four benchmark cases'
    selected=[pts[i] for i in ids];save(out/'metadata/diagnostic_selection.json',{'reason':reason,'points':selected,'selection_uses_formal_results':True})
    rows=[]
    for cohort,label,n,h in [(1,'longer_horizon',2700,20000),(2,'larger_population',5400,10000)]:
        cfg=dict(manifest['config']);cfg.update(population=n,horizon=h);folder=out/'diagnostics'/label
        execute(cfg,selected,folder,workers,cohort)
        dm,dg=load(folder)
        for mode,q in dg.items():
            for j,p in enumerate(selected):
                code=REGIMES.index(theory(p['g'],p['nu'])['regime']);original=groups[mode]
                rows.append({'diagnostic':label,'mode':mode,'point_id':p['id'],'g':p['g'],'nu':p['nu'],'n':n,'horizon':h,
                    'baseline_mismatch_probability':float(original['mismatch'][p['id']]),'diagnostic_mismatch_probability':float(np.mean(q['classes'][:,j]!=code)),
                    'mean_T':float(q['means'][:,j,0].mean()),'mean_TW':float(q['means'][:,j,1].mean()),'mean_N':float(q['means'][:,j,2].mean())})
    csvwrite(out/'tables/diagnostic_comparison.csv',rows)
    return rows

def report(out,manifest,groups,rows,metrics,bounds):
    cfg=manifest['config'];pts=manifest['points'];lines=['# Task 4：固定参数下的 M0 相图检验','',
        f"完成 {len(pts)} 个参数点 × 2 个模式 × {cfg['replicates']} 个独立 seed，共 {len(pts)*2*cfg['replicates']:,} 次点–模式–重复实验。粗网格为 36×41=1476 点，其他点为预先指定的临界点和边界加密点。n={cfg['population']}，H={cfg['horizon']}，末期窗口为 [9000,9999]。",'',
        '## 1. 范围与方法','',
        '固定 phi=100、sigma=0.4、c=0.6、mu=0.15、rho=0.3、beta=1、lambda=0.1，初始份额 (0.04,0.03,0.93)，外部利润噪声为零。未加入网络、历史、声誉、同伴效应、学习、动态增效或长期处罚。', '',
        '使用有限人口计数转移的精确聚合：realized 模式先抽取当期识破人数，再按收益类别抽取多项式模仿转换；expected 模式有三个收益类别。它与个体引擎的群体计数转移律等价，并非用均值漂移代替随机过程。随机数消耗不同，不要求同 seed 的路径逐项相同。纯策略吸收后精确延长常量状态至 H；混合状态不提前停止。', '',
        '验证见 [tests.txt](validation/tests.txt)：小人口完整单步转移分布对照、人口守恒、吸收、重复性与 TW28 检验。TW28 使用 20 组条件、每组 80000 抽样；60 个坐标按族错误率 0.01 作 Bonferroni 正态近似检验。', '',
        '## 2. 理论与分类口径','',
        'A=g-0.20，B=0.25，C=0.55nu-0.30。A<0 时按 C 的符号分为 N/TW；0<A<B 时按 C<A 或 C>A 分为 T/TW 与 TW；A>B 为 T。共存预测 x*=(A-C)/0.55，y*=1-x*。', '',
        '临界参数 A=0、A=B、A<0 且 C=0、0<A<B 且 C=A 单列 Critical，不计入常规失配分母。前几类可能有初值依赖的连续均衡；C=A 的极限为 TW，但收敛为非双曲情形。Critical 不表示新的吸引域。', '',
        '每次运行依据末期窗口平均份额独立分类：某份额≥0.99为相应纯策略类；否则 x≥0.01、y≥0.01、z≤0.01 为 T/TW，其余为 Unresolved。至少 80% seeds 同类才在 ABM 相图中采用该类，否则 Unresolved。此定义不使用理论标签。', '',
        'Mismatch map 显示单次运行分类与理论标签不同的比例，不是仅比较众数。以 eps=0.005/0.01/0.02 检查阈值敏感性；point_summary 另列把理论份额也按同一阈值分类后的失配率，避免把极小共存份额的分辨率问题当作机制失败。', '',
        '## 3. 结果','',
        '| 模式 | 粗网格分区 | 点数 | 平均失配概率 | 有任何失配的点数 |','|---|---|---:|---:|---:|']
    for m in metrics:
        if m['epsilon']==.01:lines.append(f"| {m['mode']} | {m['region']} | {m['points']} | {m['mean_mismatch_probability']:.3%} | {m['points_with_any_mismatch']} |")
    lines+=['','统计主表只按粗网格汇总，避免边界加密点被过度加权。near≤1 / far>2 表示到有效理论边界的距离，以 Δg=0.02、Δnu=0.025 为单位。各点失配区间为 50 个 seed 的 Wilson 点态区间，未作全平面同时置信保证。', '',
        '![Theory and ABM](figures/theory_vs_abm_phase.png)','',
        '图 1：理论与两种 M0 的有限期分类。N 灰、TW 红、T/TW 金、T 绿；Unresolved 深灰，Critical 白。线型：g=0.20 实线、g=0.45 虚线、nu2 点线、nu1 点划线。仅画实际分隔吸引域的有效线段。','',
        '![Mismatch](figures/mismatch_map.png)','',
        '图 2：每点 seed 失配比例。临界列不参与失配，以灰线提示；浅色表示低失配。', '',
        '![Shares](figures/terminal_share_heatmaps.png)','',
        '图 3：末期窗口跨 seed 平均 T/TW/N 份额，统一色标 [0,1]。这些是有限 H 的估计，不称为随机有限人口的无限期份额。', '',
        '![Refined](figures/refined_boundary_checks.png)','',
        '图 4：预先指定的边界加密点；点色表示失配比例，不把散点插值为新的连续相区。', '',
        '## 4. 边界误差与诊断','',
        '[boundary_error_summary.csv](tables/boundary_error_summary.csv) 给出排除临界参数格点后，按切片扫描的首次 50% 分类概率交叉点、中点估计、原始网格括区、符号误差、200 次按 seed 整组重抽样区间及非单调步数。该估计受阈值、网格和 H 影响，不能被当作理论边界的无偏估计。未找到内部交叉时保留缺失，不编造边界。']
    for mode in cfg['modes']:
        for boundary in ['nu2','nu1','g_lower','g_upper']:
            vals=[r['absolute_error'] for r in bounds if r['mode']==mode and r['boundary']==boundary and r['absolute_error'] is not None]
            if vals:lines.append(f"- {mode}，{boundary}：有效切片 {len(vals)}，平均绝对误差 {np.mean(vals):.5f}，最大 {max(vals):.5f}（对应参数原始单位）。")
    lines+=['','末期前后半窗及前一完整窗口差异见 point_summary，阈值 0.01 仅作描述性警示，不是收敛证明。T/TW 存活条件均值和吸收比例分列；零次吸收仍给出一侧 95% 零事件概率上界。未把共存区的无限期随机结局强制等同于确定性共存。', '',
        '[额外诊断比较](tables/diagnostic_comparison.csv)：按预先约定规则选点，分别延长 H 至 20000 和增加 n 至 5400；均保持 50 seeds。选点属于结果驱动诊断，不能替代全平面稳健性扫描。', '',
        '## 5. 文件与复现','',
        '原始数据 data/seeds 每文件对应一个模式和一个独立 seed，保存所有参数点的末期整数和、平方和、窗口对比、终态、吸收及灭绝时点、若干时点快照和最终 RNG 状态。没有存全时序个体轨迹，因此不能从本任务文件重构每个中间状态。', '',
        '在 2_ABM 下运行：','```powershell','python code/run_task4.py --phase all --workers 6','python code/analyze_task4.py --diagnostics --workers 6','```','',
        '配置及源码签名不同则拒绝复用已有扫描；新版本应使用独立 --output。原 Task 3 数据和图表未修改。']
    from task4_interpretation import add_interpretation
    lines=add_interpretation(out,lines,rows,metrics)
    (out/'Task4_结果报告.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=OUT);p.add_argument('--diagnostics',action='store_true');p.add_argument('--workers',type=int,default=6);args=p.parse_args()
    manifest,groups=load(args.output);rows,metrics=summarize(args.output,manifest,groups)
    bounds=boundary_table(args.output,manifest,groups);plots(args.output,manifest,groups)
    if args.diagnostics:diagnostics(args.output,manifest,groups,args.workers)
    report(args.output,manifest,groups,rows,metrics,bounds)
    save(args.output/'metadata/analysis_complete.json',{'signature':manifest['signature'],'analysis_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'diagnostics_complete':(args.output/'tables/diagnostic_comparison.csv').exists(),'seed_files_checked':2*manifest['config']['replicates'],'point_count':len(manifest['points'])})
    print(json.dumps(metrics,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
