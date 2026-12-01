"""Task 3 figures using the project paper style; no model calculations."""
import sys
from pathlib import Path
from paths import ABM_ROOT
sys.path.insert(0, str(ABM_ROOT))
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from shared.plotting.style import (apply_paper_style, style_axes, save_figure,
    add_panel_label, FOUR_PANEL, TRAJECTORY_PANEL, BAND_ALPHA, THEORY_WIDTH)
from shared.plotting.palette import STRATEGY_COLORS, LINESTYLES, MARKERS, MODE_MARKERS, THEORY_COLOR
from shared.plotting.labels import LABELS, MODE_LABELS

MODES = ('M0_expected', 'M0_realized')
NAMES = ('T', 'TW', 'N')

def figures(out, groups):
    apply_paper_style()
    out=Path(out); dest=out/'figures'; captions=[]
    fig,axs=plt.subplots(2,2,figsize=TRAJECTORY_PANEL,constrained_layout=True)
    for ax,case in zip(axs.flat,'abcd'):
        for mode in MODES:
            g=groups[f'{case}_{mode}'];q=g['q'];t=np.arange(q.shape[1]);ix=np.arange(0,len(t),5)
            if ix[-1]!=len(t)-1:ix=np.append(ix,len(t)-1)
            lo,hi=np.quantile(q,[.025,.975],axis=0)
            for k,name in enumerate(NAMES):
                color=STRATEGY_COLORS[name]
                ax.plot(t[ix],q.mean(axis=0)[ix,k],color=color,ls=LINESTYLES[mode],lw=1.6,
                        marker=MARKERS[name] if mode==MODES[0] else None,markevery=sorted(set(min(j,len(ix)-1) for j in [6,20,100,400,1200])),
                        markersize=3,markerfacecolor='white',markeredgewidth=.7)
                if mode==MODES[1]:ax.fill_between(t[ix],lo[ix,k],hi[ix,k],color=color,alpha=BAND_ALPHA,lw=0)
        for k,name in enumerate(NAMES):
            ax.plot(t[ix],g['ode'][ix,k],color=STRATEGY_COLORS[name],ls=LINESTYLES['Replicator ODE'],lw=THEORY_WIDTH)
        ax.set_xscale('symlog',linthresh=30);ax.set_xlim(0,t[-1]);ax.set_ylim(-.02,1.02)
        ax.set_xlabel(LABELS['round']);ax.set_ylabel(LABELS['share'])
        add_panel_label(ax,case);style_axes(ax)
    handles=[Line2D([],[],color=STRATEGY_COLORS[n],marker=MARKERS[n],mfc='white',lw=1.3,ms=4,label=n) for n in NAMES]
    handles += [Line2D([],[],color=THEORY_COLOR,ls=LINESTYLES[m],label=MODE_LABELS[m]) for m in (*MODES,'Replicator ODE')]
    fig.legend(handles=[handles[i] for i in (0,3,1,4,2,5)],loc='outside lower center',ncol=3,columnspacing=1.8)
    save_figure(fig,dest/'time_paths');plt.close(fig)
    configs='; '.join(f"({c}) g={groups[c+'_'+MODES[0]]['cfg']['economics']['g']}, nu={groups[c+'_'+MODES[0]]['cfg']['economics']['nu0']}" for c in 'abcd')
    first=groups['a_'+MODES[0]];h=first['q'].shape[1]-1;n=first['cfg']['population']['n'];r=len(first['q']);w=first['cfg']['run']['terminal_window']
    captions.append(f'## 时间路径\n\n案例参数：{configs}。每模式 {r} 次独立重复，n={n}，H={h}。线型区分 expected、realized 和复制动态；颜色及稀疏形状标记区分 T、TW、N。阴影为 realized 跨运行的 2.5%–97.5% 分位带，并非均值置信区间。横轴为 symlog，在 30 以下为线性；ODE 时间按 round × lambda / R 映射。均值和理论路径接近时线条会重合，不进行人为位移。')

    fig,axs=plt.subplots(2,2,figsize=FOUR_PANEL,constrained_layout=True)
    for ax,case in zip(axs.flat,'abcd'):
        for i,mode in enumerate(MODES):
            g=groups[f'{case}_{mode}'];mean=g['means'].mean(axis=0)
            for k,name in enumerate(NAMES):
                ax.errorbar(k+(i-.5)*.20,mean[k],yerr=1.96*g['se'][k],fmt=MODE_MARKERS[mode],
                    color=STRATEGY_COLORS[name],mfc='white' if i==0 else STRATEGY_COLORS[name],
                    ms=5,capsize=3,elinewidth=.9,markeredgewidth=1,zorder=4)
        hh=g['cfg']['run']['horizon'];ww=g['cfg']['run']['terminal_window']
        ax.scatter(np.arange(3),g['ode'][hh-ww:hh].mean(axis=0),color=THEORY_COLOR,marker='x',s=27,zorder=5)
        ax.set_xticks(range(3),NAMES);ax.set_xlim(-.45,2.45);ax.set_ylim(-.035,1.06)
        ax.set_ylabel(LABELS['terminal_share']);add_panel_label(ax,case);style_axes(ax)
    handles=[Line2D([],[],color=THEORY_COLOR,marker=MODE_MARKERS[m],mfc='white' if m==MODES[0] else THEORY_COLOR,ls='',label=MODE_LABELS[m]) for m in (*MODES,'Replicator ODE')]
    fig.legend(handles=handles,loc='outside lower center',ncol=3)
    save_figure(fig,dest/'terminal_distributions');plt.close(fig)
    captions.append(f'## 末期窗口比较\n\n窗口为 [{h-w}, {h-1}]。空心圆为 expected、实心方块为 realized，叉号为 ODE 窗口均值。点为各次运行窗口均值的跨运行平均；误差棒为 ±1.96 个跨运行标准误。不裁剪或改变统计量；误差棒很小时可能被点覆盖。策略颜色与时间路径相同。')

    fig,axs=plt.subplots(2,2,figsize=FOUR_PANEL,constrained_layout=True);target=18/55
    for i,mode in enumerate(MODES):
        g=groups[f'b_{mode}'];data=g['terminal'][g['alive'],:,0];ax=axs[0,i]
        if len(data):
            pop=g['cfg']['population']['n']
            bins=np.arange(np.floor(data.min()*pop)-.5,np.ceil(data.max()*pop)+1.5)/pop if i==0 else 40
            ax.hist(data.ravel(),bins=bins,weights=np.full(data.size,1/data.size),histtype='step',
                    color=STRATEGY_COLORS['T'],ls=LINESTYLES[mode],lw=1.3)
        ax.axvline(target,color=THEORY_COLOR,ls=':',lw=THEORY_WIDTH)
        ax.set_title(MODE_LABELS[mode]);ax.set_xlabel(r'T share, $x$');ax.set_ylabel('Probability per bin')
        ax.ticklabel_format(axis='x',style='plain',useOffset=False)
        ax.locator_params(axis='x',nbins=4)
        means=np.sort(data.mean(axis=1)) if len(data) else np.array([])
        if len(means):axs[1,0].step(means,np.arange(1,len(means)+1)/len(means),where='post',
            color=THEORY_COLOR,ls=LINESTYLES[mode],label=MODE_LABELS[mode])
        q=g['q'];survival=((q[:,:,0]>0)&(q[:,:,1]>0)).mean(axis=0)
        axs[1,1].plot(np.arange(q.shape[1]),survival,color=THEORY_COLOR,ls=LINESTYLES[mode],
                      lw=1.6 if i==0 else 1.2,label=MODE_LABELS[mode])
    axs[1,0].axvline(target,color=THEORY_COLOR,ls=':',lw=THEORY_WIDTH)
    axs[1,0].set_xlabel(LABELS['terminal_T']);axs[1,0].set_ylabel('Conditional empirical CDF')
    axs[1,0].ticklabel_format(axis='x',style='plain',useOffset=False);axs[1,0].locator_params(axis='x',nbins=4)
    axs[1,1].set_ylim(0,1.05);axs[1,1].set_xlabel(LABELS['round']);axs[1,1].set_ylabel('T and TW survival fraction')
    for ax,label in zip(axs.flat,'abcd'):add_panel_label(ax,label);style_axes(ax)
    handles=[Line2D([],[],color=THEORY_COLOR,ls=LINESTYLES[m],label=MODE_LABELS[m]) for m in MODES]
    handles.append(Line2D([],[],color=THEORY_COLOR,ls=':',label=r'Theory $x^*=18/55$'))
    fig.legend(handles=handles,loc='outside lower center',ncol=3)
    save_figure(fig,dest/'case_b_quasi_stationary');plt.close(fig)
    captions.append('## 案例 b：有限期条件分布\n\n上排分别展示两种模式在 T 与 TW 均存活至 H 条件下的末期窗口占用分布。横轴范围和分箱因模式而异，柱高是每箱概率，不能直接比较跨图柱高。窗口内时点相关，不当作独立样本。左下为存活运行的末期均值经验 CDF；右下为截至各时点仍保留 T 和 TW 的运行比例，两条曲线可能重合。点线为理论 x*=18/55，不代表已经证明有限人口过程的无限期共存。')
    (out/'captions.md').write_text('# Task 3 图注\n\n'+'\n\n'.join(captions)+'\n',encoding='utf-8')
