from utils import * 

class PhysicalDimensionView(): # This can prob be merged with ManipulableView
    """Abstract class meant to be inherited by a class which also inherits QGraphicsView. Scales the view such that the screen will display true-to-life dimensions when zoom factor is 1."""
    def __init__(self, unit='mm', *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.unit = unit 
        self.dpmm = Utils.dpmm  
        self.dpi = Utils.dpi
        self.zoomMin = Utils.viewZoomMin    
        self.zoomMax = Utils.viewZoomMax    
        self.zoom = 1         # Holds the zoom scale factor, where 1 is 100% zoom 
        
        self.physicalDimensionScaleFactor = None # physicalDimensionScaleFactor is used to scale the view such that the screen displays real sizes. pDSF takes on either dpi or dpmm, depending on unit
        if unit == 'mm':
            self.physicalDimensionScaleFactor = self.dpmm
        elif unit == 'in': 
            self.physicalDimensionScaleFactor = self.dpi
        else: 
            print('PROBLEM: ONLY MM AND IN ARE SUPPORTED BUT GOT:', unit )
            
        print('PHYSICALSCALEFACTOR:', self.physicalDimensionScaleFactor)

        self.scale(self.physicalDimensionScaleFactor, self.physicalDimensionScaleFactor) # Start out scaled to true physical size 


    def scaleView(self): 

        self.resetTransform() # Revert to identity matrix
        s = self.zoom * self.physicalDimensionScaleFactor # Calculate the scale factor out of pDSF and zoom factor
        self.scale(s,s)
# Q: Would scaling the scene stack on view scale or overwrite? 


    def wheelEvent(self, event):
        delta = event.angleDelta().y() # How much mouseWheel scrolled
        scaling = math.pow(2.0, -delta / 500) # Power function holds a value close to 1.0, for teeny adjustments that make for smooth zooming.
        preview =  self.zoom * scaling 
        
        print('ZOOM:', self.zoom)
        if self.zoomMin <= preview  <= self.zoomMax: # Prevent crazy zoom levels.
            self.zoom *= scaling
            self.scaleView()
   