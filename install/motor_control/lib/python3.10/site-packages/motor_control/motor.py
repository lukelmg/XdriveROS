import smbus2

class Motor:
    def __init__(self,bus=1,addr=0x41,ch_speed=None,ch_dir=None):
        if ch_speed is None or ch_dir is None:
            raise ValueError("Provide ch_speed and ch_dir (PCA9685 channel numbers)")
        self.bus=smbus2.SMBus(bus);self.addr=addr;self.cs=int(ch_speed);self.cd=int(ch_dir);self.v=0;self.d=1
    def _w(self,ch,val): self.bus.write_i2c_block_data(self.addr,0x06+4*ch,[0,0,val,0])
    def set_channels(self,ch_speed=None,ch_dir=None):
        if ch_speed is not None: self.cs=int(ch_speed)
        if ch_dir is not None: self.cd=int(ch_dir)
        return self
    def set(self,speed,forward=True):
        self.v=max(0,min(255,int(speed)));self.d=1 if forward else 0
        self._w(self.cs,self.v);self._w(self.cd,0xFF if self.d else 0)
    def add(self,delta): self.set(self.v+delta,self.d)
    def sub(self,delta): self.add(-delta)
    def stop(self): self.set(0,self.d)
    def run(self): self.set(self.v,self.d)
