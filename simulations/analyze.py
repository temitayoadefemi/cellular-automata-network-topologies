"""Make every plotted value, interval, LaTeX result table, and vector figure."""
import os
os.environ.setdefault('MPLCONFIGDIR', str(__import__('pathlib').Path(__file__).resolve().parents[1]/'qa'/'mpl-cache'))
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.ticker import NullLocator, NullFormatter
from model import matchings
from figure_style import configure, PALETTE, INK, COL, LINE, MARKER, WORK_CMAP

ROOT = Path(__file__).resolve().parents[1]
DATA, OUT, FIG, TABLE = ROOT/'data', ROOT/'results', ROOT/'latex'/'figures', ROOT/'latex'/'tables'
LABEL = {'h1':r'$h=1$ (DE)','h4':r'$h=4$','h8':r'$h=8$','fluid':'Fluid diffusion',
         'source':'Source only','rr':'Round robin','wrr':'Weighted RR','jsw':'Global JSW'}
configure()
BOOT = 10_000


def interval(values, seed=1102026):
    values = np.asarray(values, float)
    values = values[np.isfinite(values)]
    if not len(values):
        return np.nan, np.nan, np.nan
    rng = np.random.default_rng(seed)
    res = values[rng.integers(0,len(values),size=(BOOT,len(values)))].mean(axis=1)
    lo, hi = np.quantile(res,[.025,.975])
    return float(values.mean()), float(lo), float(hi)


def summarize(df, keys, metrics):
    rows=[]
    for group, sub in df.groupby(keys,sort=True):
        if not isinstance(group,tuple): group=(group,)
        for metric in metrics:
            mean,low,high=interval(pd.to_numeric(sub[metric],errors='coerce'))
            rows.append(dict(zip(keys,group),metric=metric,n=int(sub[metric].notna().sum()),mean=mean,low=low,high=high))
    return pd.DataFrame(rows)


def finish(fig, name):
    fig.savefig(FIG/f'{name}.pdf',bbox_inches='tight',pad_inches=.04)
    fig.savefig(FIG/f'{name}.png',bbox_inches='tight',pad_inches=.04)
    plt.close(fig)


def fmt(values, digits=2):
    m,l,h=interval(values)
    return f'{m:.{digits}f} [{l:.{digits}f}, {h:.{digits}f}]'


def schematic():
    fig=plt.figure(figsize=(5.15,2.65))
    gs=fig.add_gridspec(2,4,height_ratios=[1.4,1],hspace=.20,wspace=.23)
    titles=['(a) Horizontal\neven','(b) Horizontal\nodd','(c) Vertical\neven','(d) Vertical\nodd']
    for k,(u,v) in enumerate(matchings(4)):
        ax=fig.add_subplot(gs[0,k]); ax.set_aspect('equal')
        for a,b in zip(u,v):
            ra,ca=divmod(a,4); rb,cb=divmod(b,4)
            if abs(ca-cb)>1:
                ax.plot([ca,3.55],[-ra,-ra],color=COL['h1'],ls='--',lw=1.5)
                ax.plot([-.55,cb],[-rb,-rb],color=COL['h1'],ls='--',lw=1.5)
            elif abs(ra-rb)>1:
                ax.plot([ca,ca],[-ra,-3.55],color=COL['h1'],ls='--',lw=1.5)
                ax.plot([cb,cb],[.55,-rb],color=COL['h1'],ls='--',lw=1.5)
            else:
                ax.plot([ca,cb],[-ra,-rb],color=COL['h1'],lw=2)
        ax.scatter(np.tile(np.arange(4),4),-np.repeat(np.arange(4),4),s=20,color=INK,zorder=3)
        ax.set_xlim(-.6,3.6);ax.set_ylim(-3.6,.6)
        ax.set_title(titles[k],fontsize=7.3,pad=9);ax.axis('off')
    ax=fig.add_subplot(gs[1,:]);ax.axis('off');ax.set_xlim(0,10);ax.set_ylim(0,2)
    texts=['Admit arrivals\nCount any overflow','Balance neighbors\nFour edge phases','Serve up to $c_i$\nKeep remaining queue']
    for i,text in enumerate(texts):
        x=.1+i*3.42
        ax.add_patch(FancyBboxPatch((x,.6),2.85,1.05,boxstyle='round,pad=.08',facecolor=PALETTE['oatmeal'],edgecolor=INK,lw=.7))
        ax.text(x+1.425,1.12,text,ha='center',va='center',fontsize=7.5)
        if i<2:ax.add_patch(FancyArrowPatch((x+2.97,1.12),(x+3.3,1.12),arrowstyle='->',mutation_scale=10,color=INK))
    ax.text(5,.13,'One epoch: arrivals, four edge phases, then service.',ha='center',fontsize=8)
    finish(fig,'model_schematic')


