from utils import * 

class PhysicalDimensionView():
    def __init__(self, unit='mm', *args, **kwargs):
        self.unit = unit
        self.dpmm = Utils.dpmm
        
        super().__init__(*args, **kwargs)
        
    def wheelEvent(self, event):
        