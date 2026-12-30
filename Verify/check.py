import json, re, sys, time, urllib.error, urllib.request, http.cookiejar, os
base='http://127.0.0.1:'+str(int(sys.argv[1]))
client=urllib.request.build_opener(urllib.request.ProxyHandler({}),urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
count=0
def ok(cond,title):
 global count
 if not cond:raise AssertionError(title)
 count+=1;print("PASS",title)
def page():
 global token
 html=client.open(base+'/',timeout=55).read().decode()
 token=re.search(r'name="csrf-token" content="([^"]+)"',html).group(1)
 return html
def req(path,data=None,status=200,csrf=True):
 h={'Accept':'application/json','Content-Type':'application/json'}
 if csrf:h['X-CSRF-Token']=token
 request=urllib.request.Request(base+path,data=None if data is None else json.dumps(data).encode(),headers=h)
 try:r=client.open(request,timeout=35)
 except urllib.error.HTTPError as ex:r=ex
 body=r.read().decode()
 if r.status!=status:raise AssertionError((path,r.status,status,body[:120]))
 return json.loads(body) if body.startswith(('{','[')) else body
html=page()
baseline=req('/data')
ok(len(baseline)>=4,"seed read")
start=time.monotonic()
for i in range(8):req('/data')
ok(time.monotonic()-start<8,"eight local reads below 8 s")
if '--baseline' in sys.argv:print("baseline read OK");sys.exit()
def post(code,qty,bad,status=200,version=0):
 return req('/lots/'+code+'/examine',dict(checked=qty,faults=bad,version=version),status)
ok('来料抽样' in html and 'Q-401' in html,'rendered table')
for row in baseline:ok(row['quota']==min(row['quantity'],max(5,(row['quantity']+19)//20)),'quota '+row['code'])
ok(req('/history')==[],'empty audit')
for qty,bad in [(49,0),(1001,0),(50,51),(50,-1),('50.0',1),(50,'x')]:post('Q-401',qty,bad,422)
post('Q-401',50,1,409,7);post('UNKNOWN',50,1,404)
ok(req('/data')==baseline and req('/history')==[],'invalid and stale writes inert')
ok(post('Q-401',50,1)['state']=='pass','exact two percent')
post('Q-401',50,2,409)
ok(post('Q-402',20,1)['state']=='hold','reject above limit')
ok(post('Q-403',4,0)['state']=='pass','tiny batch')
ok(len(req('/data?state=pass'))==2 and len(req('/data?code=Q-401'))==1,'filter regression')
ok([i['result'] for i in req('/history')]==['pass','hold','pass'],'audit exactly once')
ok('已放行' in page() and '隔离复查' in page(),'updated html')
print(count,'checks passed')