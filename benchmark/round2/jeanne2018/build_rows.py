# Build Part 1 rows for Jeanne, Fisek & Wilson 2018 from Supplemental Table S2 (glomerulus x LHN weights, mV).
import openpyxl,collections,json,csv,statistics as st
SRC='/mnt/user-data/uploads/98f234b3-NIHMS974276-supplement-2.xlsx'
rows=list(openpyxl.load_workbook(SRC,data_only=True).active.iter_rows(values_only=True))
glom=[g.strip("'") for g in rows[1][3:]]
cells=[dict(id=r[0],line=r[1],typ=r[2],v=list(r[3:])) for r in rows[2:]]
assert len(cells)==110 and len(glom)==39
bt=collections.defaultdict(list)
for c in cells: bt[c['typ']].append(c)
tot_hits={g:sum(1 for c in cells if c['v'][i]!=0) for i,g in enumerate(glom)}
# --- long file (every cell x glomerulus value, as in Table S2) ---
with open('/home/user/work/jeanne2018_tableS2_long.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['cell_id','gal4_line','lhn_type','glomerulus','weight_mV','hit'])
    for c in cells:
        for g,v in zip(glom,c['v']): w.writerow([c['id'],c['line'],c['typ'],g,round(v,4),int(v!=0)])
# --- type x glomerulus summary ---
summ=[]
for t,cs in bt.items():
    for i,g in enumerate(glom):
        vals=[c['v'][i] for c in cs]
        kp=sum(v>0 for v in vals); kn=sum(v<0 for v in vals)
        summ.append(dict(lhn_type=t,glomerulus=g,n_cells=len(cs),n_excitatory_hit=kp,n_inhibitory_hit=kn,
            mean_hit_weight_mV=round(st.mean([v for v in vals if v!=0]),2) if kp+kn else ''))
with open('/home/user/work/jeanne2018_tableS2_type_summary.csv','w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(summ[0])); w.writeheader(); w.writerows(summ)
# --- Part 1 rows ---
STIM_COMMON=dict(stim_method='optogenetics (ReaChR, two-photon, single glomerulus)',
 stim_details='ex vivo brain; two-photon raster of 7x7x8 um voxels over antennal lobe; hit = >=25% of glomerulus voxels significant and >=2 adjacent',
 readout_method='whole-cell current clamp, ex vivo',
 stats_reported='no per-pair test; hit criteria: LHN voltage >=4 SD above baseline for >=5 consecutive 10-ms bins',
 flywire_names_given='no',interaction='no')
out=[]
def ids(cs): return '; '.join(f"{c['id']} ({c['line']})" for c in cs)
def base(t,g,cs):
    return dict(figure_panel='Table S2 (data behind Fig. 4C)',
     stim_cell_type=f'GH146+ olfactory projection neurons of glomerulus {g}',stim_driver_or_ids='GH146-Gal4 > UAS-ReaChR',
     readout_cell_type=f'lateral horn neuron morphology type {t} (Jeanne et al. 2018 naming)',readout_driver_or_ids=ids(cs),
     n_animals=f'{len(cs)} cell(s), each recorded in a different brain')
order=[]
for t,cs in bt.items():
    n=len(cs)
    for i,g in enumerate(glom):
        vals=[c['v'][i] for c in cs]; kp=sum(v>0 for v in vals); kn=sum(v<0 for v in vals)
        hv=[v for v in vals if v!=0]
        r=base(t,g,cs)
        if kn and kn==n:
            r.update(outcome_sign='-1',include='yes' if n>=2 else 'check',effect_size=str(round(st.mean(hv),1)),effect_units='mV (mean over cells)',
              figure_panel='Fig. 2D, Table S2',
              evidence=f'Table S2: all {n} recorded {t} cells hyperpolarized by {g} stimulation ({min(hv):.1f} to {max(hv):.1f} mV)',
              notes='IPSP. Stimulated population is all GH146+ PNs of the glomerulus, which in DA1 and VA1v include GABAergic PNs; the paper says the inhibition is likely monosynaptic from those PNs (text, Results).')
            if n<2: r['exclude_reason']='single recorded cell'
        elif kn:
            r.update(outcome_sign='-1',include='check',effect_size=str(round(st.mean([v for v in vals if v<0]),1)),effect_units='mV (cells with IPSP)',
              exclude_reason=f'only {kn} of {n} recorded {t} cells had an IPSP; others no hit',figure_panel='Fig. 2D, Table S2',
              evidence=f'Table S2: {kn} of {n} {t} cells hyperpolarized by {g} stimulation ({min(hv):.1f} mV); other cells no hit',
              notes='IPSP in a minority of same-type cells. Stimulated population includes GABAergic PNs (DA1, VA1v).')
        elif kp==n:
            r.update(outcome_sign='+1',include='yes' if n>=2 else 'check',effect_size=str(round(st.mean(hv),1)),effect_units='mV (mean over cells)',
              evidence=f'Table S2: all {n} recorded {t} cells depolarized by {g} stimulation ({min(hv):.1f} to {max(hv):.1f} mV)',
              notes='Same-type LHNs have similar but not identical connectivity (mean pairwise r about 0.6, text).')
            if n<2: r['exclude_reason']='single recorded cell; type defined by one neuron'
        elif kp==0 and n>=5 and tot_hits[g]>=10:
            r.update(outcome_sign='0',include='check',effect_size='',effect_units='',
              exclude_reason='rule-based null set; one paper gives many 0 rows, weighting to be decided by Lucas',
              evidence=f'Table S2: none of {n} recorded {t} cells had a hit for {g}; {g} did evoke hits in {tot_hits[g]} of 110 LHNs',
              notes='Null rule: type has >=5 cells, glomerulus evoked hits in >=10 of 110 LHNs. A miss can also be a false miss of the hit criteria.')
        else:
            continue
        order.append(r)
order.sort(key=lambda r:({'-1':0,'+1':1,'0':2}[r['outcome_sign']],r['include']!='yes',r['readout_cell_type'],r['stim_cell_type']))
d=dict(paper_key='Jeanne_2018_Neuron',doi='',decision='rows',
 reason='Single-glomerulus ReaChR photostimulation of GH146+ PNs with whole-cell recordings from 110 LHNs (39 morphology types); rows built from Supplemental Table S2 at LHN-type x glomerulus level. Partial-type connections (k<n cells) are in jeanne2018_tableS2_type_summary.csv, not rows.',
 common=STIM_COMMON,rows=order)
json.dump(d,open('/home/user/work/j/jeanne18_rows.json','w'),indent=1)
c=collections.Counter((r['outcome_sign'],r['include']) for r in order); print(len(order),dict(c))
part=sum(1 for s in summ if 0<s['n_excitatory_hit']<s['n_cells'] and not s['n_inhibitory_hit']); print('partial excitatory pairs not made into rows:',part)
