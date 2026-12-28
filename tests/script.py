"""Runs the menu program of a display file, as far as the tests need it."""
import os,re,sys
sys.path.insert(0,os.environ['TJC_TOOLS'])
import tjc_program
TOKEN=re.compile(r'var_\w+|u\[|\]|\d+|<<|>>|[-+*/&]')
class Script:
    def __init__(s,path):
        L=[(a,tjc_program.readable(a,l)) for a,l in tjc_program.program(open(path,'rb').read()) if l];s.lines=L;s.at={'%x'%a:n for n,(a,_) in enumerate(L)}
        s.begin=next(n for n,(a,t) in enumerate(L) if t.startswith('unless u[1] == 0 '));s.v={}
    def value(s,text):
        """The language has no precedence: strictly from left to right."""
        t=TOKEN.findall(text)
        def atom():
            x=t.pop(0)
            if x=='u[':
                i=chain();assert t.pop(0)==']';return s.u[i]
            return s.v.get(x,0) if x[0]=='v' else int(x)
        def chain():
            x=atom()
            while t and t[0]!=']':
                o=t.pop(0);y=atom();x={'+':x+y,'-':x-y,'*':x*y,'<<':x<<y,'>>':x>>y,'&':x&y,'/':x//y if o=='/' else 0}[o]
            return x
        r=chain();assert not t,text;return r
    def run(s,frame):
        """Fills of one frame (from AA to 3C) as (x, y, width, height, color)."""
        s.u=list(frame);s.v['var_18']=len(frame);n=s.begin;fills=[];steps=0
        while 1:
            steps+=1;assert steps<2000,'endless loop'
            a,t=s.lines[n];n+=1
            if t.startswith('remove?'):return fills,steps
            if t.startswith('goto '):n=s.at[t[5:]];continue
            m=re.match(r'unless (.*) (==|!=|<=|>=|<|>) (.*) goto (\w+)$',t)
            if m:
                x,y=s.value(m[1]),s.value(m[3])
                if not {'==':x==y,'!=':x!=y,'<=':x<=y,'>=':x>=y,'<':x<y,'>':x>y}[m[2]]:n=s.at[m[4]]
                continue
            if t.startswith('fill '):fills.append(tuple(s.value(q) for q in t[5:].split(',')));continue
            m=re.match(r'(var_\w+)(\+|-|<<)?=(.*)$',t);assert m,t
            y=s.value(m[3]);x=s.v.get(m[1],0);s.v[m[1]]={None:y,'+':x+y,'-':x-y,'<<':x<<y}[m[2]]
