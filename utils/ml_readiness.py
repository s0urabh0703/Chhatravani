"""Synthetic-only evaluation; no real complaint text used for training."""
import json
from pathlib import Path
from functools import lru_cache
from utils.ml_assistant import model

@lru_cache(maxsize=1)
def evaluate():
    from sklearn.base import clone
    from sklearn.model_selection import StratifiedKFold, cross_val_predict
    from sklearn.metrics import accuracy_score, precision_recall_fscore_support, confusion_matrix
    data=json.loads((Path(__file__).resolve().parents[1]/'ml'/'training.json').read_text(encoding='utf-8'))
    x,y=zip(*[(s,k) for k,examples in data.items() for s in examples])
    labels=sorted(data)
    folds=min(4,min(map(len,data.values())))
    pred=cross_val_predict(clone(model()),list(x),list(y),cv=StratifiedKFold(folds,shuffle=True,random_state=42))
    p,r,f,_=precision_recall_fscore_support(y,pred,average='macro',zero_division=0)
    return dict(n=len(x),folds=folds,labels=labels,matrix=confusion_matrix(y,pred,labels=labels).tolist(),metrics={'Accuracy':accuracy_score(y,pred),'Macro precision':p,'Macro recall':r,'Macro F1':f})


def readiness(total,closed,escalated,months):
    # These are screening floors, not evidence of model validity.
    return [('Recurring issue clustering',total,50,'complaints'),('Resolution prediction',closed,200,'closed complaints'),('Escalation prediction',min(escalated,total-escalated),100,'cases in smaller outcome group'),('Monthly forecasting',months,24,'observed submission months')]
