"""Score completed single-rater tank review without simulating labels."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT=Path(__file__).resolve().parents[2]
POSITIVE={"bunded reservoir/tank","temple tank"}
ALLOWED=POSITIVE|{"other artificial water body","natural water body","modern/non-water feature","unclear"}

def wilson(successes:int,total:int,z:float=1.96)->tuple[float,float]:
    if total==0:return np.nan,np.nan
    p=successes/total; d=1+z*z/total; c=(p+z*z/(2*total))/d
    h=z*np.sqrt(p*(1-p)/total+z*z/(4*total*total))/d
    return c-h,c+h

def main()->None:
    package=ROOT/'data/private/tanks/review_package'
    sheet=pd.read_csv(package/'tank_review_sheet.csv'); key=pd.read_csv(package/'tank_review_key_private.csv')
    if sheet.classification.isna().any() or sheet.classification.astype(str).str.strip().eq('').any():
        raise SystemExit('Review is incomplete; no metrics were produced')
    invalid=set(sheet.classification)-ALLOWED
    if invalid:raise SystemExit(f'Invalid rubric labels: {sorted(invalid)}')
    reviewed=sheet.merge(key,on='review_id',validate='one_to_one'); reviewed['review_positive']=reviewed.classification.isin(POSITIVE)
    unique=reviewed.sort_values('review_id').drop_duplicates('sample_id'); detections=unique[unique.selection_group.eq('model_detection')]
    successes=int(detections.review_positive.sum()); total=len(detections); low,high=wilson(successes,total)
    repeats=reviewed[reviewed.repeat_pair.notna()&reviewed.repeat_pair.ne('')]
    pairs=repeats.pivot(index='repeat_pair',columns='review_id',values='classification').dropna()
    kappa=cohen_kappa_score(pairs.iloc[:,0],pairs.iloc[:,1]) if len(pairs) else np.nan
    output=pd.DataFrame([{'review_type':'author-labeled, single rater','detection_n':total,'review_positive_n':successes,
        'precision':successes/total if total else np.nan,'precision_ci95_low':low,'precision_ci95_high':high,
        'repeat_pairs':len(pairs),'intra_rater_cohen_kappa':kappa,'field_or_expert_validated':False}])
    output.to_csv(ROOT/'results/tables/tank_author_review_results.csv',index=False);print(output.to_string(index=False))

if __name__=='__main__':main()
