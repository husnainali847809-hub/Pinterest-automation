import os,re,json,base64,hashlib,argparse,textwrap,html,time
from datetime import datetime,timezone
from io import BytesIO
import requests
from PIL import Image,ImageDraw,ImageFont

API="https://api.github.com"
SITES={
"smarttools":{"repo":"husnainali847809-hub/Smart-Tools-Hub","base":"https://husnainali847809-hub.github.io/Smart-Tools-Hub","name":"SmartTools Hub","accent":"#6658e8","topics":["How to calculate percentages step by step","How to use a word counter for clearer writing","A practical guide to converting common units","How to format JSON and make data easier to read","Simple ways to create stronger passwords","How to calculate age accurately","When to use a QR code generator","How a character counter helps with social media limits","A beginner-friendly guide to temperature conversion","How to convert colors between HEX and RGB"]},
"templivox":{"repo":"husnainali847809-hub/TemplivoX","base":"https://husnainali847809-hub.github.io/TemplivoX","name":"TemplivoX","accent":"#315b43","topics":["How to build a realistic weekly study plan","How to use a monthly budget planner","A simple daily planner routine for busy weeks","How to track expenses with a spreadsheet","How to prepare for exams with a revision planner","How to use a habit tracker consistently","What to include in a professional invoice template","How to plan a project with a simple checklist","How to use a meal planner to organize a week","How to choose between PDF, Word and Excel templates"]}}
def reqenv(k):
 # Accept the shorter CONTENT_TOKEN name as an alias for the GitHub
 # content-writing token, while keeping the original name compatible.
 aliases={"GITHUB_CONTENT_TOKEN":["CONTENT_TOKEN"]}
 names=[k]+aliases.get(k,[])
 for name in names:
  v=os.getenv(name,"").strip()
  if v:return v
 if k=="GITHUB_CONTENT_TOKEN":
  raise RuntimeError("Missing Actions secret: add GITHUB_CONTENT_TOKEN or CONTENT_TOKEN")
 raise RuntimeError("Missing Actions secret: "+k)
def esc(x):return html.escape(str(x or ""),quote=True)
def slugify(x):return re.sub(r"[^a-z0-9]+","-",x.lower()).strip("-")[:65]
def gemini_models(api_key):
 url="https://generativelanguage.googleapis.com/v1beta/models"
 found=[]
 token=None
 try:
  for _ in range(5):
   params={"key":api_key,"pageSize":100}
   if token:params["pageToken"]=token
   r=requests.get(url,params=params,timeout=30)
   r.raise_for_status()
   data=r.json()
   for item in data.get("models",[]):
    name=item.get("name","").replace("models/","")
    methods=item.get("supportedGenerationMethods",[])
    if name and "generateContent" in methods:found.append(name)
   token=data.get("nextPageToken")
   if not token:break
 except requests.RequestException as e:
  print("Gemini model discovery unavailable; using safe fallback list:",str(e)[:300])
 return list(dict.fromkeys(found))
def article(site,topic,old):
 api_key=reqenv("GEMINI_API_KEY")
 preferred=os.getenv("GEMINI_MODEL","gemini-3.8-flash").strip()
 prompt=f"""Write an original evergreen 650-850 word article for {site['name']}. Topic: {topic}.
Use clear natural English for beginners, practical examples, intro, 4-5 sections, bullets and concise conclusion.
Be accurate. Do not invent statistics, studies, quotes or unsupported features. No medical, legal or financial advice.
No copied text, external links or keyword stuffing. Return ONLY JSON:
{{"title":"45-65 character title","description":"140-160 character meta description","excerpt":"1-2 sentence summary","tags":["tag1","tag2","tag3","tag4"],"sections":[{{"heading":"Heading","paragraphs":["paragraph"],"bullets":["point"]}}],"conclusion":"short conclusion"}}
Avoid repeating recent titles: {json.dumps(old[-40:])}"""
 available=gemini_models(api_key)
 fallback=["gemini-3.8-flash","gemini-3.5-flash-lite","gemini-3.5-flash","gemini-3.1-flash-lite","gemini-3.1-pro-preview"]
 if available:
  ordered=[preferred]+[m for m in fallback if m in available]+[m for m in available if m not in fallback and m!=preferred]
 else:
  ordered=list(dict.fromkeys([preferred]+fallback))
 errors=[]
 for model in ordered:
  u=f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
  for attempt in range(3):
   try:
    r=requests.post(u,params={"key":api_key},json={"contents":[{"parts":[{"text":prompt}]}],"generationConfig":{"responseMimeType":"application/json"}},timeout=120)
    if r.status_code in (404,429,500,502,503,504):
     msg=f"{model}: HTTP {r.status_code} {r.text[:500]}"
     errors.append(msg)
     if r.status_code==429 or r.status_code>=500:
      time.sleep(2**attempt)
      continue
     break
    r.raise_for_status()
    payload=r.json()
    text=payload["candidates"][0]["content"]["parts"][0]["text"]
    a=json.loads(text)
    if not all(a.get(k) for k in ("title","description","excerpt","sections","conclusion")) or len(a["sections"])<3:
     raise ValueError("Model returned incomplete article JSON")
    print("Article generated successfully with Gemini model:",model)
    return a
   except (requests.RequestException,KeyError,IndexError,ValueError,json.JSONDecodeError) as e:
    errors.append(f"{model}: {str(e)[:500]}")
    if isinstance(e,requests.RequestException) and getattr(e.response,"status_code",0) in (400,401,403):
     raise RuntimeError("Gemini request rejected. Check GEMINI_API_KEY, API access and request settings. "+str(e)[:1000]) from e
    if attempt<2:time.sleep(2**attempt)
    else:break
 raise RuntimeError("All available Gemini models failed. Tried: "+", ".join(ordered)+". Last errors: "+" | ".join(errors[-8:]))

