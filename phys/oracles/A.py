"""Clock-free memory model. Reads always return the current byte array."""
class Memory:
    def __init__(self, image):
        self.ram=bytearray(image)
    def read(self,k):
        return int.from_bytes(self.ram[k*4:k*4+4],'little')
    def write(self,k,data,mask):
        for i,v in enumerate(data.to_bytes(4,'little')):
            if mask & (1<<i): self.ram[4*k+i]=v
