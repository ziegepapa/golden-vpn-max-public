import ast,sys,subprocess,tempfile
from pathlib import Path
from html.parser import HTMLParser
class Inline(HTMLParser):
    def __init__(self):super().__init__();self.in_script=False;self.parts=[];self.scripts=[]
    def handle_starttag(self,tag,attrs):
        if tag=='script':
            self.in_script=not dict(attrs).get('src') and dict(attrs).get('type','text/javascript') in ('text/javascript','application/javascript','module')
            self.parts=[]
    def handle_data(self,data):
        if self.in_script:self.parts.append(data)
    def handle_endtag(self,tag):
        if tag=='script' and self.in_script:
            raw=''.join(self.parts).strip()
            if raw:self.scripts.append(raw)
            self.in_script=False
root=Path(sys.argv[1]);counts={'.py':0,'.js':0,'.sh':0,'inline':0}
for p in root.rglob('*'):
    if not p.is_file() or '__pycache__' in p.parts:continue
    if p.suffix=='.py':ast.parse(p.read_text(),filename=str(p));counts['.py']+=1
    elif p.suffix=='.js':subprocess.run(['node','--check',str(p)],check=True);counts['.js']+=1
    elif p.suffix=='.sh':subprocess.run(['bash','-n',str(p)],check=True);counts['.sh']+=1
    elif p.suffix=='.html':
        parser=Inline();parser.feed(p.read_text())
        for code in parser.scripts:
            with tempfile.NamedTemporaryFile(mode='w',suffix='.js') as f:
                f.write(code);f.flush();subprocess.run(['node','--check',f.name],check=True)
            counts['inline']+=1
print('PASS syntax:',counts)
