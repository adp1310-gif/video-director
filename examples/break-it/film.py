"""the whole film: which part draws at which moment, and where two parts overlap so that movement runs through the join"""
from lib import *
import s1,s2,s3,s4,s5,s6
END=39.4
def scene(c,T):
    r=round(T-1.24,3)
    if r<5.24: s1.scene(c,T)
    elif r<9.14:
        c.save(); s2.built_scene(c,r); c.restore()
        if r>8.89: s3.shipped(c,r)
    elif r<16.03: s3.scene(c,T)
    elif r<22.19: s4.scene(c,T)
    elif r<25.56:
        s5.scene(c,T)
        if r>25.36: s6.first(c,r)
    else: s6.scene(c,T)
