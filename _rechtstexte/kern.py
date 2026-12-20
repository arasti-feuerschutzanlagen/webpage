"""ARASTI Rechtstexte, Kern: Texte von eRecht24 holen, Dienste der Webseite erkennen, unsere Abschnitte einsetzen.
Wird vom Automatismus auf GitHub (auto.py) und vom Klick-Fenster auf dem Mac benutzt. Nur Python und curl, kein PHP.

Woher die Texte kommen, der erste passende Weg zaehlt:
  1. _rechtstexte/von_hand/datenschutz.html bzw. impressum.html (HTML-Code aus dem eRecht24 Projekt Manager)
  2. eRecht24 direkt: der Ordner abruf/ holt sie auf GitHub mit dem API-Schluessel (Paket von Flokani)
     Auf dem Mac stattdessen der letzte Stand, den der Automatismus auf GitHub abgelegt hat
  3. https://arasti.de, solange dort WordPress mit dem eRecht24-Plugin laeuft"""
import difflib,html,json,os,re,subprocess,urllib.parse as U
from pathlib import Path
T=Path(__file__).resolve().parent
SEITEN=['datenschutz','impressum'];QUELLE=os.environ.get('ARASTI_QUELLE','https://arasti.de/home/')
ART={'datenschutz':('DSGVO',5000),'impressum':('Umsatzsteuer',300)}
ONLINE='';DIREKT=T/'abruf/dist'
VON,BIS='<!--rechtstext-->','<!--/rechtstext-->'
class Stopp(Exception):pass

