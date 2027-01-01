"""Small one-head Transformer-inspired encoder, trained from scratch with NumPy.
One self-attention residual block + position encoding + feed-forward residual
+ masked mean pooling + intent classifier; deterministic numerical slot decoder.
"""
from pathlib import Path
import json,re,time
import numpy as np

def norm(text):
    return text.replace("I","ı").replace("İ","i").lower().strip()

NUMBER_WORDS = {"sıfır":0,"bir":1,"iki":2,"üç":3,"dört":4,"beş":5,"altı":6,"yedi":7,"sekiz":8,"dokuz":9,"on":10,
                "yirmi":20,"otuz":30,"kırk":40,"elli":50,"altmış":60,"yetmiş":70,"seksen":80,"doksan":90,"yüz":100}
def tokens(text):
    raw=re.findall(r"[a-zçğıöşü]+|[0-9]+",norm(text))
    return ["<num>" if word.isdigit() or word in NUMBER_WORDS else word[:5] for word in raw]

def numbers(text):
    # Integer-only, nonnegative slots; compound number words form one number.
    raw=re.findall(r"[a-zçğıöşü]+|[0-9]+",norm(text))
    out=[]; group=[]
    def flush():
        if not group:return
        values=[NUMBER_WORDS[w] for w in group]
        total=0
        # Strict Turkish integer grammar: [unit] yüz [tens] [unit].
        if 100 in values:
            i=values.index(100)
            if i>1 or (i==1 and not 1<=values[0]<=9):raise ValueError("malformed number")
            total=(values[0] if i else 1)*100
            values=values[i+1:]
        if values and 10<=values[0]<=90:
            total+=values.pop(0)
        if values and 0<=values[0]<=9:
            total+=values.pop(0)
        if values:raise ValueError("malformed number")
        out.append(total);group.clear()
    for word in raw:
        if word in NUMBER_WORDS: group.append(word)
        else:
            flush()
            if word.isdigit(): out.append(int(word))
    flush()
    return out

def softmax(x):
    v=np.exp(x-x.max(axis=-1,keepdims=True))
    return v/v.sum(axis=-1,keepdims=True)

class TinyEncoder:
    def __init__(self,vocab,labels,dim=24,length=12,seed=21):
        self.vocab=vocab; self.labels=labels; self.dim=dim; self.length=length; self.rng=np.random.default_rng(seed)
        d=dim
        self.params={"E":self.rng.normal(0,.15,(len(vocab),d)).astype("f"),
                     **{k:self.rng.normal(0,1/np.sqrt(d),(d,d)).astype("f") for k in ["Q","K","V","F","G"]},
                     "O":self.rng.normal(0,1/np.sqrt(d),(d,len(labels))).astype("f"),
                     "b":np.zeros(len(labels),"f")}
        pos=np.arange(length)[:,None]; scale=10000**(np.arange(0,d,2)/d)
        self.pe=np.zeros((length,d),"f"); self.pe[:,0::2]=np.sin(pos/scale)*.1; self.pe[:,1::2]=np.cos(pos/scale)*.1

    def encode(self,texts):
        X=np.zeros((len(texts),self.length),dtype=np.int32)
        for i,t in enumerate(texts):
            ids=[self.vocab.get(tok,1) for tok in tokens(t)[:self.length]] or [1]
            X[i,:len(ids)]=ids
        return X

    def forward(self,ids,cache=False):
        p=self.params; mask=(ids!=0)
        x=(p["E"][ids]+self.pe[None,:,:])*mask[:,:,None]
        q=x@p["Q"]; k=x@p["K"]; v=x@p["V"]
        scores=q@k.transpose(0,2,1)/np.sqrt(self.dim)
        a=softmax(np.where(mask[:,None,:],scores,-1e9))
        h=x+a@v
        f=np.tanh(h@p["F"]); z=h+f@p["G"]
        weight=mask[:,:,None]/mask.sum(axis=1)[:,None,None]
        pooled=(z*weight).sum(axis=1)
        prob=softmax(pooled@p["O"]+p["b"])
        if cache:return prob,(ids,mask,x,q,k,v,a,h,f,weight,pooled)
        return prob

    def gradients(self,ids,y):
        prob,c=self.forward(ids,True); ids,mask,x,q,k,v,a,h,f,weight,pooled=c; p=self.params
        delta=prob.copy(); delta[np.arange(len(y)),y]-=1; delta/=len(y)
        g={"O":pooled.T@delta,"b":delta.sum(axis=0)}
        dz=(delta@p["O"].T)[:,None,:]*weight
        def mm(u,w): return u.reshape(-1,u.shape[-1]).T@w.reshape(-1,w.shape[-1])
        g["G"]=mm(f,dz); df=(dz@p["G"].T)*(1-f*f)
        g["F"]=mm(h,df); dh=dz+df@p["F"].T
        dv=a.transpose(0,2,1)@dh; da=dh@v.transpose(0,2,1)
        ds=a*(da-(da*a).sum(axis=-1,keepdims=True))/np.sqrt(self.dim)
        dq=ds@k; dk=ds.transpose(0,2,1)@q
        g["Q"]=mm(x,dq); g["K"]=mm(x,dk); g["V"]=mm(x,dv)
        dx=(dh+dq@p["Q"].T+dk@p["K"].T+dv@p["V"].T)*mask[:,:,None]
        g["E"]=np.zeros_like(p["E"]); np.add.at(g["E"],ids,dx)
        return g

    def train(self,rows,epochs=70,batch=32,lr=.014):
        ids=self.encode([r[0] for r in rows]); y=np.array([self.labels.index(r[1]) for r in rows])
        m={k:np.zeros_like(v) for k,v in self.params.items()}; v={k:np.zeros_like(w) for k,w in self.params.items()}; step=0
        for _ in range(epochs):
            perm=self.rng.permutation(len(y))
            for start in range(0,len(y),batch):
                i=perm[start:start+batch]; g=self.gradients(ids[i],y[i]); step+=1
                for k in self.params:
                    grad=np.clip(g[k],-2,2)
                    m[k]=.9*m[k]+.1*grad; v[k]=.999*v[k]+.001*grad*grad
                    self.params[k]-=lr*(m[k]/(1-.9**step))/(np.sqrt(v[k]/(1-.999**step))+1e-8)

    def predict(self,text):
        p=self.forward(self.encode([text]))[0]; i=int(p.argmax())
        return self.labels[i],float(p[i])

    def save(self,base):
        base=Path(base); np.savez_compressed(base.with_suffix(".npz"),**self.params)
        base.with_suffix(".json").write_text(json.dumps({"vocab":self.vocab,"labels":self.labels,"dim":self.dim,"length":self.length},ensure_ascii=False))
    @classmethod
    def load(cls,base):
        base=Path(base); model=cls(**json.loads(base.with_suffix(".json").read_text()))
        with np.load(base.with_suffix(".npz"),allow_pickle=False) as f:model.params={k:f[k] for k in f.files}
        return model

