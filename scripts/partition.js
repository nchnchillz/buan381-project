function seededRng(seed){let a=seed>>>0;return()=>{a=(a+0x6D2B79F5)>>>0;let t=a;t=Math.imul(t^(t>>>15),t|1);t^=t+Math.imul(t^(t>>>7),t|61);return((t^(t>>>14))>>>0)/4294967296}}
function shuffle(a,rng){for(let i=a.length-1;i>0;i--){const j=Math.floor(rng()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
function partition(n,seed,share){const idx=shuffle([...Array(n).keys()],seededRng(seed)),k=Math.round(n*share);return{train:idx.slice(0,k),holdout:idx.slice(k)}}
function makeFolds(train,K){return train.map((row,i)=>({row,fold:i%K+1}))}
console.log(JSON.stringify(partition(714,10,.7)))