def static_figures(s):
    curves=pd.read_csv(DATA/'static_curves.csv')
    rows=[]
    fig,ax=plt.subplots(figsize=(5.1,2.75))
    for policy in ('h1','h4','h8','fluid'):
        sub=curves[curves.policy==policy]
        # A terminated run stays at its verified fixed point for plotting only.
        pivot=sub.pivot(index='step',columns='seed',values='variance_ratio').reindex(range(513)).ffill()
        step_factor=1 if policy=='fluid' else 4
        ts=np.arange(513)*step_factor
        means=pivot.mean(axis=1).to_numpy()
        # Pointwise replicate quantiles, deliberately not confidence bands.
        lows=pivot.quantile(.025,axis=1).to_numpy(); highs=pivot.quantile(.975,axis=1).to_numpy()
        ax.plot(ts,means,label=LABEL[policy],color=COL[policy],ls=LINE[policy],lw=1.7)
        ax.fill_between(ts,lows,highs,color=COL[policy],alpha=.13,linewidth=0)
        for t,m,l,h in zip(ts,means,lows,highs):
            rows.append(dict(policy=policy,subround=int(t),mean_variance_ratio=m,replicate_q025=l,replicate_q975=h))
    ax.axhline(.01,color=INK,ls=':',lw=.8)
    ax.set(xlabel='Communication subrounds',ylabel=r'Variance / initial variance',yscale='log',xlim=(0,320),ylim=(5e-7,1.1))
    ax.grid();ax.legend(ncol=2,loc='upper right',frameon=False)
    fig.tight_layout();finish(fig,'static_convergence')
    pd.DataFrame(rows).to_csv(DATA/'plot_static_convergence.csv',index=False)
    snaps=np.load(DATA/'static_snapshots.npz')
    fig,axes=plt.subplots(1,3,figsize=(5.1,2.05))
    for ax,key,title in zip(axes,['h1_0','h1_final','h4_final'],['Initial pulse',r'Fixed point: $h=1$',r'Fixed point: $h=4$']):
        a=snaps[key];im=ax.imshow(a,cmap=WORK_CMAP,interpolation='nearest')
        ax.set_title(title,fontsize=8.5);ax.set_xticks([0,15]);ax.set_yticks([0,15])
        fig.colorbar(im,ax=ax,orientation='horizontal',fraction=.07,pad=.18).set_label('Work units',fontsize=7.5)
    fig.tight_layout(w_pad=1);finish(fig,'static_patterns')
    fig,axes=plt.subplots(1,2,figsize=(5.1,2.8))
    for pol in ('h1','fluid'):
        sub=s[s.policy==pol]
        means=sub.groupby('side').t99.mean()
        axes[0].plot(means.index,means.values*(1 if pol=='fluid' else 4),marker=MARKER[pol],ls=LINE[pol],color=COL[pol],label=LABEL[pol],ms=4)
    axes[0].set(xscale='log',yscale='log',xlabel='Lattice side $L$',ylabel='Subrounds to 99% variance reduction')
    axes[0].set_xticks([8,16,32,64],['8','16','32','64']);axes[0].legend(frameon=False,fontsize=7)
    for pol in ('h1','h4','h8'):
        vals=[]
        for side in (8,16,32,64):vals.append(interval(s[(s.side==side)&(s.policy==pol)].final_cv))
        vals=np.array(vals)
        axes[1].errorbar([8,16,32,64],vals[:,0],yerr=[vals[:,0]-vals[:,1],vals[:,2]-vals[:,0]],fmt=MARKER[pol]+LINE[pol],ms=4,color=COL[pol],label=LABEL[pol],capsize=2)
    axes[1].set(xscale='log',xlabel='Lattice side $L$',ylabel='Fixed-point coefficient of variation')
    axes[1].set_xticks([8,16,32,64],['8','16','32','64']);axes[1].legend(frameon=False,fontsize=7)
    for i,ax in enumerate(axes):
        ax.xaxis.set_minor_locator(NullLocator());ax.xaxis.set_minor_formatter(NullFormatter())
        ax.grid();ax.set_title(['(a) Matched communication clock','(b) Residual global imbalance'][i],fontsize=8.5)
    fig.tight_layout(w_pad=1.4);finish(fig,'scaling')


