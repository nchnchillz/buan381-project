"""Independent baseline replication. Run from version10 directory."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit, ndtr
from sklearn.metrics import roc_auc_score
P=Path.cwd()
OUT=P/'finalv_python_results'; OUT.mkdir(exist_ok=True)
D=pd.read_csv(P/'data/concert_data.csv'); A=pd.read_csv(P/'data/partition_indices.csv'); tr=A.loc[A.partition=='train','row'].to_numpy(); te=A.loc[A.partition=='holdout','row'].to_numpy(); folds=A.set_index('row').fold
num=['venue_size','artist_price','artist_sellout_rate']; cat=['genre','region','weekend']
def design(t, i, m, knots=3):
    x=D.loc[i,num].to_numpy(); z=(x-D.loc[t,num].mean().to_numpy())/D.loc[t,num].std().replace(0,1).to_numpy(); v=z[:,0]
    if m in range(1,5): return np.column_stack([v**j for j in range(m+1)])
    if m==5:
        a=(D.loc[t,num[0]]-D.loc[t,num[0]].mean())/D.loc[t,num[0]].std(); k=np.unique(np.quantile(a,np.linspace(0,1,knots+2))); d=lambda q:(np.maximum(v-q,0)**3-np.maximum(v-k[-1],0)**3)/(k[-1]-q)
        return np.column_stack([np.ones(len(i)),v,*[d(q)-d(k[-2]) for q in k[:-2]]])
    return np.column_stack([np.ones(len(i)),z,*[(D.loc[i,c]==l).to_numpy(float) for c in cat for l in sorted(D.loc[t,c].unique())[1:]]])
def fit(t,i,m,cls=False,knots=3,neighbors=5,depth=3):
    X=design(t,t,6 if cls else m,knots); Z=design(t,i,6 if cls else m,knots); y=D.loc[t,'sold_out' if cls else 'revenue'].to_numpy()
    if not cls and m==7:
        return np.array([y[np.lexsort((t,((X[:,1:]-v[1:])**2).sum(1)))[:neighbors]].mean() for v in Z]),[]
    if cls and m==3:
        def grow(X,y,depth):
            p=y.mean(); loss=len(y)*p*(1-p); best=None
            if depth and len(y)>=10 and 0<p<1:
                for j in range(1,X.shape[1]):
                    o=np.argsort(X[:,j],kind='stable'); a=X[o,j]; s=np.cumsum(y[o]); n=len(y)
                    for k in range(5,n-4):
                        if a[k-1]==a[k]:continue
                        q=s[k-1]/k;r=(s[-1]-s[k-1])/(n-k); l=k*q*(1-q)+(n-k)*r*(1-r)
                        if l<loss-1e-10:loss=l;best=(j,(a[k-1]+a[k])/2)
            if best is None:return p
            j,v=best;b=X[:,j]<=v;return (j,v,grow(X[b],y[b],depth-1),grow(X[~b],y[~b],depth-1))
        root=grow(X,y,depth)
        def pred(v,n):return pred(v,n[2] if v[n[0]]<=n[1] else n[3]) if isinstance(n,tuple) else n
        return np.array([pred(v,root) for v in Z]),[]
    b=np.linalg.lstsq(X,y,rcond=None)[0]
    if cls and m in (1,2):
        link=expit if m==1 else ndtr;b=np.zeros(X.shape[1])
        for _ in range(100):
            eta=X@b;p=np.clip(link(eta),1e-8,1-1e-8);der=p*(1-p) if m==1 else np.exp(-eta**2/2)/np.sqrt(2*np.pi);w=np.sqrt(np.maximum(1e-8,der**2/(p*(1-p))));n=np.linalg.lstsq(X*w[:,None],w*(eta+(y-p)/np.maximum(der,1e-8)),rcond=None)[0];diff=np.max(abs(n-b));b=n
            if diff<1e-7:break
        return link(Z@b),b
    return Z@b,b


assert len(D)==714 and len(tr)==500 and len(te)==214
assert set(tr).isdisjoint(te)
print(f"{len(D)} rows; {len(tr)} training; {len(te)} holdout")

rows=[]; co=[]
for cls,names in [(False,['Linear','Quadratic','Cubic','Quartic','Natural spline','Multiple linear','KNN']),(True,['Linear probability','Logit','Probit','Classification tree'])]:
    for j,name in enumerate(names):
        m=j if cls else j+1; p,b=fit(tr,tr,m,cls); q,_=fit(tr,te,m,cls); cv=np.empty(len(tr))
        for k in range(1,6):
            mask=folds.loc[tr].to_numpy()==k;cv[mask],_=fit(tr[~mask],tr[mask],m,cls)
        for split,ids,v in [('train',tr,p),('cv',tr,cv),('holdout',te,q)]:
            y=D.loc[ids,'sold_out' if cls else 'revenue'].to_numpy(); metrics={'AUC':roc_auc_score(y,v),'accuracy':np.mean((v>=.5)==y)} if cls else {'RMSE':np.sqrt(np.mean((v-y)**2))}
            rows.extend(dict(model=name,split=split,metric=k,value=x) for k,x in metrics.items())
        co.extend(dict(model=name,term=j,value=x) for j,x in enumerate(b))
pd.DataFrame(rows).to_csv(OUT/'baseline_metrics.csv',index=False);pd.DataFrame(co).to_csv(OUT/'baseline_coefficients.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))


def normal(x):
    a=np.abs(x); t=1/(1+.2316419*a)
    p=1-np.exp(-a*a/2)/np.sqrt(2*np.pi)*t*(.31938153+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429))))
    return np.where(x<0,1-p,p)

def penal(t,i,m,cls,pen,lam):
    if lam==0:
        pred,b=fit(t,i,m,cls); return pred,b,True
    X=design(t,t,6 if cls else m); Z=design(t,i,6 if cls else m)
    mu=X.mean(0); sig=X.std(0,ddof=1); mu[0]=0; sig[0]=1; sig[sig==0]=1
    X=(X-mu)/sig; Z=(Z-mu)/sig
    scale=1 if cls else 1e6; y=D.loc[t,'sold_out' if cls else 'revenue'].to_numpy()/scale
    link=expit if cls and m==1 else normal if cls and m==2 else lambda x:x
    b=np.zeros(X.shape[1]); b[0]=y.mean(); step=1/(2*len(b)+lam); valid=False
    for _ in range(4000):
        eta=X@b; pr=link(eta); e=pr-y
        if cls and m==2:
            pr=np.clip(pr,1e-10,1-1e-10); e=(pr-y)*np.exp(-eta**2/2)/np.sqrt(2*np.pi)/(pr*(1-pr))
        g=X.T@e/len(y)
        if pen=='Ridge': g[1:]+=lam*b[1:]
        nxt=b-step*g
        if pen=='Lasso': nxt[1:]=np.sign(nxt[1:])*np.maximum(0,np.abs(nxt[1:])-step*lam)
        diff=np.max(np.abs(nxt-b)); b=nxt
        if diff<1e-7: valid=True; break
    raw=b*scale/sig; raw[0]=scale*(b[0]-np.sum(b[1:]*mu[1:]/sig[1:]))
    return scale*link(Z@b),raw,valid

def run_grid(cls,m,name,method,grid,default):
    def f(t,i,v):
        if method in ('Ridge','Lasso'): return penal(t,i,m,cls,method,v)
        kwargs={method:v}; pred,b=fit(t,i,m,cls,**kwargs); return pred,b,True
    def score(ids,p):
        y=D.loc[ids,'sold_out' if cls else 'revenue'].to_numpy()
        return roc_auc_score(y,p) if cls else np.sqrt(np.mean((p-y)**2))
    def acc(ids,p): return np.mean((p>=.5)==D.loc[ids,'sold_out'].to_numpy()) if cls else np.nan
    out=[]; coeff=[]
    for v in grid:
        pred,b,valid=f(tr,tr,v); cv=np.empty(len(tr))
        for k in range(1,6):
            mask=folds.loc[tr].to_numpy()==k; cv[mask],_,ok=f(tr[~mask],tr[mask],v); valid=valid and ok
        out.append(dict(model=name,method=method,setting=v,train=score(tr,pred),cv=score(tr,cv),train_accuracy=acc(tr,pred),cv_accuracy=acc(tr,cv),valid=valid,holdout=np.nan,holdout_accuracy=np.nan))
        coeff.extend(dict(model=name,method=method,setting=v,term=j,value=x,valid=valid) for j,x in enumerate(b))
    best=(max if cls else min)([r for r in out if r['valid']],key=lambda r:r['cv_accuracy'] if cls else r['cv']); base=next(r for r in out if r['setting']==default)
    for r in (base,best):
        hp=f(tr,te,r['setting'])[0]; r['holdout']=score(te,hp); r['holdout_accuracy']=acc(te,hp)
    return out,coeff,best


grid=[0,.001,.01,.05,.1,.5,1]
results=[]; coefficients=[]; selected=[]
for cls,models in [(False,[(1,'Linear'),(2,'Quadratic'),(3,'Cubic'),(4,'Quartic'),(6,'Multiple linear')]),(True,[(0,'Linear probability'),(1,'Logit'),(2,'Probit')])]:
    for m,name in models:
        for method in ['Ridge','Lasso']:
            r,c,b=run_grid(cls,m,name,method,grid,0); results+=r; coefficients+=c; selected.append(b); print(name,method,b['setting'],b['cv'],flush=True)
for cls,m,name,method,g,d in [(False,5,'Natural spline','knots',range(1,6),3),(False,7,'KNN','neighbors',[1,3,5,9,15,25],5),(True,3,'Classification tree','depth',range(1,7),3)]:
    r,c,b=run_grid(cls,m,name,method,g,d); results+=r; coefficients+=c; selected.append(b)
for name,data in [('tuning_metrics',results),('tuning_coefficients',coefficients),('selected_hyperparameters',selected)]: pd.DataFrame(data).to_csv(OUT/(name+'.csv'),index=False)
print(pd.DataFrame(selected).to_string(index=False))



assert len(results)==129 and len(selected)==19
print("Completed 129 configurations and 19 selections. Cross-validation uses pooled out-of-fold predictions; classification selection uses accuracy at 0.5.")
