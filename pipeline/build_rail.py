import json, math
src=json.load(open('kr-rail-map/data/lines.geojson'))
K=111000; C=math.cos(math.radians(37.5))
def segd(p,a,b):
    ax,ay,bx,by,px,py=a[0]*K*C,a[1]*K,b[0]*K*C,b[1]*K,p[0]*K*C,p[1]*K
    dx,dy=bx-ax,by-ay; l=dx*dx+dy*dy
    t=((px-ax)*dx+(py-ay)*dy)/l if l else 0; t=max(0,min(1,t))
    return math.hypot(px-ax-t*dx,py-ay-t*dy)
def dp(pts,eps=25):
    if len(pts)<3: return pts
    md,mi=0,0
    for i in range(1,len(pts)-1):
        d=segd(pts[i],pts[0],pts[-1])
        if d>md: md,mi=d,i
    if md>eps: return dp(pts[:mi+1],eps)[:-1]+dp(pts[mi:],eps)
    return [pts[0],pts[-1]]
def lines_of(g):
    return [g['coordinates']] if g['type']=='LineString' else g['coordinates']
def inbox(ls):
    return True
OPEN_SKIP={'wolmi-sea-train','incheon-international-airport-shuttle-train','incheon-airport-maglev-line-eastbound','jichuk-depot-line','seoul-metro-line-4-chang-dong-depot-line','seoul-metro-line-4-nowon-chang-dong-line','gtx-a-changneung','dongbu-line'}
# kr-rail-map이 2026-12 이후 공사 노선을 직접 싣기 시작함. META(osm_raw.json)로 그리는 노선과 같은 것은 kr-rail-map 쪽을 건너뛴다.
META_DUP={'sinansan-line','seoul-subway-line-9-phase4','wolgot-pangyo-line','indeogwon-dongtan-line','shinbundang-line-homaesil',
 'daejang-hongdae-line','seoul-subway-line-7-cheongna','dobongsan-okjeong-line','okjeong-pocheon-line'}
out=[];IDS=[]
def add(name,status,color,ls,info,src_note,approx=False,k='m',lid=None):
    IDS.append(lid)
    eps=25 if k=='m' else 60
    ls=[[[round(c[0],4),round(c[1],4)] for c in dp(l,eps)] for l in ls if len(l)>1]
    out.append({'n':name,'s':status,'c':color,'i':info,'src':src_note,'ap':approx,'k':k,'l':ls})
for f in src['features']:
    p=f['properties']; ls=lines_of(f['geometry'])
    if not inbox(ls): continue
    st=p['status']; cat=p['category']; pid=p['id']
    if pid in OPEN_SKIP or p['name_ko'] in ('군산항선','옥서삼각선','장항화물선','포스코 포항제철소선'): continue
    if st!='open' and pid in META_DUP: continue  # 아래 META(osm_raw.json)로 그리는 노선 — 중복 방지
    k={'metro':'m','urban':'m','ktx':'ktx','conventional':'rail'}.get(cat,'rail')
    if st=='open':
        add(p['name_ko'],'open',p.get('color') or '#888',ls,'운행 중','OSM',False,k,pid)
    else:
        approx=p.get('coord_source')=='own'
        s='construction' if st=='construction' else 'planned'
        info=(p.get('plan_stage') or '')+' · 개통: '+(p.get('opened') or '-')
        add(p['name_ko'],s,p.get('color') or '#888',ls,info,p.get('plan_url',''),approx,k,pid)
