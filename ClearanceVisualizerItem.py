from utils import * 
from LayersItem import LayersItem

class ClearanceVisualizerItem(QGraphicsPathItem):
    """An item to visualize clearances. Takes on a lighter color than its parent item, and is drawn behind its parent, indicating a clearance area. A cVI is a QPainterPathStroker of a path, with round corners, united with that path. cVI's are piecewise approximated. cVI's only purpose is visual, to visualize clearances to the user. cVI's are not involved in actual clearance testing. 
    A QPPS with round corners is a minkowski sum of a path and a circle. Using a stroker, aka buffer, which is then unioned with the origional path, is handy because otherwise ViaTraceZonePad would each need tailored clearanceItems. 
    Intentionally called clearanceVisualizerItem not clearanceItem to denote only purpose is visualization. """

    def __init__(self, parent):
        super().__init__(parent)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemStacksBehindParent) # By default, child items are drawn on top of parent items, however, we would like the clearance item to be in the background

# Set up stroker with round corners; minkowski sum of a path and a circle
        stroker = QPainterPathStroker()
        stroker.setCapStyle(Qt.RoundCap)
        stroker.setWidth(parent.clearance()*2) # *2 bc the stroker puts half its width to either side-- and we don't care about the inner sider
        stroker.setCurveThreshold(.01) # default .25. Causes smoother curve approximations.

# Create stroke/buffer
        stroke = stroker.createStroke(parent.shape()) # Note that QPPS does a 'double sided' offset; its hollow. Convert to fill polygon then use that as our shape  See saura notes on QPPS(LINK)
        united = stroke.united(parent.shape()) # Trick is to unite the fill areas of the OG path, with the stroker, to get a non hollow shape.
        
        self.setPath(united)        
        self.setPen(Qt.NoPen)
# Take on lighter shade of parent color
        if isinstance(parent, LayersItem):     
            self.setBrush(parent.color().lighter(170))



    def color(self):
        return self.brush().color() 
    def setColor(self, color):
        self.setBrush(color)


