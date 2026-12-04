"""Generate TRUE data figures after training. No synthetic metrics are plotted."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.config import OUT_DIR

PANEL = '#0c1525'; FG='#edf2f7'; GOLD='#f3bd4b'; CYAN='#54c6cf'; MUTED='#94a3b8'
FIG = OUT_DIR/'figures'

def set_style(ax):
    ax.set_facecolor(PANEL)
    ax.figure.set_facecolor(PANEL)
    ax.tick_params(colors=FG)
    for sp in ax.spines.values():sp.set_visible(False)
    ax.title.set_color(FG)
    ax.xaxis.label.set_color(FG)
    ax.yaxis.label.set_color(FG)
    ax.grid(axis='y',color='#324154',alpha=.55)
    ax.set_axisbelow(True)

def main():
    FIG.mkdir(exist_ok=True,parents=True)
    vr=OUT_DIR/'validation_models.csv'
    if not vr.exists():
        print('Run python train.py first: validation_models.csv missing')
        return
    val=pd.read_csv(vr).sort_values('RMSE')
    fig,ax=plt.subplots(figsize=(9,4.7));set_style(ax)
    bars=ax.barh(val['model'],val['RMSE'],color=[GOLD,CYAN,'#4c6a87'][:len(val)])
    ax.invert_yaxis();ax.set_title('Erreur de prédiction — validation',fontsize=17,pad=17,weight='bold')
    ax.set_xlabel('RMSE (courses / zone / heure)')
    for r in bars:ax.text(r.get_width(),r.get_y()+r.get_height()/2,f'  {r.get_width():.1f}',color=FG,va='center')
    fig.tight_layout();fig.savefig(FIG/'validation_rmse.png',dpi=170,facecolor=PANEL);plt.close(fig)

    val=val.sort_values('Top10_Recall',ascending=False)
    fig,ax=plt.subplots(figsize=(9,4.7));set_style(ax)
    bars=ax.barh(val['model'],val['Top10_Recall']*100,color=[GOLD,CYAN,'#4c6a87'][:len(val)])
    ax.invert_yaxis();ax.set_xlim(0,110);ax.set_title('Top 10 : zones retrouvées (validation)',fontsize=17,pad=17,weight='bold')
    ax.set_xlabel('Recall@10 (%)')
    for r in bars:ax.text(r.get_width(),r.get_y()+r.get_height()/2,f'  {r.get_width():.1f}%',color=FG,va='center')
    fig.tight_layout();fig.savefig(FIG/'validation_top10.png',dpi=170,facecolor=PANEL);plt.close(fig)

    files=list((OUT_DIR/'predictions_test').glob('part-*.csv'))
    if files:
        d=pd.concat([pd.read_csv(p) for p in files],ignore_index=True)
        d['pickup_hour']=pd.to_datetime(d.pickup_hour)
        d['abs_err']=(d.prediction-d.label).abs()
        h=d.groupby(d.pickup_hour.dt.hour).agg(mae=('abs_err','mean')).reset_index(names='hour')
        fig,ax=plt.subplots(figsize=(9,4.7));set_style(ax)
        ax.plot(h.hour,h.mae,color=GOLD,lw=3,marker='o',ms=4)
        ax.set_xticks(range(0,24,2));ax.set_title('Erreurs par heure — TEST',fontsize=17,pad=17,weight='bold')
        ax.set_xlabel('Heure (NYC)');ax.set_ylabel('MAE (courses / zone)')
        fig.tight_layout();fig.savefig(FIG/'test_mae_per_hour.png',dpi=170,facecolor=PANEL);plt.close(fig)
        # An actual zone with high test volume; show one day only, not fabricated.
        zoned=d.groupby('location_id').label.sum().sort_values(ascending=False)
        zone=int(zoned.index[0]);z=d[d.location_id==zone].sort_values('pickup_hour')
        day=z.pickup_hour.dt.date.iloc[0]
        z=z[z.pickup_hour.dt.date==day]
        fig,ax=plt.subplots(figsize=(9,4.7));set_style(ax)
        ax.plot(z.pickup_hour.dt.hour,z.label,color=GOLD,lw=2.6,label='Réel')
        ax.plot(z.pickup_hour.dt.hour,z.prediction,color=CYAN,lw=2.3,linestyle='--',label='Prédit')
        ax.set_title(f'Zone #{zone} — {day} (TEST)',fontsize=16,pad=15,weight='bold')
        ax.set_xlabel('Heure locale');ax.set_ylabel('Courses observées / prédites')
        ax.legend(facecolor=PANEL,labelcolor=FG);fig.tight_layout()
        fig.savefig(FIG/'test_day_example.png',dpi=170,facecolor=PANEL);plt.close(fig)
    print('Figures réelles générées dans outputs/figures/')

if __name__ == '__main__': main()
