from playwright.sync_api import sync_playwright
from pathlib import Path
from urllib.parse import urlparse
from datetime import datetime, timedelta, timezone
from base64 import b64decode, b64encode

web = Path('source/web').resolve()
out = Path('output')
out.mkdir()
now = datetime(2026,12,27,10,30,tzinfo=timezone(timedelta(hours=3)))
ts = int(now.timestamp())
dest = ['القرص المحلي','الأرشيف']
locations = [dict(storage_id=i+1, storage_name=n, status='ok') for i,n in enumerate(dest)]
daily = [dict(day=(now-timedelta(days=13-i)).date().isoformat(), success=n,failed=0,bytes=n*912301123) for i,n in enumerate([5,6,4,7,6,8,7,9,8,6,7,10,9,8])]
jobs, runs, plans = [], [], []
for i,(name,db) in enumerate([('نسخة المبيعات','Sales'),('حسابات الفرع','Accounts'),('نسخة المستودع','Inventory'),('بيانات العملاء','Clients'),('شؤون الموظفين','HR'),('أرشيف الفواتير','Invoices')]):
    at=ts-1800-3600*i
    sid=i+1
    server=['المركز الرئيسي','فرع عدن','فرع صنعاء'][i%3]
    run=dict(id=258-i,job_id=sid,job_name=name,server_name=server,method='mssql_native',status='success',type='full',trigger='schedule',started_at=at,finished_at=at+31+i*13, size_bytes=267612118+i*83780124,locations=locations,verify_status='ok',drill_status='passed')
    runs.append(run)
    coverage=[dict(name=db,backup_id=run['id'],backup_at=at,good_id=run['id'],good_at=at,verification='ok',tested_current=True,drill_id=95-i,drill_at=at+600)]
    jobs.append(dict(id=sid,name=name,enabled=True,method=run['method'],server_name=server,server_id=i%3+1,retention={'keep_last':14},targets=locations,schedule='0 '+str(10-i)+' * * *',options={},compression='zip',last_at=at,last_success_at=at,last_status='success',next_at=at+86400,next_type='full',coverage=coverage))
    if i<2:
        plans.append(dict(drill=dict(id=sid,job_id=sid,enabled=True,schedule='@daily',name='اختبار '+db,target_server_name='خادم الاختبار'),same_server=False,next_at=at+87000))
stats=dict(backups=84,stored_bytes=39037851128,success_24h=8,failed_24h=0,servers=3,storages=2,jobs=6,jobs_enabled=6,last_success_at=ts-1800)
data={
 '/auth/status':dict(authenticated=True,version='2.7.0',platform='windows',user=dict(role='admin',username='مدير النظام',id=1)),
 '/activity':[], '/update':{},'/drills':plans,'/settings':dict(timezone='Asia/Aden'),
 '/storages':[dict(id=i+1,name=n,type='local') for i,n in enumerate(dest)],
 '/dashboard':dict(stats=stats,tasks=[],warnings=[],jobs=jobs,daily=daily,recent=runs,capacity=[]),
 '/jobs':[dict(job=j,last_run=r,next_run=dict(at=j['next_at'],type='full')) for j,r in zip(jobs,runs)],
 '/runs':dict(items=runs,total=len(runs)), '/restores':dict(items=[],total=6)
}
def format_dates(item):
    if isinstance(item, dict):
        for key,value in item.items():
            if (key.endswith('_at') or key=='at') and isinstance(value,int) and value>1000000000 and item is not stats:
                item[key]=datetime.fromtimestamp(value,timezone.utc).isoformat()
            else:
                format_dates(value)
    elif isinstance(item, list):
        for value in item: format_dates(value)
format_dates(data)
def route(r):
    u=urlparse(r.request.url)
    if u.hostname!='localhost': return r.abort()
    if u.path.startswith('/api/'): return r.fulfill(json=data.get(u.path[4:],[]))
    f=(web/(u.path[1:] or 'index.html')).resolve()
    if f.is_relative_to(web) and f.is_file(): return r.fulfill(path=f)
    r.fulfill(status=404)
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome')
    converter=b.new_page()
    for mode in ['light','dark']:
        page=b.new_page(viewport=dict(width=1440,height=920), timezone_id='Asia/Aden',locale='ar-YE',reduced_motion='reduce')
        errors=[]
        page.on('pageerror',lambda er:errors.append(str(er)))
        page.route('**/*',route)
        page.clock.set_fixed_time(now)
        page.add_init_script("localStorage.setItem('dumpcat-theme','"+mode+"')")
        for target in ['dashboard','jobs','runs','recovery']:
            page.goto('http://localhost/?lang=ar&page='+target+'#/'+target,wait_until='networkidle')
            page.evaluate("document.fonts.ready")
            page.wait_for_timeout(450)
            body=page.locator('#content').inner_text()
            print(target,mode,body[:220],errors)
            if target in ['dashboard','jobs','runs']: assert ('2026-12-28' if target=='jobs' else '2026-12-27') in body,body[:550]
            if target=='runs':
                assert 'مجدول' in body and 'SQL Server' in body
                page.select_option('#f-method','mssql_native')
                page.wait_for_timeout(220)
            if target=='jobs': assert 'الاحتفاظ بآخر' in body
            assert len(body)>130 and 'undefined' not in body and 'NaN' not in body and not errors
            assert page.evaluate('document.documentElement.dir')=='rtl'
            shot=page.screenshot(animations='disabled')
            encoded=converter.evaluate("""async src=>{let img=new Image();img.src='data:image/png;base64,'+src; await img.decode();let c=document.createElement('canvas');c.width=img.width;c.height=img.height;c.getContext('2d').drawImage(img,0,0);return c.toDataURL('image/webp',0.95).split(',')[1]}""",b64encode(shot).decode())
            name=('restores' if target=='recovery' else target)+('-dark' if mode=='dark' else '')+'.webp'
            (out/name).write_bytes(b64decode(encoded))
        page.close()
    b.close()