def graphic(site,a):
 im=Image.new("RGB",(1000,1500),"#111827");d=ImageDraw.Draw(im);ac=site["accent"]
 d.rectangle((0,0,1000,25),fill=ac);d.ellipse((650,-150,1250,450),fill=ac);d.ellipse((-250,1050,400,1650),fill="#263448");d.rounded_rectangle((55,65,945,1435),radius=40,outline="#ffffff55",width=3)
 try:b=ImageFont.truetype("DejaVuSans-Bold.ttf",68);n=ImageFont.truetype("DejaVuSans.ttf",32);s=ImageFont.truetype("DejaVuSans-Bold.ttf",25)
 except OSError:b=n=s=ImageFont.load_default()
 d.text((105,125),site["name"].upper(),font=s,fill="white");d.rounded_rectangle((105,205,330,218),radius=6,fill=ac)
 lines=[];line=""
 for w in a["title"].split():
  t=(line+" "+w).strip()
  if d.textbbox((0,0),t,font=b)[2]>770 and line:lines.append(line);line=w
  else:line=t
 if line:lines.append(line)
 y=300
 for x in lines[:6]:d.text((105,y),x,font=b,fill="white");y+=90
 y+=45
 for x in textwrap.wrap(a["excerpt"],44)[:6]:d.text((108,y),x,font=n,fill="#d5dce5");y+=52
 d.rounded_rectangle((105,1135,895,1255),radius=20,fill=ac);d.text((145,1175),"READ THE FULL GUIDE",font=s,fill="white")
 d.text((105,1320),site["base"].replace("https://",""),font=s,fill="#c5ced9")
 out=BytesIO();im.save(out,format="JPEG",quality=91,optimize=True);return out.getvalue()
