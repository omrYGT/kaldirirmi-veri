import sys, json, math, statistics as st
sys.path.insert(0,'.'); sys.path.insert(0,'../inceleme')
from olcum_3050L import OLCUM
import motor_v2 as V2, motor_v3 as V3
es=json.load(open('eslesme.json')); oy={o['id']:o for o in V2.OYUN}
KOTU={'Control','Microsoft Flight Simulator'}
p=V2.pc('RTX 3050 Laptop 4GB','AMD Ryzen 5 7535HS',16,75)
def olc(M, yazdir=False):
    e=[]; icinde=0; n=0
    for k,i in es.items():
        if k in KOTU: continue
        o=oy[i]
        for ger,a in zip(OLCUM[k],('dusuk','orta','yuksek','ultra')):
            if not ger: continue
            t=M.tahmin(o,p,a)[0]; e.append(math.log(t/ger)); n+=1
            if abs(math.log(t/ger))<=math.log(1.25): icinde+=1
    return round((math.exp(st.mean(abs(x) for x in e))-1)*100,1), round(math.exp(st.median(e)),2), round(100*icinde/n), n
print('v0.2  ort hata %, medyan oran, ±25% icinde %, n:', olc(V2))
print('v0.3:', olc(V3))
V3.TABAN=False; print('v0.3 tabansız:', olc(V3)); V3.TABAN=True
