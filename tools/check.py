import os,re,struct,sys
R=(sys.argv[1] if len(sys.argv)>1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/november_dawn'); err=[]
def toks(s):
    out=[];i=0
    while i<len(s):
        c=s[i]
        if c.isspace(): i+=1
        elif c=='#':
            while i<len(s) and s[i]!='\n': i+=1
        elif c=='"':
            j=i+1
            while s[j]!='"' or s[j-1]=='\\': j+=1
            out.append(s[i:j+1]); i=j+1
        elif c in '{}=<>': out.append(c); i+=1
        else:
            j=i
            while j<len(s) and not s[j].isspace() and s[j] not in '{}=<>#"': j+=1
            out.append(s[i:j]); i=j
    return out
txt={};loc={}
for d,_,fs in os.walk(R):
    for f in fs:
        p=os.path.join(d,f); rel=os.path.relpath(p,R).replace(os.sep,"/"); b=open(p,'rb').read()
        if f.endswith(('.txt','.gfx','.mod')):
            if b[:3]==b'\xef\xbb\xbf': err.append(rel+' BOM')
            t=toks(b.decode()); txt[rel]=t; n=0
            for x in t:
                n+= (x=='{')-(x=='}')
                if n<0: err.append(rel+' negative brace')
            if n: err.append(rel+' braces')
        elif f.endswith('.yml'):
            if b[:3]!=b'\xef\xbb\xbf': err.append(rel+' no BOM')
            L=b.decode('utf-8-sig').splitlines()
            if L[0]!='l_russian:' or not f.endswith('_l_russian.yml'): err.append(rel+' header')
            for l in L[1:]:
                m=re.fullmatch(r' ([\w.]+): "([^"]*)"',l)
                if not m: err.append(rel+' line '+l)
                elif m[1] in loc: err.append('dup '+m[1])
                else: loc[m[1]]=m[2]
        elif f.endswith('.tga'):
            t,w,h,bp,ds=b[2],*struct.unpack('<HH',b[12:16]),b[16],b[17]
            want=(41,26) if '/medium/' in rel else (10,7) if '/small/' in rel else (82,52)
            if (t,w,h,bp)!=(2,*want,32) or ds&0x20: err.append(f'{rel} tga {t,w,h,bp,ds}')
        elif f.endswith('.dds'):
            if b[:4]!=b'DDS ' or struct.unpack('<I',b[80:84])[0]&4: err.append(rel+' dds')
allt=[x for t in txt.values() for x in t]
for k in {x for x in allt if x.startswith(('ND_','nd_')) }:
    pass
chars=set(re.findall(r'^\t(ND_\w+) = \{','\n'.join(open(R+'/common/characters/'+name,encoding='utf8').read() for name in sorted(os.listdir(R+'/common/characters'))),re.M))
rec=[]
for r,t in txt.items():
    if r.startswith('history/countries'): rec+=[t[i+2] for i,x in enumerate(t) if x=='recruit_character']
if set(rec)!=chars: err.append('characters mismatch')
for k in chars:
    if k not in loc: err.append('no loc '+k)
for r in txt:
    for i,x in enumerate(txt[r]):
        if x in('name','title','desc','description','history','set_state_name') and txt[r][i+1]=='=' and txt[r][i+2].startswith(('ND_','nd_1914.')) and txt[r][i+2] not in loc: err.append('no loc '+txt[r][i+2])
        if x=='oob' and not os.path.exists(f'{R}/history/units/{txt[r][i+2][1:-1]}.txt'): err.append('oob')
        if x=='set_cosmetic_tag' and (not os.path.exists(f'{R}/gfx/flags/{txt[r][i+2]}.tga') or txt[r][i+2] not in loc): err.append('cosmetic')
        # A copy of a base game list, its pictures stay in the game.
        if x=='texturefile' and not r.endswith('countrystateview.gfx') and not os.path.exists(R+'/'+txt[r][i+2][1:-1]): err.append('tex '+txt[r][i+2])
# scripted effects defined/used, templates
se=' '.join(' '.join(txt[r]) for r in txt if 'scripted_effects' in r)
defs=set(re.findall(r'(\bnd_\w+) = \{',se)); used=set(re.findall(r'(\bnd_\w+) = yes',' '.join(allt)))
if used-defs or defs-used: err.append(f'effects {used^defs}')
tn=set(re.findall(r'name = "([^"]+)"',' '.join(' '.join(txt[r]) for r in txt if 'history/units' in r or 'nd_1914_effects' in r)))
un=set(re.findall(r'division_template = \\"([^"\\]+)\\"',se))
if un-tn: err.append(f'templates {un-tn}')
own={}
for path,tokens in txt.items():
    if path.startswith('history/states/'):
        sid=tokens[tokens.index('id')+2]
        if sid in own: err.append('state twice '+sid)
        own[sid]=tokens[tokens.index('owner')+2]
u=open(R+'/common/scripted_effects/nd_1914_units.txt').read()
used={}
for s,body in re.findall(r'^\t+(\d+) = \{\n(.*?)^\t+\}',u,re.M|re.S):
    for tn2,o in re.findall(r'division_template = \\"([^"\\]+).*?owner = (\w+)',body):
        if own.get(s)!=o: err.append(f'unit {s} {o}')
        used.setdefault(o,set()).add(tn2)
for o,names in used.items():
    p='nd_1914_effects' if o in('SER','MNT') else f'ND_{o}_1914'
    have=set(re.findall(r'name = "([^"]+)"',' '.join(' '.join(txt[r]) for r in txt if p in r)))
    if names-have: err.append(f'{o} templates {names-have}')
evs=' '.join(txt['events/nd_1914_events.txt']); ids=set(re.findall(r' id = (nd_1914\.\d+)',evs)); fired=set(re.findall(r'id = (nd_1914\.\d+) days',se))
if ids!=fired: err.append(f'events {ids^fired}')
print(len(txt),'scripts',len(loc),'loc keys',len(own),'states; errors:',err)
if err: sys.exit(1)
