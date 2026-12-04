"""Automated French error analysis, generated ONLY from executed holdout predictions."""
from pathlib import Path
import json
import pandas as pd
from src.config import OUT_DIR, REF_DIR


def main():
    files=sorted((OUT_DIR/'predictions_test').glob('part-*.csv'))
    summary=OUT_DIR/'summary.json'
    if not files or not summary.exists():
        raise FileNotFoundError('Les résultats du test ne sont pas disponibles : lancez python train.py d’abord')
    df=pd.concat([pd.read_csv(p) for p in files],ignore_index=True)
    df['pickup_hour']=pd.to_datetime(df['pickup_hour'])
    df['abs_err']=(df.prediction-df.label).abs()
    df['err']=df.prediction-df.label
    lookup=REF_DIR/'taxi_zone_lookup.csv'
    if lookup.exists():
        z=pd.read_csv(lookup)
        df=df.merge(z[['LocationID','Zone','Borough']],left_on='location_id',right_on='LocationID',how='left')
    else:
        df['Zone']=df.location_id.astype(str);df['Borough']='Inconnu'
    total=df.groupby('Borough',dropna=False).agg(heures_zones=('label','size'),courses=('label','sum'),
             courses_prevues=('prediction','sum'),mae=('abs_err','mean'),biais=('err','mean')).reset_index()
    hours=df.groupby(df.pickup_hour.dt.hour).agg(mae=('abs_err','mean'),biais=('err','mean'),volume=('label','sum'))
    zones=df.groupby(['location_id','Zone'],dropna=False).agg(mae=('abs_err','mean'),courses=('label','sum'),biais=('err','mean')).reset_index()
    total.to_csv(OUT_DIR/'erreurs_par_borough.csv',index=False)
    hours.to_csv(OUT_DIR/'erreurs_par_heure.csv')
    zones.sort_values('mae',ascending=False).to_csv(OUT_DIR/'erreurs_par_zone.csv',index=False)
    result=json.loads(summary.read_text(encoding='utf-8'))
    m=result['test_metrics']; baseline=result['test_baselines']
    best_name,best_b=min(baseline.items(),key=lambda kv:kv[1]['RMSE'])
    hard=zones.sort_values('mae',ascending=False).head(5)
    peak_hour=int(hours.mae.idxmax())
    win='surpasse' if m['RMSE']<best_b['RMSE'] else 'ne surpasse pas'
    lines=[
        '# Taxi Oracle — Analyse réelle des erreurs (jeu TEST)',
        '',
        '> Texte produit automatiquement à partir du test exécuté, sans résultat simulé.',
        '',
        f"Le modèle **{result['selected_model']}**, sélectionné sur la validation, obtient sur le test "
        f"une **RMSE de {m['RMSE']:.2f}** courses/zone/heure, une **MAE de {m['MAE']:.2f}** et une **WAPE de {m['WAPE']*100:.1f}%**. "
        f"Il {win} la meilleure baseline sur test, **{best_name}** (RMSE {best_b['RMSE']:.2f}).",
        '',
        f"Le modèle retrouve en moyenne **{m['Top10_Recall']*100:.1f}%** des 10 zones réellement les plus actives par heure. "
        f"Les 10 zones recommandées concentrent en moyenne **{m['Top10_DemandCapture']*100:.1f}%** des courses observées.",
        '',
        f"La plus forte erreur moyenne par tranche horaire apparaît autour de **{peak_hour:02d}:00** (MAE {hours.loc[peak_hour,'mae']:.2f}). "
        'Ces variations sont descriptives et ne permettent pas de déduire une causalité.',
        '',
        '## Zones présentant les plus fortes erreurs moyennes',
        '',
        '| Zone | MAE (courses) | Courses observées |',
        '|---|---:|---:|',
    ]
    for _,r in hard.iterrows():
        lines.append(f"| {str(r['Zone']).replace('|','/')} | {r['mae']:.2f} | {r['courses']:.0f} |")
    lines += ['', '## Limites à annoncer', '',
        'Les volumes représentent des prises en charge **réalisées** par les yellow taxis, pas toutes les intentions de voyage.',
        'Le test temporel n’a pas servi à sélectionner l’algorithme ; il utilise toutefois les volumes historiques jusqu’à l’heure précédente dans une évaluation rolling H+1.',
        'Les pics peuvent dépendre d’événements, de conditions météorologiques ou de perturbations qui ne sont pas modélisés.',
        'Les résultats ne couvrent que les zones les plus actives du train et les transitions heure d’été/hiver ne sont pas traitées précisément.',
        '']
    (OUT_DIR/'ANALYSE_RESULTATS_REELS.md').write_text('\n'.join(lines),encoding='utf-8')
    print('Diagnostic réel et rapport automatique écrits dans outputs/')

if __name__ == '__main__': main()
