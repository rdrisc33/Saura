from utils import * 
from ConnectivityItem import ConnectivityItem 
from NonConnectivityItem import NonConnectivityItem
from LayersItem import LayersItem
import Shapes
import itemCollisions
from ClearanceVisualizerItem import ClearanceVisualizerItem
from Net import Net 

# When using painter.drawEllipse(), there is an int overload, and a float overload, and Qt will choose which one to use based on whether its passed a QPoint or a QPointF so be sure to use QPointF! 
class Via(ConnectivityItem, QGraphicsItem):
    def __init__(self, outerDiameter, innerDiameter, clearance=Utils.viaClearance, layers=Utils.copperLayers, net=None,parent=None):# layers : A via may exist on all or some layers, default all # clearance: default 1mm
        self._itemType = Utils.ItemType.Via
        
        super().__init__( clearance= clearance, layers = layers)

        self._pen = Qt.NoPen
        self._brush = Qt.NoBrush
        self._color = Qt.black # Won't know color until add to scene, & see what activeLayer is set 
        self._color = Utils.layerColors[self.layers()[0]]
        
        
        self._outerDiameter = outerDiameter
        self._innerDiameter = innerDiameter
        self._clearance = clearance

        # self._boundingRect = QRectF(-(self.outerRadius()+clearance), -(self.outerRadius()+clearance) , self.outerDiameter()+clearance*2 , self.outerDiameter()+clearance*2) # Must include clearance in BR so we can redraw the clearance circle w/o artifacts. ( Q: since clearance is drawn by a childItem, do we need to include it at the parent level? A: ya pretty sure A: No we do not)
        self._boundingRect = QRectF( - self.outerRadius(), -self.outerRadius(), self.outerDiameter() , self.outerDiameter())


        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemIsSelectable)# | QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)  # Cannot set QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges flag in LayersItem, I think bc QGI has not been instantiated by that point 

        self._netItem = QGraphicsSimpleTextItem(self)
        self._netItem.setZValue(2) # Above 0 and 1 
        self._netItem.setBrush(QColor(0, 0, 0, 100) ) #pale black text
        self.setNet(net)

        self.octagonalBuffer(self.clearance(), 40)
        self._clearanceItem = ClearanceVisualizerItem( self)
                
    def boundingRect(self):
        # print('VIA.BOUNDINGRECT:', self._boundingRect)
        return self._boundingRect 
        
    def paint(self, painter, option, widget): # QGraphicsItem.paint reimplementation to draw the aspects of a via: a clearance indicator and some colored circles. Be sure to use QRectFs, or, all values will be cast to int
# #DrawClearance Nah I will leave this to a child item clearanceItem
        # painter.setPen(QPen(QColor(self._color).lighter(150), 0))
        # painter.setBrush(Qt.BrushStyle.NoBrush)
        # painter.drawEllipse(QPointF(0,0), self.outerRadius()+ self.clearance(), self.outerRadius()+self.clearance())
#DrawOuter
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(self._color, bs=Qt.BrushStyle.SolidPattern))
        painter.drawEllipse(QPointF(0,0), self.outerRadius() , self.outerRadius())
# DrawAesthetic
        painter.setBrush(QColor(230,230,230)) # Gray
        painter.drawEllipse(QPointF(0,0), self.innerRadius()+Utils.viaPlatingThickness , self.innerRadius()+Utils.viaPlatingThickness)
