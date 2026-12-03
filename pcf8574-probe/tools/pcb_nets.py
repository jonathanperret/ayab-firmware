import re, math, sys
def num(s):
    s=s.strip(); return float(s[:-3]) if s.endswith("mil") else float(s[:-2])/0.0254 if s.endswith("mm") else float(s)/100.0
def load(fn):
    lines, pads, vias, layer, elem, poly = [], {}, [], None, None, []
    netof = {}; cur=None; innet=False
    txt=open(fn).read().split('\n')
    for raw in txt:
        t=raw.strip()
        m=re.match(r'Layer\((\d+) "',t)
        if m: layer, elem = int(m.group(1)), None; continue
        m=re.match(r"Element\[(.*)\]",t)
        if m:
            f=re.findall(r'"[^"]*"|\S+',m.group(1)); elem=dict(name=f[2].strip('"'),x=num(f[4]),y=num(f[5])); layer=None; continue
        m=re.match(r"Via\[(.*)\]",t)
        if m:
            f=re.findall(r'"[^"]*"|\S+',m.group(1)); vias.append((num(f[0]),num(f[1]),num(f[2])/2, num(f[5]))); continue
        if elem is not None:
            m=re.match(r"Pad\[(.*)\]",t)
            if m:
                f=re.findall(r'"[^"]*"|\S+',m.group(1)); x1,y1,x2,y2,th=[num(v) for v in f[:5]]
                k="%s-%s"%(elem["name"],f[8].strip('"'))
                pads[k]=dict(seg=(elem["x"]+x1,elem["y"]+y1,elem["x"]+x2,elem["y"]+y2),th=th,smd=True,onsolder="onsolder" in f[-1] if False else False,name=f[7].strip('"'))
                continue
            m=re.match(r"Pin\[(.*)\]",t)
            if m:
                f=re.findall(r'"[^"]*"|\S+',m.group(1)); k="%s-%s"%(elem["name"],f[7].strip('"'))
                pads[k]=dict(x=elem["x"]+num(f[0]),y=elem["y"]+num(f[1]),r=num(f[2])/2,smd=False,name=f[6].strip('"')); continue
        if layer in (1,2):
            m=re.match(r"Line\[(.*)\]",t)
            if m:
                f=m.group(1).split(); lines.append((layer,num(f[0]),num(f[1]),num(f[2]),num(f[3]),num(f[4]),num(f[5]))); continue
            if t.startswith("Polygon"): poly.append(layer)
        m=re.match(r'Net\("([^"]*)"',t)
        if m: cur=m.group(1); continue
        m=re.match(r'Connect\("([^"]*)"\)',t)
        if m and cur: netof[m.group(1)]=cur
    return lines,pads,vias,netof,poly