def queue_figures(d):
    fig,axes=plt.subplots(3,1,figsize=(5.1,6.0),sharex=True)
    titles=['(a) Homogeneous service, uniform arrivals','(b) Homogeneous service, hotspot arrivals','(c) Heterogeneous service, uniform arrivals']
    for ax,scenario,title in zip(axes,['uniform','hotspot','heterogeneous'],titles):
        for k,pol in enumerate(['source','rr','wrr','jsw','h1','h4','h8']):
            rows=[]
            for rate in (.6,.85,.95):rows.append(interval(d[(d.scenario==scenario)&(d.rate==rate)&(d.policy==pol)].mean_queue))
            a=np.array(rows)
            ax.errorbar([.6,.85,.95],a[:,0],yerr=[a[:,0]-a[:,1],a[:,2]-a[:,0]],
                color=COL[pol],fmt=['s--','^--','v:','x:','o-','D-','P-'][k],markersize=3.5,lw=1.3,capsize=2,label=LABEL[pol])
        ax.set(title=title,yscale='symlog',ylabel='Mean queued units / node')
        ax.set_yscale('symlog',linthresh=.01,linscale=.55);ax.grid()
    axes[-1].set_xlabel(r'Offered load $\rho$ / aggregate service capacity')
    axes[-1].set_xticks([.6,.85,.95]);axes[0].legend(ncol=4,loc='lower center',bbox_to_anchor=(.5,1.18),frameon=False,fontsize=7)
    fig.tight_layout(h_pad=1.4);finish(fig,'queue_results')
    fig,axes=plt.subplots(1,2,figsize=(5.1,2.8))
    for ax,scenario,title in zip(axes,['uniform','heterogeneous'],['(a) Uniform, homogeneous','(b) Uniform, heterogeneous']):
        for pol,marker in zip(['h1','h4','h8'],['o','s','^']):
            q=d[(d.scenario==scenario)&(d.rate==.85)&(d.policy==pol)]
            ax.scatter(q.mean_migration_transactions/256,q.mean_queue,s=15,alpha=.85,color=COL[pol],marker=marker,label=LABEL[pol],edgecolors=INK,linewidths=.3)
        ax.set(title=title,xlabel='Migration batches / node / epoch',ylabel='Mean queued units / node');ax.grid()
    axes[0].legend(frameon=False,fontsize=7.5)
    fig.tight_layout(w_pad=1.3);finish(fig,'cost_scatter')


