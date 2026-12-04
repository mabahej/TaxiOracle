"""Editable French PowerPoint. Refresh AFTER training: python build_slides.py.

All performance metrics are inserted from outputs/summary.json when available.
No model scores are fabricated.
"""
import json
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'outputs'
SUMMARY=OUT/'summary.json'
R=json.loads(SUMMARY.read_text(encoding='utf-8')) if SUMMARY.exists() else None
prs=Presentation();prs.slide_width=Inches(13.333);prs.slide_height=Inches(7.5)
N='#0A1424'; S='#122238'; PANEL='#15263B'; GOLD='#F3BA4D'; GOLD2='#FFE2A0'; CYAN='#43BAC7'; WHITE='#F0F4FC'; MUTED='#A4B4C9'; RED='#EB756B'; LINE='#33445B'
def rgb(h):return RGBColor.from_string(h.replace('#',''))

def shape(sl,x,y,w,h,fill=PANEL,line=None,radius=True):
    obj=sl.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,Inches(x),Inches(y),Inches(w),Inches(h))
    obj.fill.solid();obj.fill.fore_color.rgb=rgb(fill)
    obj.line.fill.background() if line is None else None
    if line:
        obj.line.color.rgb=rgb(line)
        obj.line.width=Pt(1)
    return obj

def txt(sl,t,x,y,w,h,size=18,color=WHITE,bold=False,align=None,font='Aptos',spacing=1.0):
    box=sl.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h))
    tf=box.text_frame;tf.clear();tf.word_wrap=True
    lines=str(t).split('\n')
    for i,line in enumerate(lines):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.text=line;p.font.name=font;p.font.size=Pt(size);p.font.bold=bold;p.font.color.rgb=rgb(color)
        p.space_after=Pt(9*spacing)
        if align:p.alignment=align
    return box

def accent(sl,x,y,w,h,color=GOLD):shape(sl,x,y,w,h,color,radius=False)

def base(number,title=None,kicker='TAXI ORACLE',subtitle=None):
    sl=prs.slides.add_slide(prs.slide_layouts[6]);sl.background.fill.solid();sl.background.fill.fore_color.rgb=rgb(N)
    accent(sl,0,0,.085,7.5,GOLD)
    txt(sl,kicker,0.55,.28,7,.28,10,GOLD,True)
    if title:txt(sl,title,.55,.75,12.15,.78,30,WHITE,True)
    if subtitle:txt(sl,subtitle,.58,1.55,11.8,.56,15,MUTED)
    accent(sl,.55,7.09,11.95,.013,LINE)
    txt(sl,'PROJET SPARK  •  NYC TLC / MLlib / MLflow',.58,7.16,8.7,.19,8,MUTED)
    txt(sl,f'{number:02d}',12.35,7.1,.42,.23,9,GOLD,True,PP_ALIGN.RIGHT)
    return sl

def card(sl,x,y,w,h,label,body,accent_color=GOLD,lg=False):
    shape(sl,x,y,w,h)
    accent(sl,x+.18,y+.23,.06,min(.55,h-.45),accent_color)
    txt(sl,label,x+.42,y+.22,w-.66,.38,19 if lg else 15,WHITE,True)
    txt(sl,body,x+.42,y+.76,w-.69,h-.84,13 if lg else 12,MUTED)

def pill(sl,t,x,y,w,color=GOLD):
    shape(sl,x,y,w,.42,PANEL)
    txt(sl,t,x+.10,y+.08,w-.2,.24,10,color,True,PP_ALIGN.CENTER)

def flowbox(sl,t,x,y,w=3.5,color=PANEL):
    shape(sl,x,y,w,.85,color)
    txt(sl,t,x+.12,y+.23,w-.24,.35,14,WHITE,True,PP_ALIGN.CENTER)

def arrow(sl,x,y):txt(sl,'›',x,y,.4,.5,29,GOLD,True)

# 1 COVER
sl=base(1,None,'BIG DATA · PRÉVISION URBAINE',None)
accent(sl,.65,1.18,1.15,.11,GOLD)
txt(sl,'TAXI\nORACLE',.63,1.55,7.5,2.27,59,WHITE,True,spacing=.30)
txt(sl,'Et si New York savait où seront les taxis\ndans une heure ?', .69,4.3,8.6,1.05,22,GOLD2)
txt(sl,'Apache Spark   /   MLlib   /   MLflow   /   cartographie',.7,6.18,9.2,.37,15,MUTED)
# Taxi-pixel constellation
for x,y,s,c in [(9.25,2.15,.56,GOLD),(10.15,2.62,.35,CYAN),(11.1,1.6,.72,GOLD),(11.65,3.3,.42,CYAN),(9.1,4.08,.4,CYAN),(10.25,4.65,.8,GOLD),(11.82,5.24,.34,GOLD)]:
    z=sl.shapes.add_shape(MSO_SHAPE.OVAL,Inches(x),Inches(y),Inches(s),Inches(s));z.fill.solid();z.fill.fore_color.rgb=rgb(c);z.line.fill.background()

