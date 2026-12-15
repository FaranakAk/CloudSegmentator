"""Regenerate the scientific communication figures from the supplied summary CSVs.
Requires pandas, numpy and matplotlib. Run: python generate_figures.py
This is figure code, not the cohort selection implementation.
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
D, F = ROOT / 'figure_data', ROOT / 'figures'
F.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':160,'savefig.bbox':'tight','font.family':'DejaVu Sans'})
BLUE, TEAL, GREY, AMBER = '#527B9D', '#237C78', '#C5CBD1', '#BB7937'

def save(fig, name):
    fig.savefig(F / name, pad_inches=.15)
    plt.close(fig)

# Human anatomy: sourced from the v0.3 human_region_summary.csv.
h = pd.read_csv(D/'human_regions.csv').sort_values('n_human_series')
fig, ax = plt.subplots(figsize=(8,4.2))
ax.barh(h.region.str.replace('_',' ').str.capitalize(), h.n_human_series, color=[TEAL if r in ('abdomen','pelvis') else '#7893AE' for r in h.region])
ax.set_xscale('log'); ax.set_xlim(9,220000); ax.set_xlabel('MRI series (log scale)')
ax.set_title('Human MRI in IDC v25: anatomy inferred from metadata',loc='left',fontweight='bold',pad=13)
for i,n in enumerate(h.n_human_series): ax.text(n*1.13,i,f'{n:,}',va='center',fontsize=9)
ax.grid(axis='x',alpha=.18)
fig.text(.12,-.035,'124,177 non-cadaver human series. Region counts overlap; metadata inferences are not image validation.',fontsize=9,color='#444444')
save(fig,'01_anatomical_distribution.png')

# Candidate counts from integrated_characterization_report.md.
a = pd.read_csv(D/'candidate_availability.csv'); y=np.arange(len(a)); none=a.patient_ids-a.source-a.other
fig,ax=plt.subplots(figsize=(8,3.5))
ax.barh(y,a.other,color=TEAL,label='Other collections'); ax.barh(y,a.source,left=a.other,color=BLUE,label='Identified TS training-source collections'); ax.barh(y,none,left=a.other+a.source,color=GREY,label='No conventional regular-volume candidate')
for i,t in enumerate(a.patient_ids): ax.text(t+4,i,str(t),va='center',fontsize=10)
ax.set_yticks(y,a.population); ax.invert_yaxis(); ax.set_xlim(0,280); ax.set_xlabel('Collection-scoped patient identifiers'); ax.set_title('Potentially usable volumes and collection provenance',loc='left',fontweight='bold'); ax.legend(loc='upper center',bbox_to_anchor=(.5,-.23),frameon=False,ncol=1,fontsize=9); ax.grid(axis='x',alpha=.16)
save(fig,'02_candidate_availability.png')

# Selection stages from population inventory, design proposal and lock.
s = pd.read_csv(D/'selection_flow.csv',dtype=str); fig,ax=plt.subplots(figsize=(8,5.3)); ax.axis('off')
for i,row in s.iterrows():
    y=1-i*.165; col=TEAL if i==len(s)-1 else '#254D69'
    ax.text(.04,y,row['count'],fontsize=17,fontweight='bold',color=col,va='center',transform=ax.transAxes)
    ax.text(.32,y+.013,row.stage,fontsize=11,fontweight='bold',va='center',transform=ax.transAxes)
    ax.text(.32,y-.045,row.details,fontsize=9.4,color='#444',va='center',transform=ax.transAxes)
    if i<len(s)-1: ax.annotate('',xy=(.18,y-.13),xytext=(.18,y-.05),xycoords=ax.transAxes,arrowprops=dict(arrowstyle='-|>',color='#9AABB9',lw=1.3))
ax.set_title('From the IDC population to a frozen evaluation cohort',loc='left',fontweight='bold',pad=26)
save(fig,'03_selection_flow.png')

# Aggregate lock manifest, not the proposed allocation.
a=pd.read_csv(D/'final_allocation.csv'); y=np.arange(len(a)); fig,ax=plt.subplots(figsize=(8,4)); x=a.ts_source_collection; z=a.other_collection
ax.barh(y,x,color=BLUE,label='Training-source collection'); ax.barh(y,z,left=x,color=TEAL,label='Other collection'); ax.set_yticks(y,['Abdomen: axial T1/T2 pairs','Abdomen: coronal T1','Abdomen: coronal T2','Pelvis: axial T1/T2 pairs','Pelvis: sagittal T1','Pelvis: sagittal T2']); ax.invert_yaxis(); ax.set_xlim(0,22); ax.set_xlabel('MRI volumes'); ax.set_title('Final cohort: anatomy, acquisition and provenance',loc='left',fontweight='bold',pad=13)
for i,(n,k) in enumerate(zip(x,z)):
    ax.text(n/2,i,str(n),color='white',ha='center',va='center',fontweight='bold'); ax.text(n+k/2,i,str(k),color='white',ha='center',va='center',fontweight='bold')
ax.legend(loc='upper center',bbox_to_anchor=(.5,-.20),ncol=2,frameon=False,fontsize=9); ax.grid(axis='x',alpha=.15)
save(fig,'04_final_allocation.png')

# Geometry-based estimates from final model-input checks.
q=pd.read_csv(D/'impactseg_coverage.csv').sort_values('impactseg_native_covered'); x=np.arange(len(q)); loss=100*(1-q.impactseg_native_covered.to_numpy()); fig,ax=plt.subplots(figsize=(8,3.6))
ax.bar(x,loss,color=np.where(loss>1,AMBER,'#7999B1'),width=.85); ax.axhline(1,color='#555',ls='--',lw=1); ax.set_ylim(0,18); ax.set_ylabel('Estimated native-grid coverage loss (%)'); ax.set_xlabel('64 locked volumes, sorted by coverage loss'); ax.set_xticks([0,15,31,47,63],[1,16,32,48,64]); ax.set_title('IMPACT-Seg: estimated coverage loss on oblique inputs',loc='left',fontweight='bold'); ax.annotate(f'{q.iloc[0].volume_code}: {loss[0]:.1f}% loss',xy=(0,loss[0]),xytext=(14,15.4),arrowprops={'arrowstyle':'->','color':'#444'},fontsize=10); ax.text(26,10.5,f'{(loss>1).sum()} / 64 volumes\nwith >1% loss',fontsize=12,fontweight='bold',color='#9A581B'); ax.grid(axis='y',alpha=.15); fig.text(.12,-.04,'Geometry-based model-input check; not measured segmentation accuracy.',fontsize=9,color='#444')
save(fig,'05_impactseg_coverage.png')
