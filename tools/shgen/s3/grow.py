import sys; sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..'))
from f18g_growler import grow_vas
d=open(sys.argv[1],'rb').read(); open(sys.argv[2],'wb').write(grow_vas(d,int(sys.argv[3],0)))