def make_model(rows):
    vocabulary={"<pad>":0,"<unk>":1}
    for text,_,_ in rows:
        for tok in tokens(text):
            if tok not in vocabulary:vocabulary[tok]=len(vocabulary)
    return TinyEncoder(vocabulary, sorted({row[1] for row in rows}))

def structured(label,value):
    action,_,arg=label.partition(":")
    if action=="reddet":return {"eylem":"reddet"}
    if action=="kalk":return {"eylem":"kalk","irtifa":3 if value is None else value}
    if action=="git":return {"eylem":action,"yon":arg,"mesafe":value}
    if action=="irtifa":return {"eylem":action,"degisim":None if value is None else value*(1 if arg=="artır" else -1)}
    if action=="dön":return {"eylem":action,"yon":arg,"aci":value}
    if action=="hız":return {"eylem":action,"deger":1 if value is None else value}
    return {"eylem":action}

# Independent conservative command-vocabulary guard. This is not a general
# natural-language recognizer; unknown forms require repetition/rephrasing.
ALLOWED_WORDS=set("""drone kalk kalkış yap yükselerek havalan havaya irtifa in iniş yere
aşağı yapsın eve dön başlangıca yerine geri başlangıç noktasına üsse kalktığın
dur bekle olduğun yerde hareket etmeden burada konumunu koru ileri git ilerle doğru
öne geriye gel arkaya sola kay sol tarafa sağa sağ yukarı çık irtifayı artır
yüksel yükselir misin yukarıya daha alçal aşağıya azalt alçalır mısın derece
çevir dönüş hızı saniyede metre saniye hız hızını yavaşla metreye ayarla olsun
onayla onay ver evet komutu onaylıyorum kabul et iptal vazgeç işlemi reddet
komuttan hemen lütfen""".split())
ALLOWED_CONFIRM={"onayla","onay ver","evet onayla","komutu onayla","onaylıyorum","kabul et","onay ver lütfen","işlemi onayla"}

def decode(model,text,threshold=.68):
    label,confidence=model.predict(text)
    t=norm(text)
    words=re.findall(r"[a-zçğıöşü]+",t)
    forbidden=r"\b(ve|sonra|ardından|ama|hem|motor\w*|pervane\w*|kalkma|inme|gitme|dönme|alçalma|yükselme|yapma|istemi\w*)\b"
    try:vals=numbers(t)
    except ValueError:return {"eylem":"reddet"},confidence,"geçersiz sayı sözdizimi"
    numeric=label.split(":")[0] in {"git","irtifa","dön","hız","kalk"}
    required=label.split(":")[0] in {"git","irtifa","dön"}
    bad_number=bool(re.search(r"(?:\d[.,]\d|[-+]\s*\d)",t))
    reason=""
    if confidence<threshold:reason="düşük model güveni"
    elif label=="reddet":reason="komut değil"
    elif re.search(forbidden,t) or len(tokens(t))>model.length:reason="çelişkili/izin dışı/uzun komut"
    elif any(w not in ALLOWED_WORDS and w not in NUMBER_WORDS for w in words):reason="izinli komut sözlüğü dışında"
    elif label=="onay" and " ".join(words) not in ALLOWED_CONFIRM:reason="belirsiz onay"
    elif bad_number or (required and len(vals)!=1) or len(vals)>1 or (not numeric and vals):reason="eksik veya geçersiz sayı"
    if reason:return {"eylem":"reddet"},confidence,reason
    return structured(label,vals[0] if vals else None),confidence,""
