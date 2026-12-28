import numpy as np,soundfile as sf
CODE=dict(A='.-',I='..',O='---',N='-.',L='.-..',U='..-',C='-.-.',E='.')
def morse(word,t0,u=.085):
    t=t0; ev=[]
    for i,ch in enumerate(word):
        for e in CODE[ch]: d=u*(1 if e=='.' else 3); ev.append([round(t,3),round(t+d,3),i]); t+=d+u
        t+=2*u
    return ev,ev[-1][1]
def wordcuts_(path,cs):
    """phrase starts: length of the text, then snapped to the nearest dip in the voice"""
    y,SR=sf.read(path); e=np.convolve(np.abs(y),np.ones(1440)/1440,'same'); w=[len(c[0].replace(' ',''))+1.2+(3.2 if c[0][-1] in',.:' else 0) for c in cs]; w[-1]-=3; cu=np.cumsum([0]+w)/sum(w)*len(y)/SR; out=[0.]
    for c in cu[1:-1]:
        a,b=max(0,int((c-.35)*SR)),int((c+.35)*SR); q=e[a:b]+e.max()*.10*np.abs(np.linspace(-1,1,b-a)); out.append((a+int(np.argmin(q)))/SR+.02)
    return out
