class Memory:
    def __init__(self,image):
        self.ram=bytearray(image)
        self.previous={}
        self.wait=set()
    def read(self,k):
        if k in self.wait:
            self.wait.remove(k)
            return self.previous.pop(k)
        result=int.from_bytes(self.ram[4*k:4*k+4],'little')
        self.previous[k]=result
        return result
    def write(self,k,data,mask):
        for i in range(4):
            if mask&(1<<i):self.ram[k*4+i]=data>>(8*i)&255
        if mask==15:
            self.previous.pop(k,None)
            self.wait.discard(k)
        elif k in self.previous:self.wait.add(k)