# DrawInner
        painter.setBrush(QColor(255,215,0)) # Gold
        painter.drawEllipse(QPointF(0,0), self.innerRadius(), self.innerRadius())


    def contains(self, pos, clearance=0): # Reimplement QGraphicsItem.contains to provide true shape, not piecewise approximation 
        if itemCollisions.viaContains(self, pos, clearance): 
            return True 
        return False 
    
    def collidesWithItem(self, item, clearance=0): # considerClearance=True):
        """Returns True if this via collides with item, else returns False.
        Clearance defaults to 0, essentially ignoring item clearances. If you wish to perform a collision test taking clearance into account, set clearance equal to the clearance you wish to consider. This is usually the max of the two item clearances in question."""
        

        # if isinstance(item, Trace):CIRCULAR IMPORTS. Use enum 
        if item.itemType() == Utils.ItemType.Via:
            print('viaVia Collision')
            return itemCollisions.viaViaCollision(self, item, clearance)
        elif item.itemType() == Utils.ItemType.Trace: 
            print('viaTrace Collision')
            return itemCollisions.viaTraceCollision(self, item, clearance)
        elif item.itemType() == Utils.ItemType.Pad:
            return itemCollisions.viaPadCollision(self, item, clearance)
        elif item.itemType() == Utils.ItemType.Zone:
            return itemCollisions.viaZoneCollision(self, item, clearance)
        else: 
            print('ERR: ITEM NOT ASSOCIATED WITH ITEMTYPE')
        
    def nearestPoint(self, pos=None, line=None): 
        """Returns the closest point on circle to given pos in scene coordinates. Uses the 'true' circle, not an approximation of a circle with bez curves nor many short lines. Floats obtained w/ 'true' algorithms would differ from floats obtained w/ approximation algos, which raises the question, would a the point returned by this function deterministically test as inside or outside this via? Methinks it would not... which is bad
        
        https://stackoverflow.com/questions/300871/best-way-to-find-a-point-on-a-circle-closest-to-a-given-point
        See shapely.shortest_line -- Can I adapt this for use? 
        """
        
        if pos: 
            center = self.center()
            vecX = pos.x() - center.x() 
            vecY = pos.y() - center.y() 
            
            if vecX == 0 and vecY == 0: # Handle special case when pos equals center; return arbitrary point on circumference
                vecX = vecY = 1
                
            magV = math.sqrt(vecX**2 + vecY**2) 

            return QPointF( center.x() + vecX / magV * self.outerRadius() , center.y() + vecY / magV * self.outerRadius() )
        elif line: 
            pass

    def nearestPointToLine(self, line):
        """Returns a point on this via nearest to line. 
        Line is defined by two points and of infinite length"""
        

    def octagonalBuffer(self, clearance, traceWidth): 
        """Return an octagon buffered from this via by clearance + traceWidth/2. This buffer distance is such that a trace of width traceWidth is correctly spaced from the via. The octagon is used to wrap traces around the via. It is an octagon because edges are at fortyfive degree angles, the same angle as fflines. 
        
        Note the via buffered as an octagon keeps the 'true' circle info, because traces are at 45 degrees and so are the octagon's edges. 
        
        Formally: Return the regular octagon whose inradius r is equal to (clearance + traceWidth/2)"""
        
        bufferDistance = clearance + traceWidth/2
        r = self.outerRadius() + bufferDistance

        octagon = Shapes.RegularOctagon.withInradius(r)
        octagonItem = QGraphicsPolygonItem(octagon.points, self)
        octagonItem.setPen(QPen(Qt.red, 0))
        
        return octagon
    
    # def octagonalBuffer(self):
    #     # See Kicad.pns_utils.ConvexHull
        
    #     bufferDistance = self.clearance() + self.scene().traceWidth() / 2
    #     box = self.boundingRect().adjusted(bufferDistance, bufferDistance, -bufferDistance, -bufferDistance).normalized()

    #     topRightLine = QLineF(box.topRight(), box.topRight() + QPointF(box.height() , -box.height())) 
    #     nearestPoint = self.nearestPoint(line = topRightLine)
    #     distance = Utils.distance(nearestPoint, box.topRight())
    #     moveBy = topRightLine.normalVector().setLength(distance - self.clearance())
    #     moveBy = QPointF(moveBy.dx() , moveBy.dy() )
    #     topRightLine = QLineF(topRightLine.p1() + moveBy , topRightLine.p2() + moveBy)


    #     path = QPainterPath()
    #     path.moveTo(topRightLine.p1())
    #     path.lineTo(topRightLine.p2())
    #     # path.lineTo(rightLine.p1())
    #     # path.lineTo(rightLine.p2())
    #     # path.
        
    #     octagonalItem = QGraphicsPathItem(path)
    #     self.scene().addItem(octagonalItem)
        

        
        
        
        
    def shape(self): 
        path = QPainterPath()
        # path.addEllipse(QPointF(),  self.outerRadius()+ self.clearance(), self.outerRadius() + self.clearance() ) 
        path.addEllipse(QPointF(),  self.outerRadius(), self.outerRadius()) 
        return path 

    def setColor(self, color): 
        self._color = color
        self.update() # Schedules a redraw of the area covered by rect in this item. You can call this function whenever your item needs to be redrawn, such as if it changes appearance or size.

    def center(self):
        return self.scenePos()
    
    def outerDiameter(self):
        return self._outerDiameter 
    def innerDiameter(self):
        return self._innerDiameter 

    def outerRadius(self):
        return self._outerDiameter/2
    def innerRadius(self):
        return self._innerDiameter/2
    
    def clearance(self):
        return self._clearance

    def nearestSnap(self, pos): # Via only has one snap; center. But since TraceItem has two snaps, all items need this method to maintain consistent API.
        return self.center() # which should be scenePos 

    def net(self):
        return self._net 
    def setNet(self, net):
        # Note pad net is determined by the schematic connections. Via,Trace, net is determined by pads
        self._net = net
        self._netItem.setText(str(self._net)) # str(None) -> None 

    def center(self):
        """Return the center of the via, which is its scene position"""
        return self.scenePos()
        
    def sceneTerminal(self):
        return self.center()

    def sceneTerminals(self):
        return [ self.sceneTerminal() ]