def failure_figures(f):
    fig,axes=plt.subplots(1,2,figsize=(5.1,2.95))
    conditions=['p0','p10','p25','p40','cut'];names=['0%','10%','25%','40%','Two-column cut']
    colors=[INK,PALETTE['blue_fantastic'],PALETTE['burning_flame'],PALETTE['truffle_trouble'],PALETTE['oatmeal']]
    for condition,name,color,marker in zip(conditions,names,colors,['o','s','^','D','X']):
        s=f[(f.condition==condition)&(f.h==1)]
        axes[0].scatter(s.failed_fraction,s.retained_mass,s=17,alpha=.85,color=color,marker=marker,edgecolors=INK,linewidths=.3,label=name)
        axes[1].scatter(s.largest_component_fraction,s.final_cv,s=17,alpha=.85,color=color,marker=marker,edgecolors=INK,linewidths=.3)
    axes[0].plot([0,.5],[1,.5],':',lw=.8,color=INK)
    axes[0].set(xlabel='Fraction of nodes removed',ylabel='Fraction of work retained',title='(a) Failure loss is explicit')
    axes[1].set(xlabel='Largest component / survivors',ylabel='Fixed-point global CV',title='(b) Fragmentation and imbalance')
    axes[0].legend(frameon=False,fontsize=6.8,loc='lower left')
    for ax in axes:ax.grid()
    fig.tight_layout(w_pad=1.3);finish(fig,'failure_scatter')
    snaps=np.load(DATA/'failure_snapshots.npz')
    fig,axes=plt.subplots(1,2,figsize=(5.1,2.55))
    vmax=max(np.nanmax(snaps['p40_after']),np.nanmax(snaps['cut_after']))
    for ax,key,title in zip(axes,['p40_after','cut_after'],['(a) 40% random failure','(b) Two-column cut']):
        im=ax.imshow(snaps[key],vmin=0,vmax=vmax,cmap=WORK_CMAP,interpolation='nearest')
        ax.set_title(title,fontsize=8.5);ax.set_xticks([0,31]);ax.set_yticks([0,31])
    fig.colorbar(im,ax=axes.ravel().tolist(),location='right',shrink=.8,pad=.03).set_label('Retained work units')
    finish(fig,'failure_patterns')


def dissemination_figure(b):
    fig,axes=plt.subplots(1,2,figsize=(5.1,2.8))
    sides=np.array([8,16,32,64]);n=sides*sides
    measured=b[b.p==0].groupby('side').completion_round.mean()
    axes[0].loglog(n,measured,'o-',color=COL['h1'],ms=4,label='Persistent-bit flood')
    axes[0].loglog(n,n-1,'s--',color=COL['h4'],ms=4,label='Local snake token')
    axes[0].set(xlabel='Nodes $N$',ylabel='Rounds to inform all nodes',title='(a) No failures');axes[0].legend(frameon=False,fontsize=7)
    for p in (0,.1,.25,.4):
        s=b[(b.side==64)&(b.p==p)];m,l,h=interval(s.coverage)
        axes[1].scatter(np.full(len(s),p),s.coverage,s=12,alpha=.4,color=COL['h1'])
        axes[1].errorbar(p,m,yerr=[[m-l],[h-m]],fmt='D',ms=4,capsize=3,color=COL['h4'])
    axes[1].set(xlabel='Independent node-failure probability',ylabel='Reached / surviving nodes',title='(b) Source component, $L=64$',ylim=(-.03,1.03))
    axes[1].set_xticks([0,.1,.25,.4],['0','.10','.25','.40'])
    for ax in axes:ax.grid()
    fig.tight_layout(w_pad=1.3);finish(fig,'dissemination')


def diagnostic_figure(r, sens):
    fig,axes=plt.subplots(1,2,figsize=(5.1,2.8))
    rows=[]
    for nodes,sub in r.groupby('nodes'):
        q=sub.milliseconds_per_sweep.quantile([.25,.5,.75]).to_numpy()
        rows.append(dict(nodes=nodes,q25=q[0],median=q[1],q75=q[2]))
    a=pd.DataFrame(rows);a.to_csv(DATA/'plot_runtime.csv',index=False)
    axes[0].errorbar(a.nodes,a['median'],yerr=[a['median']-a.q25,a.q75-a['median']],fmt='o-',ms=4,color=COL['h1'],capsize=2)
    axes[0].set(xscale='log',yscale='log',xlabel='Nodes $N$',ylabel='Milliseconds / sweep',title='(a) Serial simulator timing')
    order=['standard','reverse','axis_swap','parity_swap']
    for h,off,color in [(1,-.12,COL['h1']),(4,.12,COL['h4'])]:
        stats=np.array([interval(sens[(sens.order==o)&(sens.h==h)].final_cv) for o in order])
        axes[1].errorbar(np.arange(4)+off,stats[:,0],yerr=[stats[:,0]-stats[:,1],stats[:,2]-stats[:,0]],fmt='o',ms=4,capsize=2,color=color,label=f'$h={h}$')
    axes[1].set_xticks(range(4),['Base','Reverse','Axes','Parity'],rotation=25)
    axes[1].set(ylabel='Fixed-point CV',title='(b) Phase-order check, $L=32$');axes[1].legend(frameon=False,fontsize=7)
    for ax in axes:ax.grid()
    fig.tight_layout(w_pad=1.4);finish(fig,'diagnostics')


