"""Laeuft auf GitHub (Actions), jeden Montag, per Knopfdruck und nach jeder Aenderung an Seiten oder Einstellungen.
Aendert nur Impressum und Datenschutz. Ist etwas unvollstaendig, bricht der Lauf ab und die alte Fassung bleibt online."""
import datetime,json,os,subprocess,sys,tempfile
from pathlib import Path
sys.dont_write_bytecode=True
import kern as K
W=K.T.parent;ASSETS=os.environ.get('ARASTI_ASSETS','https://github.com/arasti-feuerschutzanlagen/assets.git')
def sh(*a):return subprocess.run(a,cwd=str(W),check=True,stdout=subprocess.PIPE).stdout.decode('utf8').strip()
def bericht(t):
    print(t)
    if os.environ.get('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8') as f:f.write(t+'\n\n')
def lauf():
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(['git','clone','-q','--depth','1',ASSETS,tmp+'/assets'],check=True)
        texte={n:K.holen(n) for n in K.SEITEN};e=K.einstellungen();ds,fremd=K.dienste(texte['datenschutz'][0],W,tmp+'/assets');seiten={}
        for n in K.SEITEN:                                  # erst alles rechnen, dann schreiben
            neu,hin=K.zusammen(n,texte[n][0],e,ds);f=W/'home'/n/'index.html';alt=f.read_text('utf8');seiten[f]=(alt,K.setze(alt,neu));[bericht('Hinweis: '+h) for h in hin]
    bericht('Quelle: '+texte['datenschutz'][1]);geaendert=[]
    if os.environ.get('SCHLUESSEL_DA')=='ja' and texte['datenschutz'][1]!='eRecht24 direkt':bericht('::warning::Es ist ein Schlüssel hinterlegt, der Text kam aber nicht direkt von eRecht24.')
    for f,(alt,neu) in seiten.items():
        if alt!=neu:f.write_text(neu,'utf8');geaendert.append(f.parent.name)
    for n in K.SEITEN:
        s=K.T/'stand'/(n+'.html');vor=s.read_text('utf8') if s.is_file() else ''
        if vor!=texte[n][0]:
            s.parent.mkdir(exist_ok=True);s.write_text(texte[n][0],'utf8')
            bericht('eRecht24 hat „%s“ geändert:\n'%n+'\n'.join(('+ ' if x['neu'] else '- ')+x['text'][:300] for x in K.unterschied(vor,texte[n][0])[:20]))
    for d in ds:
        if d['art']=='fehlt':bericht('::warning::Auf der Webseite steckt „%s“, aber in der Datenschutzerklärung fehlt der Text.'%d['name'])
    for x in fremd:bericht('::warning::Unbekannter Dienst auf der Webseite: '+x)
    heute=datetime.date.today();z=K.T/'stand/letzte_pruefung.txt'  # Lebenszeichen, sonst schaltet GitHub den Zeitplan nach 60 Tagen ab
    try:alt=(heute-datetime.date.fromisoformat(z.read_text().strip())).days
    except (OSError,ValueError):alt=999
    if alt>=28 or sh('git','status','--porcelain','--','home','_rechtstexte/stand'):z.write_text(heute.isoformat()+'\n')
    if not sh('git','status','--porcelain','--','home','_rechtstexte/stand'):return bericht('Alles aktuell, nichts zu tun.')
    sh('git','config','user.name','Arasti Rechtstexte');sh('git','config','user.email','41898282+github-actions[bot]@users.noreply.github.com')
    sh('git','add','home/datenschutz/index.html','home/impressum/index.html','_rechtstexte/stand')
    sh('git','commit','-q','-m','Rechtstexte aktualisiert: '+', '.join(geaendert) if geaendert else 'Rechtstexte geprüft, alles aktuell')
    sh('git','pull','-q','--rebase');sh('git','push','-q')
    if geaendert:
        with open(os.environ.get('GITHUB_OUTPUT',os.devnull),'a') as f:f.write('neu=ja\n')
    bericht('Online gestellt: '+', '.join(geaendert) if geaendert else 'Alles aktuell.')
if __name__=='__main__':
    try:lauf()
    except K.Stopp as e:bericht('::error::Angehalten, die alte Fassung bleibt online. '+str(e));sys.exit(1)