osm=json.load(open('osm_raw.json'))
META={
 '신안산선':('construction','#1E9E8F','공사 중 · 개통: 2028~2029년으로 연기(광명 붕괴사고 후 공기 연장 검토)'),
 '월곶판교선':('construction','#003DA5','공사 중 · 개통: 2029년 말 목표'),
 '동탄인덕원선':('construction','#3A7BD5','공사 중 · 개통: 2029년 목표 (2026.7 공정률 19.9%)'),
 '9호선 4단계':('construction','#BDB092','공사 중 · 개통: 2028년 예정'),
 '서울 지하철 7호선':('construction','#747F00','7호선 청라 연장 · 공사 중 · 개통: 2031년 상반기 전망(당초 2027년, 경기일보 2026-07-02)'),
 '서울 지하철 7호선 도봉산옥정선':('construction','#747F00','7호선 도봉산~옥정 · 공사 중 · 개통: 2027년 말 (2026.1 전 구간 관통)'),
 '옥정포천선':('construction','#747F00','7호선 옥정~포천 · 공사 중(2025.3 착공) · 개통: 2030년 목표'),
 '신분당선 광교-호매실':('construction','#D4003B','공사 중 · 개통: 2029년 12월 목표'),
 '대장홍대선':('construction','#8C6D3F','공사 중(2026.3 공정률 6%) · 개통: 2031년 목표'),
 '3호선 하남연장':('planned','#EF7C1C','송파하남선 · 기본계획 승인(2025.7), 시공사 선정 중 · 2027년 착공·2032년 개통 목표'),
 '강동하남남양주선':('planned','#BDB092','9호선 연장 · 기본계획 승인(2025.7) · 2027년 착공 목표'),
 '신분당선 용산-신사 연장':('planned','#D4003B','신분당선 2단계 · 실시설계 중 · 2027년 상반기 착공 목표'),
}
# 구간 선형 덮어쓰기: OSM 선이 다른 자료와 크게 다른 구간. (이름: [(바꿀 범위 lon0,lon1,lat0,lat1), 새 점들(선 방향 순서), 설명 덧붙임])
# 동탄인덕원선 능동~나노시티: OSM 선은 SK뷰파크2차 서쪽(참누리에듀파크)으로 지나지만 지도앱 노선도는 단지 동쪽 도로를 따름.
#   공식 선형 좌표 미공개라 지도앱 노선을 따라 그린 개략선(2026-12-07, 사용자 확인). 역 위치(능동 444-4, 반월동 944-7)는 그대로.
SEG_FIX={
 '동탄인덕원선':[((127.049,127.0600,37.2112,37.2245),
   [[127.0557,37.2117],[127.0527,37.2121],[127.0522,37.2129],[127.0523,37.2138],[127.0529,37.2146],[127.0539,37.2155],
    [127.0548,37.2166],[127.0556,37.2177],[127.0562,37.2189],[127.0566,37.22],[127.0569,37.2211],[127.0569,37.2222],
    [127.0572,37.2233],[127.0587,37.224]],
   ' · 능동~나노시티 구간 선형은 개략(SK뷰파크2차 동쪽 도로)')],
}
def seg_fix(n,ls,info):
    for (x0,x1,y0,y1),pts,note in SEG_FIX.get(n,[]):
        new=[]
        for l in ls:
            idx=[i for i,p in enumerate(l) if x0<p[0]<x1 and y0<p[1]<y1]
            if idx and idx==list(range(idx[0],idx[-1]+1)):
                seg=pts if (l[idx[0]-1][1] if idx[0] else l[0][1])<(l[idx[-1]+1][1] if idx[-1]+1<len(l) else l[-1][1]) else pts[::-1]
                l=l[:idx[0]]+seg+l[idx[-1]+1:]; info+=note
            new.append(l)
        ls=new
    return ls,info
for n,(s,c,info) in META.items():
    v=osm[n]
    fixed,info=seg_fix(n,v['l'],info)
    v={**v,'l':fixed}
    nm={'서울 지하철 7호선':'7호선 청라 연장','서울 지하철 7호선 도봉산옥정선':'7호선 도봉산옥정선','3호선 하남연장':'3호선 하남연장(송파하남선)'}.get(n,n)
    add(nm,s,c,v['l'],info,'OSM')
json.dump(out,open('data/rail.json','w'),ensure_ascii=False,separators=(',',':'))
import collections
print(collections.Counter(o['s'] for o in out)); print(len(open('data/rail.json').read()))
for o in out:
    if o['s']!='open': print(o['s'],o['n'],o['ap'],o['i'][:60])

# stations
st=json.load(open('kr-rail-map/data/stations.geojson'))
idx={l:i for i,l in enumerate(IDS) if l}
S=[]
for f in st['features']:
    p=f['properties'];ii=sorted({idx[l] for l in (p.get('lines') or [p.get('line_id')]) if l in idx})
    if not ii: continue
    x,y=f['geometry']['coordinates'][:2]
    S.append([p['name_ko'],round(x,4),round(y,4),out[ii[0]]['k'],ii])
json.dump(S,open('data/stations.json','w'),ensure_ascii=False,separators=(',',':'))
print('stations',len(S))
