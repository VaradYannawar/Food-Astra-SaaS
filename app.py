from flask import Flask, request, abort, send_file, jsonify
from itsdangerous import URLSafeSerializer, BadData
import os, secrets, time, threading, re, qrcode, base64
from qrcode.image.svg import SvgPathFillImage
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=4096
signer=URLSafeSerializer(os.environ['DEMO_SECRET'],salt='table-demo')
rooms={}
prices=[99, 89, 169, 129, 99, 79, 129, 109, 199, 99, 119, 89, 149, 119, 229, 169, 129, 109, 119, 139, 249, 109, 89, 99, 139, 119, 199, 149, 139, 69]
def fresh():
    orders=[]
    for j,(a,b) in enumerate([(0,1),(2,5),(3,4),(1,5),(0,4),(3,5),(2,0),(1,4)]):
        orders.append(dict(id=4082-j,t=[1,3,6,2,8,9,4,7][j],c=[int(i in (a,b)) for i in range(30)],s=3,paid=True,upi=j%2==0,time=int(time.time()*1000)-60000*(14+j*12),who='sample',student=False,tip=0,note='',amount=prices[a]+prices[b]))
    orders[0].update(rating=5,comment='Loved the chilli dip!')
    return dict(orders=orders,sold=[],games={},calls=[],prices=prices.copy(),epoch=int(time.time()*1000))
lock=threading.Lock()
def require(test):
    if not test: raise ValueError
def update(data,a):
    orders=data['orders']
    op=a['op']
    who=a['who']
    require(type(who)==str and who.isalnum() and len(who)<30)
    if op=='restart':
        data.update(fresh())
        return
    if op=='price':
        require(type(a['i'])==int and 0<=a['i']<30 and type(a['value'])==int and 1<=a['value']<=9999)
        data['prices'][a['i']]=a['value']
        return
    if op in ('move','reset'):
        k=a['key']
        require(k in [str(i)+s for i in range(1,11) for s in ('grid','fries')])
        games=data['games']
        if op=='reset':
            games.pop(k,None)
            return
        g=games.setdefault(k,dict(players=[],moves=[]))
        p,m=g['players'],g['moves']
        i=a['i']
        require(type(i)==int and len(m)==a['turn'])
        turn=len(m)%2
        require((who in p and p[turn:turn+1]==[who]) or (who not in p and len(p)==turn))
        if k.endswith('grid'):
            require(0<=i<9 and i not in m)
            for r in [m[::2],m[1::2]]:
                require(not any(set(map(int,line))<=set(r) for line in ['012','345','678','036','147','258','048','246']))
        else: require(1<=i<=3 and sum(m)+i<=13)
        if who not in p:p.append(who)
        m.append(i)
    elif op=='new':
        c,t,n,p=a['c'],a['t'],a['note'],a['paid']
        require(type(c)==list and len(c)==30 and a["prices"]==data["prices"] and any(c) and all(type(v)==int and 0<=v<=20 for v in c))
        require(not any(c[i] for i in data['sold']))
        require(type(t)==int and 1<=t<=10 and type(n)==str and len(n)<=80 and type(p)==bool)
        require(type(a['tip'])==int and type(a['student'])==bool and a['tip'] in [0,10,20,50])
        i=orders[0]['id']+1 if orders else 101
        subtotal=sum(v*price for v,price in zip(c,data['prices']))
        amount=subtotal-((subtotal+5)//10 if a['student'] else 0)+a['tip']
        require(len(orders)<150)
        orders.insert(0,dict(id=i,amount=amount,c=c,t=t,note=n,paid=p,upi=p,s=0,time=int(time.time()*1000),who=who,student=a['student'],tip=a['tip']))
    elif op in ('stock','call'):
        i=a['i']
        require(type(i)==int and (0<=i<30 if op=='stock' else 1<=i<=10))
        items=data['sold' if op=='stock' else 'calls']
        items.remove(i) if i in items else items.append(i)
    else:
        o=next(x for x in orders if x['id']==a['id'])
        if op=='paid':o['paid']=True
        elif op=='rate':
            require(o['who']==who and o['s']==3 and type(a['comment'])==str and len(a['comment'])<=120 and a['rating'] in range(1,6))
            o.update(comment=a['comment'],rating=a['rating'])
        elif op=='extra' and o['s']==1:o['end']+=120000
        elif op=='step' and o['s']==a['s'] and o['s']<3:
            if not o['s']:
                require(type(a['min'])==int and 1<=a['min']<=30)
                o['end']=int(time.time()*1000)+a['min']*60000
            o['s']+=1
        else: raise ValueError

@app.after_request
def headers(r):
    r.headers['Cache-Control']='no-store'
    r.headers['Referrer-Policy']='no-referrer'
    r.headers['X-Frame-Options']='DENY'
    r.headers['X-Content-Type-Options']='nosniff'
    r.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
    return r

@app.get('/health')
def health():return 'ok'

@app.get('/')
@app.get('/demo')
def home():return send_file('index.html')

@app.post('/session')
def create():
    with lock:
        now=time.time()
        for k in list(rooms):
            if now-rooms[k]['last']>7200: del rooms[k]
        if len(rooms)>=100:abort(429)
        key=secrets.token_urlsafe(24)
        rooms[key]=dict(last=now,state=fresh(),rid=secrets.token_hex(16))
        return jsonify(key=key)

def access():
    key=request.headers.get('Authorization','').removeprefix('Bearer ')
    if key in rooms:return rooms[key],0
    try:
        rid,t=signer.loads(key)
        for room in rooms.values():
            if room['rid']==rid:return room,t
    except (BadData,ValueError,TypeError):pass
    abort(410)

@app.get('/cards')
def cards():
    with lock:
        room,t=access()
        if t:abort(403)
        rid=room['rid']
    base=os.getenv('RENDER_EXTERNAL_URL') or request.host_url.rstrip('/')
    result=[]
    for i in range(1,11):
        url=f'{base}/demo?table={i}#'+signer.dumps([rid,i])
        img=qrcode.make(url,image_factory=SvgPathFillImage,box_size=5)
        result.append(dict(url=url,qr=base64.b64encode(img.to_string()).decode()))
    return jsonify(result)

@app.route('/orders',methods=['GET','POST'])
def orders():
    with lock:
        room,t=access()
        d=room['state']
        room['last']=time.time()
        who=request.headers.get('X-Guest','')
        if not re.fullmatch('[a-f0-9]{24}',who):abort(400)
        if request.method=='POST':
            a=request.get_json()
            if not isinstance(a,dict):abort(400)
            a['who']=who
            op=a.get('op')
            if t:
                allowed=(op=='new' and a.get('t')==t or
                    op=='call' and a.get('i')==t and t not in d['calls'] or
                    op in ('reset','move') and a.get('key') in (str(t)+'grid',str(t)+'fries') or
                    op=='rate' and any(x['id']==a.get('id') and x['t']==t and x['who']==who for x in d['orders']))
                if not allowed:abort(403)
            try:update(d,a)
            except (ValueError,TypeError,KeyError,StopIteration,IndexError):abort(400)
            if op=='restart':room['rid']=secrets.token_hex(16)
        view=dict(d,now=int(time.time()*1000))
        if t:
            view.update(orders=[o for o in d['orders'] if o['t']==t and o['who']==who],
                calls=[i for i in d['calls'] if i==t],
                games={k:v for k,v in d['games'].items() if k in (str(t)+'grid',str(t)+'fries')})
        view["games"]={k:dict(v,players=[p if p==who else "other" for p in v["players"]]) for k,v in view["games"].items()}
        return jsonify(view)