class GH:
 def __init__(self):
  self.s=requests.Session();self.s.headers.update({"Authorization":"Bearer "+reqenv("GITHUB_CONTENT_TOKEN"),"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
 def get(self,repo,path):
  r=self.s.get(f"{API}/repos/{repo}/contents/{path}",params={"ref":"main"},timeout=45)
  if r.status_code==404:return None,None
  r.raise_for_status();j=r.json()
  return (base64.b64decode(j["content"]).decode() if j.get("encoding")=="base64" else None),j["sha"]
 def put(self,repo,path,data,msg,binary=False):
  _,sha=self.get(repo,path);raw=data if binary else data.encode()
  p={"message":msg,"content":base64.b64encode(raw).decode(),"branch":"main"}
  if sha:p["sha"]=sha
  r=self.s.put(f"{API}/repos/{repo}/contents/{path}",json=p,timeout=90);r.raise_for_status()
def render(site,a,slug,date):
 url=f"{site['base']}/blog/{slug}.html";parts=""
 for sec in a["sections"]:
  parts+=f"<section><h2>{esc(sec['heading'])}</h2>"+"".join(f"<p>{esc(p)}</p>" for p in sec.get("paragraphs",[]))
  if sec.get("bullets"):parts+="<ul>"+"".join(f"<li>{esc(x)}</li>" for x in sec["bullets"])+"</ul>"
  parts+="</section>"
 schema=json.dumps({"@context":"https://schema.org","@type":"Article","headline":a["title"],"description":a["description"],"datePublished":date,"mainEntityOfPage":url})
 return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(a['title'])} | {esc(site['name'])}</title><meta name="description" content="{esc(a['description'])}"><meta name="robots" content="index,follow,max-image-preview:large"><link rel="canonical" href="{url}"><meta property="og:type" content="article"><meta property="og:site_name" content="{esc(site['name'])}"><meta property="og:title" content="{esc(a['title'])}"><meta property="og:description" content="{esc(a['description'])}"><meta property="og:url" content="{url}"><meta property="og:image" content="{site['base']}/assets/social/{slug}.jpg"><meta name="twitter:card" content="summary_large_image"><script type="application/ld+json">{schema}</script><style>*{{box-sizing:border-box}}body{{margin:0;background:#f5f6f7;color:#20252b;font:17px/1.8 system-ui,Arial}}header{{background:#17202b;padding:20px 5%}}header a{{color:white;text-decoration:none;font-weight:800;font-size:22px}}main{{max-width:850px;margin:40px auto;padding:0 20px}}article{{background:white;border:1px solid #e5e8ec;border-radius:18px;padding:clamp(22px,5vw,54px)}}h1{{font-size:clamp(32px,5vw,48px);line-height:1.15}}h2{{font-size:25px;margin-top:34px}}.intro{{font-size:19px;color:#5d6873}}.cta{{background:{site['accent']};color:white;padding:22px;border-radius:14px;margin-top:35px}}.cta a{{background:white;color:{site['accent']};padding:9px 14px;border-radius:8px;text-decoration:none;font-weight:bold}}footer{{text-align:center;color:#78818a;padding:28px}}</style></head><body><header><a href="{site['base']}/">{esc(site['name'])}</a></header><main><article><h1>{esc(a['title'])}</h1><p class="intro">{esc(a['excerpt'])}</p><p><small>Published {date} · {esc(site['name'])}</small></p>{parts}<h2>Final thoughts</h2><p>{esc(a['conclusion'])}</p><div class="cta"><strong>{esc(site['name'])}</strong><p>Explore more helpful resources on our website.</p><a href="{site['base']}/">Visit website</a></div></article></main><footer>© {datetime.now(timezone.utc).year} {esc(site['name'])}</footer></body></html>"""
def publish_site(gh,site,a,slug,date,img):
 repo=site["repo"];path=f"blog/{slug}.html";gh.put(repo,path,render(site,a,slug,date),"Publish article: "+a["title"])
 imgpath=f"assets/social/{slug}.jpg";gh.put(repo,imgpath,img,"Add Pinterest graphic",True)
 old,_=gh.get(repo,"blog/index.html");matches=re.findall(r"<article>.*?</article>",old or "",re.S)
 card=f'<article><h2><a href="{slug}.html">{esc(a["title"])}</a></h2><p>{esc(a["excerpt"])}</p><a href="{slug}.html">Read article</a></article>'
 cards=card+"".join(x for x in matches if slug not in x)
 idx=f'<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Blog | {esc(site["name"])}</title></head><body style="font:17px/1.7 system-ui;max-width:850px;margin:40px auto;padding:20px"><h1>{esc(site["name"])} Guides</h1>{cards}</body></html>'
 gh.put(repo,"blog/index.html",idx,"Update blog index")
 sm,_=gh.get(repo,"sitemap.xml")
 if sm:
  for sitemap_url in (f"{site['base']}/blog/",f"{site['base']}/{path}"):
   if sitemap_url not in sm:
    sm=sm.replace("</urlset>",f"<url><loc>{sitemap_url}</loc><lastmod>{date}</lastmod></url></urlset>")
  gh.put(repo,"sitemap.xml",sm,"Update sitemap")
 return f"{site['base']}/{path}",f"https://raw.githubusercontent.com/{repo}/main/{imgpath}"
class DevTo:
 def __init__(self):
  key=reqenv("DEVTO_API_KEY")
  self.s=requests.Session()
  self.s.headers.update({"api-key":key,"Accept":"application/vnd.forem.api-v1+json","Content-Type":"application/json"})
  r=self.s.get("https://dev.to/api/users/me",timeout=45);r.raise_for_status()
  print("DEV.to account verified:",r.json().get("username","authenticated"))
 def publish(self,site,a,url,img):
  tags=[]
  for t in a.get("tags",[]):
   tag=re.sub(r"[^a-z0-9]","",str(t).lower())[:20]
   if tag and tag not in tags: tags.append(tag)
  sections=[]
  for sec in a.get("sections",[]):
   sections.append("## "+str(sec.get("heading","")).strip())
   sections.extend(str(p) for p in sec.get("paragraphs",[]))
   if sec.get("bullets"): sections.extend("- "+str(x) for x in sec["bullets"])
  body="\n\n".join([a["excerpt"],*sections,"## Final thoughts",a["conclusion"],"---","Explore more helpful resources at ["+site["name"]+"]("+site["base"]+")."])
  payload={"article":{"title":a["title"][:120],"body_markdown":body,"published":True,"tags":",".join(tags[:4]),"description":a["description"][:160],"canonical_url":url,"main_image":img}}
  r=self.s.post("https://dev.to/api/articles",json=payload,timeout=90)
  if r.status_code not in (200,201): raise RuntimeError("DEV.to publishing failed ("+str(r.status_code)+"): "+r.text[:1200])
  data=r.json()
  if not data.get("url"): raise RuntimeError("DEV.to returned no article URL: "+str(data)[:1000])
  return data

class Pinterest:
 def __init__(self):
  self.token=os.getenv("PINTEREST_ACCESS_TOKEN","").strip()
  self.board=os.getenv("PINTEREST_BOARD_ID","").strip()
  self.enabled=bool(self.token and self.board)
  self.s=requests.Session()
  if self.enabled:
   self.s.headers.update({"Authorization":"Bearer "+self.token,"Content-Type":"application/json"})
 def publish(self,site,a,url,image_url):
  if not self.enabled:
   print("PINTEREST SKIPPED: add PINTEREST_ACCESS_TOKEN and PINTEREST_BOARD_ID Actions secrets to enable.")
   return None
  payload={"board_id":self.board,"title":a["title"][:100],"description":(a["excerpt"]+" Read the full guide on "+site["name"]+".")[:800],"link":url,"alt_text":a["title"][:500],"media_source":{"source_type":"image_url","url":image_url}}
  r=self.s.post("https://api.pinterest.com/v5/pins",json=payload,timeout=90)
  if r.status_code not in (200,201):
   raise RuntimeError("Pinterest pin creation failed ("+str(r.status_code)+"): "+r.text[:1200])
  data=r.json()
  print("PUBLISHED PINTEREST PIN:",data.get("id","created"))
  return data

def main():
 ap=argparse.ArgumentParser();ap.add_argument("--cron",default=os.getenv("SCHEDULE_CRON",""));ap.add_argument("--site",default=os.getenv("MANUAL_SITE",""));ap.add_argument("--dry-run",action="store_true");args=ap.parse_args()
 schedule={"0 3 * * *":("smarttools","08:00 PKT"),"0 7 * * *":("templivox","12:00 PKT"),"0 11 * * *":("smarttools","16:00 PKT"),"0 15 * * *":("templivox","20:00 PKT")}
 key,slot=(args.site,"manual") if args.site else schedule.get(args.cron,(None,None))
 if key not in SITES:raise ValueError("Choose a valid website or schedule slot")
 site=SITES[key];date=datetime.now(timezone.utc).date().isoformat()
 state=json.load(open("seen.json")) if os.path.exists("seen.json") else {"titles":[],"published_slots":[]}
 slotkey=f"{date}:{slot}:{key}"
 if slotkey in state.get("published_slots",[]):print("Already published for this slot.");return
 topic=site["topics"][(len(state.get("titles",[]))//2)%len(site["topics"])]
 a=article(site,topic,state.get("titles",[]));suffix=hashlib.sha1((date+key+a["title"]).encode()).hexdigest()[:5];slug=f"{date}-{slugify(a['title'])}-{suffix}";img=graphic(site,a)
 if args.dry_run:print("DRY RUN: "+json.dumps({"site":site["name"],"topic":topic,"title":a["title"],"slug":slug},indent=2));return
 dt=DevTo();gh=GH();url,image_url=publish_site(gh,site,a,slug,date,img);result=dt.publish(site,a,url,image_url);Pinterest().publish(site,a,url,image_url)
 state.setdefault("titles",[]).append(a["title"]);state["titles"]=state["titles"][-200:]
 state.setdefault("published_slots",[]).append(slotkey);state["published_slots"]=state["published_slots"][-120:]
 json.dump(state,open("seen.json","w"),ensure_ascii=False,indent=2)
 print("PUBLISHED WEBSITE ARTICLE:",url);print("PUBLISHED DEV.to ARTICLE:",result.get("url"));print("DEV.to ARTICLE ID:",result.get("id"))
if __name__=="__main__":main()