def report_number(value):
    """Two significant digits for presentation; raw numerical outputs stay intact."""
    if 0 < abs(value) < .001:
        return '$<0.001$'
    return np.format_float_positional(float(value), precision=2, unique=False,
                                      fractional=False, trim='-')


def result_tables(s,d,f,b):
    text=['\\begin{tabular}{rrlrrr}','\\toprule','$L$ & $N$ & Rule & $T_{99}$ & Reached & Final CV \\\\','\\midrule']
    for side in (8,16,32,64):
        for pol in ('h1','h4','h8','fluid'):
            sub=s[(s.side==side)&(s.policy==pol)]
            v=sub.t99.dropna()
            t='--' if not len(v) else f'{v.mean():.0f}'
            label='Fluid' if pol=='fluid' else '$h='+pol[1:]+'$'
            text.append(f'{side} & {side*side} & {label} & {t} & {len(v)}/30 & {report_number(sub.final_cv.mean())} \\\\')
        if side!=64:text.append('\\addlinespace')
    text+=['\\bottomrule','\\end{tabular}']
    (TABLE/'static.tex').write_text('\n'.join(text)+'\n')
    text=['\\begin{tabular}{llrrr}','\\toprule','Scenario & Policy & Queue/node & Util. & Batches/epoch \\\\','\\midrule']
    for scenario in ('uniform','hotspot','heterogeneous'):
        for pol in ('source','h1','h4','h8','rr','wrr','jsw'):
            sub=d[(d.scenario==scenario)&(d.rate==.85)&(d.policy==pol)]
            q=sub.mean_queue.mean();u=sub.utilization.mean();tx=sub.mean_migration_transactions.mean()
            label={'h1':'DE ($h=1$)','h4':'$h=4$','h8':'$h=8$','source':'Source','rr':'RR','wrr':'Weighted RR','jsw':'Global JSW'}[pol]
            sc={'uniform':'Uniform','hotspot':'Hotspot','heterogeneous':'Heterogeneous'}[scenario]
            text.append(f'{sc} & {label} & {report_number(q)} & {report_number(u)} & {report_number(tx)} \\\\')
        text.append('\\addlinespace')
    text+=['\\bottomrule','\\end{tabular}']
    (TABLE/'dynamic.tex').write_text('\n'.join(text)+'\n')
    text=['\\begin{tabular}{lrrrr}','\\toprule','Failure & Retained & Components & Largest & Final CV \\\\','\\midrule']
    for cond,label in zip(['p0','p10','p25','p40','cut'],['None','$p=0.10$','$p=0.25$','$p=0.40$','Two-column cut']):
        sub=f[(f.condition==cond)&(f.h==1)]
        text.append(f'{label} & {report_number(sub.retained_mass.mean())} & {report_number(sub.components.mean())} & {report_number(sub.largest_component_fraction.mean())} & {report_number(sub.final_cv.mean())} \\\\')
    text+=['\\bottomrule','\\end{tabular}']
    (TABLE/'failures.tex').write_text('\n'.join(text)+'\n')
    text=['\\begin{tabular}{lrrr}','\\toprule','Scenario & Batch reduction (\\%) & Message reduction (\\%) & Added queue/node \\\\','\\midrule']
    effects=[]
    for scenario in ('uniform','hotspot','heterogeneous'):
        for rate in (.6,.85,.95):
            x=d[(d.scenario==scenario)&(d.rate==rate)].pivot(index='seed',columns='policy')
            batch=100*(1-x.mean_migration_transactions.h4/x.mean_migration_transactions.h1)
            msg=100*(1-x.mean_messages.h4/x.mean_messages.h1)
            q=x.mean_queue.h4-x.mean_queue.h1
            for metric,v in [('batch_reduction_pct',batch),('message_reduction_pct',msg),('added_queue',q)]:
                m,l,h=interval(v);effects.append(dict(scenario=scenario,rate=rate,comparison='h4 vs h1',metric=metric,mean=m,low=l,high=h,n=len(v)))
            if rate==.85:
                text.append(f'{scenario.capitalize()} & {fmt(batch,1)} & {fmt(msg,1)} & {fmt(q,2)} \\\\')
    text+=['\\bottomrule','\\end{tabular}']
    (TABLE/'effects.tex').write_text('\n'.join(text)+'\n')
    pd.DataFrame(effects).to_csv(DATA/'paired_effects.csv',index=False)


