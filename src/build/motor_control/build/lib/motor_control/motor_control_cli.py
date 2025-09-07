from .motor import Motor
import sys

def main():
    m=Motor()
    s=int(sys.argv[1]) if len(sys.argv)>1 else 0
    d=bool(int(sys.argv[2])) if len(sys.argv)>2 else True
    m.set(s,d)
