# BUAN 381 | Independent R replication (base R only)
# Run from the project folder containing data/ and Python CSV exports.
if (!file.exists('data/concert_data.csv')) stop('Set working directory to BUAN 381 Final Project first.')
D <- read.csv('data/concert_data.csv', stringsAsFactors=FALSE)
A <- read.csv('data/partition_indices.csv', stringsAsFactors=FALSE)
tr <- A$row[A$partition=='train']+1L; te <- A$row[A$partition=='holdout']+1L
fold <- setNames(A$fold,A$row+1L)
stopifnot(nrow(D)==714,length(tr)==500,length(te)==214,!anyDuplicated(c(tr,te)),setequal(c(tr,te),seq_len(nrow(D))),all(table(fold[as.character(tr)])==100))
num <- c('venue_size','artist_price','artist_sellout_rate'); catvars <- c('genre','region','weekend')
# Training-only feature engineering; R indices are one-based.
design <- function(t,i,m,knots=3) {
  x <- as.matrix(D[i,num]); a <- as.matrix(D[t,num]); s <- apply(a,2,sd); s[s==0]<-1
  z <- sweep(sweep(x,2,colMeans(a)),2,s,'/'); v <- z[,1]
  if(m %in% 1:4) return(outer(v,0:m,'^'))
  if(m==5) {
    k <- unique(as.numeric(quantile((a[,1]-mean(a[,1]))/sd(a[,1]),seq(0,1,length.out=knots+2),type=7)))
    d <- function(q) (pmax(v-q,0)^3-pmax(v-tail(k,1),0)^3)/(tail(k,1)-q)
    return(cbind(1,v,sapply(head(k,-2),function(q) d(q)-d(k[length(k)-1]))))
  }
  X <- cbind(1,z)
  for(c in catvars) for(l in sort(unique(D[t,c]),method='radix')[-1]) X <- cbind(X,as.numeric(D[i,c]==l))
  X
}
# SVD least squares, including rank-deficient designs.
lsfit <- function(X,y) { s<-svd(X); keep<-s$d>max(dim(X))*.Machine$double.eps*max(s$d); as.vector(s$v[,keep,drop=FALSE]%*%(crossprod(s$u[,keep,drop=FALSE],y)/s$d[keep])) }
fit <- function(t,i,m,cls=FALSE,knots=3,neighbors=5,depth=3) {
 X<-design(t,t,if(cls) 6 else m,knots); Z<-design(t,i,if(cls) 6 else m,knots); y<-D[t,if(cls) 'sold_out' else 'revenue']
 if(!cls && m==7) return(list(pred=apply(Z,1,function(v) mean(y[head(order(rowSums(sweep(X[,-1,drop=FALSE],2,v[-1])^2),t),neighbors)])),b=numeric()))
 if(cls && m==3) {
  grow<-function(X,y,dep) {
   p<-mean(y); n<-length(y); loss<-n*p*(1-p); best<-NULL
   if(dep>0 && n>=10 && p>0 && p<1) for(j in 2:ncol(X)) {
    o<-order(X[,j],method='radix'); a<-X[o,j]; s<-cumsum(y[o]); k<-5:(n-5); q<-s[k]/k; r<-(s[n]-s[k])/(n-k); l<-k*q*(1-q)+(n-k)*r*(1-r)
    for(h in seq_along(k)) if(a[k[h]]!=a[k[h]+1] && l[h]<loss-1e-10) {loss<-l[h]; best<-c(j,(a[k[h]]+a[k[h]+1])/2)}
   }
   if(is.null(best)) return(p)
   b<-X[,best[1]]<=best[2]; list(j=best[1],v=best[2],left=grow(X[b,,drop=FALSE],y[b],dep-1),right=grow(X[!b,,drop=FALSE],y[!b],dep-1))
  }
  root<-grow(X,y,depth); predict1<-function(v,n) {if(!is.list(n)) return(n); predict1(v,if(v[n$j]<=n$v) n$left else n$right)}
  return(list(pred=apply(Z,1,predict1,n=root),b=numeric()))
 }
 b<-lsfit(X,y)
 if(cls && m %in% 1:2) {
  link<-if(m==1) plogis else pnorm; b<-rep(0,ncol(X))
  for(it in 1:100) {eta<-as.vector(X%*%b); p<-pmin(pmax(link(eta),1e-8),1-1e-8); der<-if(m==1) p*(1-p) else dnorm(eta); w<-sqrt(pmax(1e-8,der^2/(p*(1-p)))); nxt<-lsfit(X*w,w*(eta+(y-p)/pmax(der,1e-8))); dif<-max(abs(nxt-b)); b<-nxt; if(dif<1e-7) break}
  return(list(pred=link(as.vector(Z%*%b)),b=b))
 }
 list(pred=as.vector(Z%*%b),b=b)
}
auc<-function(y,p) {n<-sum(y==1); k<-sum(y==0); (sum(rank(p,ties.method='average')[y==1])-n*(n+1)/2)/(n*k)}
score<-function(ids,p,cls) {y<-D[ids,if(cls) 'sold_out' else 'revenue']; if(cls) auc(y,p) else sqrt(mean((p-y)^2))}
revnames<-c('Linear','Quadratic','Cubic','Quartic','Natural spline','Multiple linear','KNN'); clnames<-c('Linear probability','Logit','Probit','Classification tree')
rows<-list(); co<-list()
for(cls in c(FALSE,TRUE)) for(j in seq_along(if(cls) clnames else revnames)) {
 name<-(if(cls) clnames else revnames)[j]; m<-if(cls) j-1 else j; f<-fit(tr,tr,m,cls); h<-fit(tr,te,m,cls); cv<-numeric(length(tr))
 for(k in 1:5) {mask<-fold[as.character(tr)]==k; cv[mask]<-fit(tr[!mask],tr[mask],m,cls)$pred}
 for(split in c('train','cv','holdout')) {ids<-if(split=='holdout') te else tr; p<-switch(split,train=f$pred,cv=cv,holdout=h$pred); rows[[length(rows)+1]]<-data.frame(model=name,split=split,metric=if(cls) 'AUC' else 'RMSE',value=score(ids,p,cls)); if(cls) rows[[length(rows)+1]]<-data.frame(model=name,split=split,metric='accuracy',value=mean((p>=.5)==D[ids,'sold_out']))}
 if(length(f$b)) co[[length(co)+1]]<-data.frame(model=name,term=seq_along(f$b)-1,value=f$b)
}
baseline<-do.call(rbind,rows); baseline_co<-do.call(rbind,co); print(baseline)
# Match the Python regularized optimizer, not a package-specific penalty convention.
normal<-function(x) {a<-abs(x); t<-1/(1+.2316419*a); p<-1-dnorm(a)*t*(.31938153+t*(-.356563782+t*(1.781477937+t*(-1.821255978+t*1.330274429)))); ifelse(x<0,1-p,p)}
penal<-function(t,i,m,cls,pen,lam) {
 if(lam==0) {f<-fit(t,i,m,cls); f$valid<-TRUE; return(f)}
 X<-design(t,t,if(cls) 6 else m); Z<-design(t,i,if(cls) 6 else m); mu<-colMeans(X); sig<-apply(X,2,sd); mu[1]<-0; sig[1]<-1; sig[sig==0]<-1
 X<-sweep(sweep(X,2,mu),2,sig,'/'); Z<-sweep(sweep(Z,2,mu),2,sig,'/'); scale<-if(cls) 1 else 1e6; y<-D[t,if(cls) 'sold_out' else 'revenue']/scale
 link<-if(cls && m==1) plogis else if(cls && m==2) normal else identity
 b<-rep(0,ncol(X)); b[1]<-mean(y); step<-1/(2*length(b)+lam); valid<-FALSE
 for(it in 1:4000) {eta<-as.vector(X%*%b); pr<-link(eta); e<-pr-y; if(cls && m==2) {pr<-pmin(pmax(pr,1e-10),1-1e-10); e<-(pr-y)*dnorm(eta)/(pr*(1-pr))}; g<-as.vector(crossprod(X,e))/length(y); if(pen=='Ridge') g[-1]<-g[-1]+lam*b[-1]; nxt<-b-step*g; if(pen=='Lasso') nxt[-1]<-sign(nxt[-1])*pmax(0,abs(nxt[-1])-step*lam); dif<-max(abs(nxt-b)); b<-nxt; if(dif<1e-7) {valid<-TRUE;break}}
 raw<-b*scale/sig; raw[1]<-scale*(b[1]-sum(b[-1]*mu[-1]/sig[-1])); list(pred=scale*link(as.vector(Z%*%b)),b=raw,valid=valid)
}
run_grid<-function(cls,m,name,method,grid,default) {
 f<-function(t,i,v) {if(method %in% c('Ridge','Lasso')) return(penal(t,i,m,cls,method,v)); a<-do.call(fit,c(list(t=t,i=i,m=m,cls=cls),setNames(list(v),method))); a$valid<-TRUE;a}
 acc<-function(ids,p) if(cls) mean((p>=.5)==D[ids,'sold_out']) else NA_real_
 out<-list(); co<-list()
 for(v in grid) {a<-f(tr,tr,v); valid<-a$valid; cv<-numeric(length(tr)); for(k in 1:5) {mask<-fold[as.character(tr)]==k; q<-f(tr[!mask],tr[mask],v);cv[mask]<-q$pred;valid<-valid && q$valid}; out[[length(out)+1]]<-data.frame(model=name,method=method,setting=v,train=score(tr,a$pred,cls),cv=score(tr,cv,cls),train_accuracy=acc(tr,a$pred),cv_accuracy=acc(tr,cv),valid=valid,holdout=NA_real_,holdout_accuracy=NA_real_); if(length(a$b)) co[[length(co)+1]]<-data.frame(model=name,method=method,setting=v,term=seq_along(a$b)-1,value=a$b,valid=valid)}
 out<-do.call(rbind,out); ix<-which(out$valid); best<-ix[if(cls) which.max(out$cv_accuracy[ix]) else which.min(out$cv[ix])]; base<-which(out$setting==default); for(j in unique(c(base,best))) {hp<-f(tr,te,out$setting[j])$pred;out$holdout[j]<-score(te,hp,cls);out$holdout_accuracy[j]<-acc(te,hp)}
 cat(name,method,'selected',out$setting[best],'CV',out$cv[best],'\n'); list(rows=out,co=do.call(rbind,co),best=out[best,])
}
results<-list(); grid<-c(0,.001,.01,.05,.1,.5,1)
for(cls in c(FALSE,TRUE)) for(m in if(cls) 0:2 else c(1:4,6)) for(method in c('Ridge','Lasso')) results[[length(results)+1]]<-run_grid(cls,m,if(cls) clnames[m+1] else revnames[m],method,grid,0)
results[[length(results)+1]]<-run_grid(FALSE,5,'Natural spline','knots',1:5,3)
results[[length(results)+1]]<-run_grid(FALSE,7,'KNN','neighbors',c(1,3,5,9,15,25),5)
results[[length(results)+1]]<-run_grid(TRUE,3,'Classification tree','depth',1:6,3)
tuning<-do.call(rbind,lapply(results,`[[`,'rows')); tuning_co<-do.call(rbind,lapply(results,`[[`,'co')); selected<-do.call(rbind,lapply(results,`[[`,'best'))
stopifnot(nrow(tuning)==129,nrow(selected)==19)
# Separate R outputs; never overwrite Python results.
options(digits=17); dir.create('finalv_R_results',showWarnings=FALSE)
outputs<-list(baseline_metrics=baseline,baseline_coefficients=baseline_co,tuning_metrics=tuning,tuning_coefficients=tuning_co,selected_hyperparameters=selected)
for(n in names(outputs)) write.csv(outputs[[n]],file.path('finalv_R_results',paste0(n,'.csv')),row.names=FALSE)
# Compare all exported numeric fields and convergence flags, including missing rows.
# Three significant digits via rounded values; tiny numerical zeros use 1e-8 absolute tolerance.
compare<-function(name,keys,fields) {
 path<-file.path('finalv_python_results',paste0(name,'.csv')); if(!file.exists(path)) return(data.frame(table=name,key='missing Python file',field='',python=NA,R=NA,passed=FALSE))
 p<-read.csv(path,stringsAsFactors=FALSE); r<-outputs[[name]]; p$.present<-TRUE;r$.present<-TRUE
 z<-merge(p,r,by=keys,all=TRUE,suffixes=c('.py','.r')); present<-!is.na(z$.present.py)&!is.na(z$.present.r); key<-do.call(paste,c(z[keys],sep=' | ')); ans<-list()
 for(f in fields) {a<-z[[paste0(f,'.py')]]; b<-z[[paste0(f,'.r')]]; if(f=='valid') {a<-tolower(as.character(a))=='true';b<-tolower(as.character(b))=='true'; ok<-a==b} else {ok<-(signif(a,3)==signif(b,3)) | (abs(a-b)<=1e-8)}; ok[is.na(a)&is.na(b)]<-TRUE;ok[is.na(ok)]<-FALSE; ans[[length(ans)+1]]<-data.frame(table=name,key=key,field=f,python=as.character(a),R=as.character(b),passed=present&ok)}
 do.call(rbind,ans)
}
checks<-rbind(compare('baseline_metrics',c('model','split','metric'),'value'),compare('baseline_coefficients',c('model','term'),'value'),compare('tuning_metrics',c('model','method','setting'),c('train','cv','holdout','train_accuracy','cv_accuracy','holdout_accuracy','valid')),compare('tuning_coefficients',c('model','method','setting','term'),c('value','valid')),compare('selected_hyperparameters',c('model','method','setting'),c('train','cv','holdout','train_accuracy','cv_accuracy','holdout_accuracy','valid')))
write.csv(checks,'finalv_R_results/validation_results.csv',row.names=FALSE)
print(selected); print(with(checks,table(table,passed))); cat('All R/Python comparisons passed:',all(checks$passed),'\n'); print(head(checks[!checks$passed,],20))