def lade(url,kopf=()):
    k='\n'.join('header = "%s"'%x for x in kopf)          # Schluessel nie in der Befehlszeile
    r=subprocess.run(['curl','-sSL','--fail','--retry','2','--max-time','40','-K','-',url],input=k.encode(),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if r.returncode:raise Stopp('Konnte nicht geladen werden: '+url+' ('+r.stderr.decode('utf8','replace').strip()[:200]+')')
    return r.stdout.decode('utf8')
def holen(n):
    muss,mind=ART[n];d=T/'von_hand'/(n+'.html');a=DIREKT/n/'index.html'
    if d.is_file() and d.read_text('utf8').strip():t,q=d.read_text('utf8'),'von Hand'
    elif a.is_file():
        m=re.search(r'<hr id="anfang"[^>]*>\s*<div[^>]*>(.*)</div>\s*<hr id="ende"',a.read_text('utf8'),re.S)
        if not m:raise Stopp('Die Antwort von eRecht24 sieht anders aus als erwartet.')
        t,q=m[1],'eRecht24 direkt'
    elif ONLINE:t,q=lade(ONLINE+n+'.html'),'eRecht24, zuletzt von GitHub abgeholt'
    else:
        t,q=lade(QUELLE+n+'/'),'arasti.de (eRecht24-Plugin)'
        if 'data-eigene' in t:raise Stopp('arasti.de ist schon die neue Seite. Bitte auf GitHub ERECHT24_API_KEY eintragen.')
        m=re.search(r'<div class="erecht24-legal-texts[^>]*>(.*?)</div>',t,re.S)
        if not m:raise Stopp('Auf %s%s/ wurde kein eRecht24-Text gefunden.'%(QUELLE,n))
        t=m[1]
    t=re.sub(r'<(script|style)\b.*?</\1>','',t,flags=re.S|re.I).strip()
    if len(t)<mind or muss not in t or VON in t or BIS in t:raise Stopp('Der Text fuer "%s" ist unvollstaendig (Quelle: %s).'%(n,q))
    return t,q

def glatt(x):return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',x)).replace('\u00ad','').replace('&shy;','')).strip().lower()
def teile(t):
    """zerlegt in [Ebene, Ueberschrift, HTML]"""
    st=[m.start() for m in re.finditer(r'<h[1-6]\b',t)]
    if not st:raise Stopp('Keine Ueberschriften im Text gefunden.')
    r=[[0,'',t[:st[0]]]]
    for a,b in zip(st,st[1:]+[len(t)]):
        s=t[a:b];r.append([int(s[2]),glatt(re.match(r'<h\d\b[^>]*>(.*?)</h\d>',s,re.S)[1]),s])
    return r
def inline(s):
    s=html.escape(s,quote=False)
    return re.sub(r'(https?://[^\s<]+?)([.,;)]?)(?=\s|$)',r'<a href="\1" target="_blank" rel="noopener noreferrer">\1</a>\2',s)
def absatz(z,ebene):
    o=[]
    for b in re.split(r'\n\s*\n','\n'.join(z).strip()):
        b=b.strip()
        if not b:continue
        if b.startswith('## '):o.append('<h%d>%s</h%d>'%(ebene+1,inline(b[3:].strip()),ebene+1))
        elif all(x.strip().startswith('- ') for x in b.splitlines()):o.append('<ul>'+''.join('<li>%s</li>'%inline(x.strip()[2:]) for x in b.splitlines())+'</ul>')
        else:o.append('<p>%s</p>'%'<br/>'.join(inline(x.strip()) for x in b.splitlines()))
    return '\n'.join(o)+'\n'
# ---------- Texte zusammensetzen
def ueber(x):return re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',re.match(r'<h\d\b[^>]*>(.*?)</h\d>',x[2],re.S)[1])).replace('\u00ad','')).strip() if x[0] else ''
ohne=lambda s:re.sub(r'^\d+\.\s*','',s)
def ende(r,i):
    e=i+1
    while e<len(r) and r[e][0]>r[i][0]:e+=1
    return e
def kapitel(r,name):
    """Kapitel suchen: genau, sonst ohne Nummer (eRecht24 zaehlt manchmal um)"""
    w=glatt(html.escape(name));k=[i for i,x in enumerate(r) if x[0]==2 and x[1]==w] or [i for i,x in enumerate(r) if x[0]==2 and ohne(x[1])==ohne(w)]
    return k[0] if k else None
def dazu(r,titel,text,kap,hinweise):
    i=kapitel(r,kap)
    if i is None:
        hinweise.append('Das Kapitel „%s“ gibt es bei eRecht24 nicht mehr. „%s“ steht jetzt am Ende der Seite.'%(kap,titel)) if kap else None
        eb,e=(2,len(r))
    else:eb,e=(3,ende(r,i))
    r[e:e]=teile('<h%d>%s</h%d>\n'%(eb,inline(titel),eb)+absatz(text.splitlines(),eb))[1:]
def zusammen(n,t,e,dienste):
    r=teile(t);hin=[]
    for name in e['weglassen']:
        i=[k for k,x in enumerate(r) if x[0] and x[1]==glatt(html.escape(name))]
        if n=='datenschutz' and len(i)==1:
            del r[i[0]:ende(r,i[0])]
    for i in range(len(r)-1,0,-1):                       # leer gewordene Kapitel entfernen
        if r[i][0]==2 and ende(r,i)==i+1 and not re.sub(r'<h2\b.*?</h2>|\s','',r[i][2],flags=re.S):del r[i]
    if n=='datenschutz':
        for d in dienste:
            if d['art']=='wir':dazu(r,d['name'],d['text'],d['kapitel'],hin)
    for x in e['eigene']:
        if x.get('seite')==n and not x.get('aus'):dazu(r,x['titel'],x['text'],x.get('kapitel',''),hin)
    z=0
    for x in r:                                          # Kapitel neu durchzaehlen
        m=re.match(r'(<h2\b[^>]*>\s*)\d+(\.)',x[2])
        if x[0]==2 and m:z+=1;x[2]=m[1]+str(z)+m[2]+x[2][m.end():]
    return ''.join(x[2] for x in r),hin

# ---------- Was steckt in unserer Webseite?
def suche(webpage,assets):
    q=[]
    for f in Path(webpage).rglob('*.html'):
        if '_rechtstexte' in f.parts:continue
        s=f.read_text('utf8','replace');s=re.sub(re.escape(VON)+'.*?'+re.escape(BIS),'',s,flags=re.S)
        q+=re.findall(r'<(?:script|iframe|img|source|video|embed)\b[^>]*?\bsrc="([^"]+)"',s)+re.findall(r'<link\b(?=[^>]*rel="(?:stylesheet|preload|preconnect)")[^>]*?href="([^"]+)"',s)+re.findall(r'<script\b[^>]*>(.*?)</script>',re.sub(r'<script type="application/ld\+json".*?</script>','',s,flags=re.S),re.S)
        if 'et_pb_contact_form' in s and '<form' in s:q.append('et_pb_contact_form')
    for f in Path(assets).rglob('*'):
        if f.suffix=='.js':q+=re.findall(r'''["'](https?://[^"']+)''',f.read_text('utf8','replace'))
        if f.suffix=='.css':q+=re.findall(r'url\(["\']?(https?://[^"\')]+)',f.read_text('utf8','replace'))
    return '\n'.join(q)
def dienste(t,webpage,assets):
    s=suche(webpage,assets);da=[glatt(ueber(x)) for x in teile(t)];o=[];bek=[]
    for b in json.loads((T/'bausteine.json').read_text('utf8')):
        bek.append(b['erkennen']);drin=bool(re.search(b['erkennen'],s));text=[x for x in b['schon_da'] if glatt(x) in da]
        if not drin and not text:continue
        art='erecht' if drin and text else 'wir' if drin and b.get('text') else 'fehlt' if drin else 'ueber'
        name=b['name']
        if art=='ueber':name=[ueber(x) for x in teile(t) if x[1]==glatt(text[0])][0]
        o.append({'id':b['id'],'name':name,'art':art,'text':b.get('text',''),'kapitel':b.get('kapitel','')})
    fremd=sorted({U.urlparse(x).netloc for x in re.findall(r'https?://[^\s"\'<>)]+',s) if not any(re.search(k,x) for k in bek)}-{'arasti.de','www.arasti.de','arasti-feuerschutzanlagen.github.io','www.w3.org',''})
    return o,fremd

def einstellungen():
    e={'weglassen':[],'eigene':[]};f=T/'einstellungen.json'
    if f.is_file():e.update(json.loads(f.read_text('utf8')))
    return e
def block(s):
    if s.count(VON)!=1 or s.count(BIS)!=1:raise Stopp('Auf der Seite fehlt die Stelle fuer den Rechtstext.')
    return s[s.index(VON)+len(VON):s.index(BIS)]
def setze(s,t):
    block(s);return s[:s.index(VON)+len(VON)]+t+s[s.index(BIS):]
def unterschied(a,b):
    k=lambda x:[y for y in (re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',z)).replace('\u00ad','')).strip() for z in re.split(r'(?=<(?:h\d|p|li)\b)',x)) if y]
    return [{'neu':x[0]=='+','text':x[2:]} for x in difflib.ndiff(k(a),k(b)) if x[:2] in('+ ','- ')]