def make_figures(s, d, f, b, r, sens):
    schematic();static_figures(s);queue_figures(d);failure_figures(f)
    dissemination_figure(b);diagnostic_figure(r,sens)


def main(figures_only=False):
    for p in (OUT,FIG,TABLE):p.mkdir(exist_ok=True,parents=True)
    frames={name:pd.read_csv(DATA/file) for name,file in {
        'static':'static_runs.csv','dynamic':'dynamic_runs.csv','failure':'failure_runs.csv',
        'dissemination':'dissemination_runs.csv','runtime':'runtime_runs.csv','sensitivity':'phase_sensitivity.csv'}.items()}
    s,d,f,b,r,sens=[frames[k] for k in ('static','dynamic','failure','dissemination','runtime','sensitivity')]
    assert len(s)==480 and len(d)==1890 and len(f)==300 and len(b)==480 and len(sens)==240
    assert d.total_drops.sum()==0 and s.stopped.all() and f.stopped.all()
    if figures_only:
        make_figures(s,d,f,b,r,sens)
        print('Regenerated all 10 figures from the existing simulation data.')
        return
    definitions={
        'static':(['side','policy'],['t99','final_step','final_cv','final_variance','migration_transactions','unit_hops']),
        'dynamic':(['scenario','rate','policy'],['mean_queue','mean_variance','utilization','mean_migration_transactions','mean_unit_hops','mean_probes','mean_messages','queue_growth']),
        'failure':(['condition','h'],['retained_mass','components','largest_component_fraction','final_cv','within_variance','between_variance','stable_step']),
        'dissemination':(['side','p'],['coverage','completion_round','messages']),
        'sensitivity':(['order','h'],['final_cv','stable_step'])}
    for name,(keys,metrics) in definitions.items():
        summarize(frames[name],keys,metrics).to_csv(DATA/f'{name}_summary.csv',index=False)
    result_tables(s,d,f,b)
    make_figures(s,d,f,b,r,sens)
    findings={'run_counts':{k:len(v) for k,v in frames.items()},'static_t99_not_reached':int(s.t99_censored.sum()),
        'overflow_total':int(d.total_drops.sum()),'largest_observed_queue':int(d.max_queue_seen.max()),
        'bootstrap_resamples':BOOT,'bootstrap_seed':1102026,
        'hetero_rho85':d[(d.scenario=='heterogeneous')&(d.rate==.85)].groupby('policy')[['mean_queue','utilization']].mean().to_dict(),
        'dissemination_L64':b[b.side==64].groupby('p')[['coverage','completion_round']].mean().to_dict(),
        'runtime':r.groupby('nodes').milliseconds_per_sweep.median().to_dict()}
    (OUT/'findings.json').write_text(json.dumps(findings,indent=2)+'\n')
    print(json.dumps(findings,indent=2))


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--figures-only',action='store_true',help='Restyle the existing data without recomputing result tables or summaries.')
    main(figures_only=parser.parse_args().figures_only)