# 2
sl=base(2,'Le problème : une ville qui ne s’arrête jamais','01 / PROBLÉMATIQUE','Le chauffeur ne choisit pas seulement une destination. Il choisit un endroit et un moment.')
card(sl,.65,2.28,3.85,2.18,'OÙ ?','Quelle zone de prise en charge sera la plus active ?',GOLD,True)
card(sl,4.75,2.28,3.85,2.18,'QUAND ?','Quel niveau d’activité aura-t-elle à H+1 ?',CYAN,True)
card(sl,8.85,2.28,3.85,2.18,'COMBIEN ?','Combien de courses observées durant cette heure ?',GOLD,True)
txt(sl,'DÉFI : transformer des millions de trajets en décisions compréhensibles et évaluables.',.71,5.45,12, .64,20,WHITE,True)

# 3
sl=base(3,'Notre promesse : prédire et hiérarchiser','02 / OBJECTIF','Deux tâches complémentaires, une seule base de données historique.')
card(sl,.82,2.22,5.68,2.5,'RÉGRESSION','Prévoir le nombre de courses par zone et par heure :\nMAE · RMSE · WAPE',GOLD,True)
card(sl,6.81,2.22,5.68,2.5,'RANG DE PRIORITÉ','Retrouver les zones les plus actives :\nRecall@10 · DemandCapture@10',CYAN,True)
txt(sl,'Scénario réaliste : H+1, avec les observations historiques disponibles jusqu’à H−1.',.89,5.53,11.6,.8,19,GOLD2,True)

# 4
sl=base(4,'Des données publiques, un vrai volume','03 / DONNÉES','Yellow Taxi Trip Records — New York City Taxi & Limousine Commission')
card(sl,.71,2.2,3.85,2.68,'SOURCE','Fichiers Parquet mensuels\nHorodatage de prise en charge\nIdentifiant de zone (PULocationID)',GOLD)
card(sl,4.71,2.2,3.85,2.68,'PÉRIMÈTRE QUICK','Janvier → juin 2024\n45 zones les plus actives\nMillions de lignes à agréger',CYAN)
card(sl,8.71,2.2,3.85,2.68,'PÉRIMÈTRE FULL','Janvier 2024 → mars 2025\n100 zones les plus actives\nPlus exigeant en calcul',GOLD)
txt(sl,'Point critique : 1 ligne = 1 course enregistrée. Pas toute la demande des passagers.',.75,5.61,11.5,.83,17,MUTED)

# 5
sl=base(5,'Architecture : du trajet brut à la prévision','04 / PIPELINE SPARK','Toute la préparation volumineuse et les modèles sont réalisés sous Spark.')
for t,x,color in [('BRONZE\nParquet brut',.7,PANEL),('SILVER\nZone × heure',3.96,PANEL),('GOLD\nFeatures temporelles',7.22,PANEL),('MLlib\nPrévisions',10.48,PANEL)]:
    shape(sl,x,2.52,2.22,1.52,color)
    txt(sl,t,x+.10,2.73,2.02,.88,18,WHITE,True,PP_ALIGN.CENTER)
for x in [3.14,6.4,9.65]:arrow(sl,x,2.95)
for text,x in [('Lecture / filtre',.9),('GROUP BY + zéros',4.03),('Window lag / rolling',7.29),('Pipeline + MLflow',10.43)]:
    pill(sl,text,x,4.45,2.05,GOLD)
txt(sl,'Spark manipule les trajets → le dashboard ne récupère que les prévisions agrégées du test.',.79,5.73,11.94,.7,18,MUTED)

# 6
sl=base(6,'La décision qui évite un biais majeur','05 / INGÉNIERIE','Une heure sans course doit devenir « 0 », pas disparaître du jeu de données.')
shape(sl,.86,2.23,5.4,2.52)
txt(sl,'GROUP BY seul',1.17,2.6,4.8,.43,21,RED,True)
txt(sl,'Il ne produit que les heures\noù au moins une course existe.',1.16,3.33,4.73,.99,18,WHITE)
shape(sl,6.58,2.23,5.75,2.52)
txt(sl,'Grille zone × heure + LEFT JOIN',6.87,2.6,5.1,.5,20,GOLD,True)
txt(sl,'Le modèle observe aussi les plages\nde faible activité : 0 course.',6.87,3.34,4.96,.94,18,WHITE)
txt(sl,'Avec Spark : date_trunc → groupBy → crossJoin → leftJoin → fillna(0)',1.09,5.45,11.8,.56,18,CYAN)

