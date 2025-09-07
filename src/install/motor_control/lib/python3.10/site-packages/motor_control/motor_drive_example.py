from .motor import Motor
import time

def main():
    # specify speed and direction channels explicitly
    m=Motor(ch_speed=0,ch_dir=1)
    m.set(80, True);   time.sleep(1)
    m.add(80);         time.sleep(1)
    m.stop();          time.sleep(0.5)
    m.set(120, False); time.sleep(1)
    m.stop()
