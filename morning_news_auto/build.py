import datetime as dt, pathlib, re, json, html
from zoneinfo import ZoneInfo
from urllib.parse import urlencode
from email.utils import parsedate_to_datetime
import requests, feedparser
from jinja2 import Environment, FileSystemLoader, select_autoescape
root=pathlib.Path(__file__).parent; out=root/'docs'; out.mkdir(exist_ok=True)
now=dt.datetime.now(ZoneInfo('Asia/Seoul')); end=now.replace(hour=8,minute=0,second=0,microsecond=0); start=end-dt.timedelta(days=1)
categories=['경제','사회','연예','해외이슈','트렌드']
def curated(issue):
 data=json.loads((root/'daily.json').read_text(encoding='utf-8'))
 if data.get('issue')!=issue:raise SystemExit('오늘의 검증된 뉴스 미등록: 기존 발행본 유지')
 seen=set(); sections=[]
 for name in categories:
  section=next((s for s in data.get('sections',[]) if s.get('name')==name),{})
  items=[]
  for a in section.get('items',[]):
   title=re.sub(r'\W','',a.get('title','')); url=a.get('url','').split('?')[0]
   if not title or not url.startswith('https://') or not 80<=len(a.get('summary',''))<=100 or title in seen or url in seen:continue
   items.append(a);seen.update([title,url])
   if len(items)==3:break
  sections.append(dict(name=name,items=items))
 if not any(s['items'] for s in sections):raise SystemExit('검증된 뉴스 없음: 기존 발행본 유지')
 return sections,data.get('fx',{}),data.get('metrics',[])

def get(url,**kw):
 r=requests.get(url,timeout=20,headers={'User-Agent':'Mozilla/5.0'},**kw);r.raise_for_status();return r

def market():
 import yfinance as yf
 rows=[]
 for name,ticker,mult in [('코스피','^KS11',1)]:
  try:
   h=yf.Ticker(ticker).history(period='15d',interval='1d',auto_adjust=False); h=h[h.index.date<end.date()]['Close'].dropna(); a,b=map(float,h.iloc[-2:]);rows.append(dict(name=name,value=f'{b*mult:,.2f}',change=(b-a)*mult,percent=(b/a-1)*100,date=str(h.index[-1].date()),source='Yahoo Finance · 일봉 종가',url='https://finance.yahoo.com/quote/'+ticker+'/'))
  except Exception as e:print(name,e)
 return rows

def fans():
 cfg=json.loads((root/'fans.json').read_text()); result=[]
 for f in cfg:
  videos=[]; cid=f.get('channel_id','')
  if cid:
   try:
    e=feedparser.parse(get('https://www.youtube.com/feeds/videos.xml',params={'channel_id':cid}).content).entries[0]; vid=e.yt_videoid;videos=[dict(title=e.title,date=e.published[:10],url=e.link,thumb=f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg')]
   except Exception as e:print(e)
  if not videos and f.get('last_video'):
   videos=[dict(f['last_video'],cached=True)]
  schedule=sorted([s for s in f.get('schedule',[]) if s.get('end_date',s.get('date',''))[:10]>=str(end.date()) and s.get('url','').startswith('https://')],key=lambda s:s['date'])
  tickets=sorted([s for s in f.get('tickets',[]) if s.get('date','')[:10]>=str(end.date()-dt.timedelta(days=14)) and s.get('url','').startswith('https://')],key=lambda s:s['date'])
  result.append(dict(name=f['name'],tickets=tickets,schedule=schedule,videos=videos,channel_url='https://www.youtube.com/channel/'+cid if cid else '',official_links=f.get('official_links',[])))
 return result

def main():
 issue=str(end.date()); sections,fx,metrics=curated(issue)
 archive=sorted(set([p.stem for p in out.glob('????-??-??.html')]+[issue]),reverse=True)
 env=Environment(loader=FileSystemLoader(root),autoescape=select_autoescape(['html']));page=env.get_template('template.html').render(issue=issue,start=start.strftime('%m/%d %H:%M'),end=end.strftime('%m/%d %H:%M'),sections=sections,metrics=metrics or market(),fx=fx,fans=fans(),archive=archive)
 for name in [issue,'index']:(out/f'{name}.html').write_text(page,encoding='utf-8')
if __name__=='__main__':main()
