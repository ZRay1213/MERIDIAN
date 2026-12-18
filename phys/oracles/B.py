"""An opt-in, explicitly observed word retains its first view until full write or reload."""
class Memory:
    def __init__(self,image):
        self.ram=bytearray(image)
        self.seen={}
    def read(self,k):
        if k not in self.seen:
            self.seen[k]=bytes(self.ram[4*k:4*k+4])
        return int.from_bytes(self.seen[k],'little')
    def write(self,k,data,mask):
        if mask==15: self.seen.pop(k,None)
        for i in range(4):
            if (mask>>i)&1: self.ram[k*4+i]=(data>>(8*i))&255