# 7
sl=base(7,'Prédire sans regarder dans le futur','06 / FEATURES','Les variables résument uniquement les heures précédentes.')
for idx,(n,t) in enumerate([('H−1','Dernière heure'),('H−24','Même heure hier'),('H−168','Même heure la semaine passée'),('Moyennes','24 h et 168 h historiques')]):
    x=.75+(idx%2)*6.26;y=2.07+(idx//2)*1.64
    card(sl,x,y,5.93,1.36,n,t,CYAN if idx%2 else GOLD)
txt(sl,'+ heure, jour de semaine, mois, week-end, zone encodée. Aucune valeur de l’heure H.',.89,5.76,11.7,.51,17,GOLD2,True)

# 8
sl=base(8,'Une vraie validation chronologique','07 / PROTOCOLE','Profil quick : les derniers mois sont réservés aux décisions et au test final.')
shape(sl,.78,2.42,7.6,1.16,'#286376');txt(sl,'TRAIN   ·   JAN – AVR 2024',1.11,2.81,6.93,.4,23,WHITE,True)
shape(sl,8.44,2.42,1.94,1.16,'#96712A');txt(sl,'VAL   ·   MAI',8.59,2.81,1.64,.4,15,WHITE,True,PP_ALIGN.CENTER)
shape(sl,10.44,2.42,2.04,1.16,'#A44845');txt(sl,'TEST   ·   JUIN',10.59,2.81,1.74,.4,15,WHITE,True,PP_ALIGN.CENTER)
card(sl,.89,4.28,3.75,1.42,'APPRENDRE','Fit des modèles + encodeur',CYAN)
card(sl,4.82,4.28,3.75,1.42,'CHOISIR','RMSE validation seulement',GOLD)
card(sl,8.75,4.28,3.75,1.42,'ÉVALUER','Test final sans retouche',RED)

# 9
sl=base(9,'Six adversaires, un protocole commun','08 / MODÉLISATION','Trois règles simples contre trois algorithmes Spark MLlib.')
for idx,(name,descr,color) in enumerate([
    ('H−1','Prévoir comme la dernière heure',MUTED),('H−24','Prévoir comme hier',MUTED),('H−168','Prévoir comme il y a 7 jours',MUTED),
    ('Linear Regression','Baseline statistique explicable',GOLD),('Random Forest','Non-linéarités et interactions',CYAN),('Gradient Boosted Trees','Combinaison séquentielle d’arbres',GOLD)]):
    col=idx%3;row=idx//3;x=.74+col*4.26;y=2.1+row*1.82
    card(sl,x,y,4.04,1.55,name,descr,color)
txt(sl,'Tous utilisent le même découpage temporel ; les transformations sont apprises sur TRAIN uniquement.',.85,6.07,12,.49,16,GOLD2,True)

# 10
sl=base(10,'L’erreur ne suffit pas : le Top 10 compte','09 / ÉVALUATION','Deux dimensions pour répondre à une même question : où aller ?')
card(sl,.75,2.1,5.94,2.68,'PRÉCISION QUANTITATIVE','RMSE : pénalise les pics mal estimés\nMAE : erreur moyenne en courses\nWAPE : erreur relative au volume',GOLD)
card(sl,6.92,2.1,5.62,2.68,'VALEUR GÉOGRAPHIQUE','Recall@10 : zones réellement actives retrouvées\nDemandCapture@10 : part réelle des courses\ndans les zones recommandées',CYAN)
txt(sl,'Même un modèle précis en moyenne peut mal classer les hotspots.',.85,5.58,11.77,.62,20,GOLD2,True)

# 11
sl=base(11,'La démonstration : une carte qui se confronte au réel','10 / EXPÉRIENCE','À partir du TEST final : l’utilisateur choisit une heure et inspecte les erreurs.')
shape(sl,.82,2.02,7.61,4.13,PANEL)
# abstract zone-tile visualization not geographical map
for row in range(5):
    for col in range(10):
        val=(row*5+col*7)%13
        cc='#D7A946' if val>9 else '#4EAEB5' if val>5 else '#27415A'
        shape(sl,1.12+col*.687,2.37+row*.68,.54,.53,cc,radius=False)
txt(sl,'APERÇU SCHÉMATIQUE — PAS DE PRÉDICTIONS RÉELLES',1.16,5.82,6.98,.25,11,GOLD2,True)
card(sl,8.65,2.18,3.84,1.17,'01 · Choisir une heure','',CYAN)
card(sl,8.65,3.46,3.84,1.17,'02 · Prévu vs réel','',GOLD)
card(sl,8.65,4.74,3.84,1.17,'03 · Top 10 & erreurs','',CYAN)

# 12
sl=base(12,'Résultats : comparer honnêtement','11 / EXPÉRIMENTATIONS','Le tableau est automatiquement renseigné à partir du vrai run lorsque celui-ci existe.')
if R:
    test=R.get('test_metrics',{})
    best=R.get('selected_model','?')
    best_base=min(R.get('test_baselines',{}).items(),key=lambda kv:kv[1]['RMSE']) if R.get('test_baselines') else None
    data=[('MEILLEUR MODÈLE ML',best,GOLD),('RMSE TEST',f"{test.get('RMSE',0):.2f} courses / zone / h",CYAN),
          ('RECALL@10',f"{100*test.get('Top10_Recall',0):.1f}%",GOLD),('MEILLEURE BASELINE',f"{best_base[0]} / RMSE {best_base[1]['RMSE']:.2f}" if best_base else 'Non disponible',CYAN)]
else:
    data=[('MEILLEUR MODÈLE ML','Après exécution de train.py',GOLD),('RMSE TEST','Mesuré — jamais inventé',CYAN),
          ('RECALL@10','Mesuré — jamais inventé',GOLD),('MEILLEURE BASELINE','Comparaison obligatoire',CYAN)]
for idx,(label,value,color) in enumerate(data):
    x=.75+(idx%2)*6.22;y=2.13+(idx//2)*1.69
    card(sl,x,y,5.94,1.47,label,value,color)
txt(sl,'Un modèle ML inférieur à la baseline doit être présenté comme tel : c’est un résultat scientifique.',.91,5.9,11.8,.51,16,GOLD2,True)

# 13
sl=base(13,'Suivre, comparer, reproduire','12 / MLFLOW','Chaque expérience conserve ses paramètres, métriques et durée.')
card(sl,.78,2.27,3.81,2.48,'RUNS','Linear Regression\nRandom Forest\nGradient-Boosted Trees',GOLD)
card(sl,4.74,2.27,3.81,2.48,'MÉTRIQUES','RMSE / MAE / WAPE\nRecall@10 / Capture@10\nTemps d’ajustement',CYAN)
card(sl,8.7,2.27,3.81,2.48,'REPRODUCTIBILITÉ','MLflow SQLite\nModèle Spark sauvegardé\nRésultats CSV / JSON',GOLD)
txt(sl,'Le suivi expérimental montre les choix et évite de ne présenter que le meilleur chiffre.',.81,5.52,11.8,.57,18,MUTED)

# 14
sl=base(14,'Les limites font partie du résultat','13 / DISCUSSION','Le système n’est ni un dispatching de taxis, ni une mesure exhaustive des besoins.')
for idx,(name,descr) in enumerate([('BIAIS DE DEMANDE','Courses réalisées ≠ demandes non servies'),('PÉRIMÈTRE','Top 45/100 zones, pas toute la ville'),('VARIABLES ABSENTES','Météo, événements, incidents'),('HORIZON','Prévision rolling H+1, pas multi-jours')]):
    x=.76+(idx%2)*6.21;y=2.0+(idx//2)*1.7
    card(sl,x,y,5.96,1.52,name,descr,RED if idx%2 else CYAN)
txt(sl,'Améliorations : validation glissante, météo, réseau routier, nouveaux mois, tests de scalabilité.',.87,5.79,11.72,.5,17,GOLD2,True)

# 15
sl=base(15,'Transformer les trajets en information utile','14 / CONCLUSION','Une chaîne de données rigoureuse, reproductible et démontrable.')
txt(sl,'TAXI ORACLE',1.03,2.03,10.2,.91,48,GOLD,True)
txt(sl,'Millions de trajets  →  zones × heures  →  MLlib  →  carte réelle',1.07,3.4,11.6,.66,22,WHITE,True)
shape(sl,1.05,4.72,11.19,.9,PANEL)
txt(sl,'PROCHAINE ÉTAPE : DÉMONSTRATION LIVE',1.37,5.02,10.56,.31,19,CYAN,True,PP_ALIGN.CENTER)
txt(sl,'Spark · MLflow · visualisation · réflexion critique',1.11,6.32,11.2,.44,16,MUTED)

out=ROOT/'TaxiOracle_Soutenance.pptx'
prs.save(out)
print(f'{out}: {len(prs.slides)} slides | results={bool(R)}')
