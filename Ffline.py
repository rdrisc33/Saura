from utils import * 
from Trace import Trace 

class Ffline: # ToDo rename FfTrace. This class has width & connectivity
    """
    FfTrace manages trace creation. A fftrace instance constructs One or two traces, angled at a multiple of forty-five degrees. (ffTrace is fortyFiveTrace)
    
    Traces on a pcb are most often snapped to 45degree angles. 
    
    To route A to B, requires two traces, if AB is not angled at a multiple of 45 degrees.
    
    FfTrace manages the math required to do that and more, including obstacle avoidance.

    Unless blocked by obstacles, FfTrace will use mouse movements to infer the initialDirection the user wants the trace to head.
    
     """
    # Angles in radians. If angles in degrees, _degrees should be attached to variable name 
    def __init__(self, here, there, traceWidth, clearance, net ,layers, scene, initialDirection=None):  # here,there: draw this ffline from here, to there. scene: need a reference to the scene, for scene.addItem().removeItem
        # print('ADDING FFLINE')
        self.here = here
        self.there = there 

        self._traceWidth = traceWidth
        self._clearance = clearance
        self._net = net 
        
        self._scene = scene
        self._octant = None 
        self._startAngle = 0 
        self._startAngleThreshold = 10 
        
        self._lineA = QLineF() # QLineF is used to do all maths, before it is set as Traces line 
        self._lineB = QLineF()

        layers = layers
        print()
        print('TRACEWIDTH', self.scene().traceWidth())
        print('NET:', self.net())
        self._traceA = Trace(layers, self.traceWidth(), self.clearance(), self.net(), None, self._lineA )
        self._traceB = Trace(layers, self.traceWidth(), self.clearance(), self.net(), None, self._lineB)
        self.traces = [self._traceA , self._traceB]
        self.scene().addItem(self._traceA)
        self.scene().addItem(self._traceB)
        
        # self._lineItem = QGraphicsLineItem(QLineF(here, there) ) # Debugging. A dashed line item going start to finish
        # self._lineItem.setPen(QPen(Qt.black, 0 , s = Qt.PenStyle.DashLine))
        # self.scene().addItem(self._lineItem)

        self.setPoints(here, there)
        
        # self.dxLineItem = QGraphicsLineItem()
        # self.dxLineItem.setPen(QPen(Qt.darkRed, 0, s = Qt.DashLine))
        # self.scene().addItem(self.dxLineItem)
        
        # self.dyLineItem = QGraphicsLineItem() 
        # self.dyLineItem.setPen(QPen(Qt.darkBlue, 0 , s = Qt.DashLine))
        # self.scene().addItem(self.dyLineItem)

        # self.lineItemA = QGraphicsLineItem(self._lineA)
        # self.lineItemA.setPen(QPen(Qt.blue, 0.1 , s = Qt.PenStyle.DashLine))
        # self.scene().addItem(self.lineItemA)

        # self.lineItemB = QGraphicsLineItem(self._lineB)
        # self.lineItemB.setPen(QPen(Qt.darkBlue , .1 , s = Qt.PenStyle.DashDotLine))
        # self.scene().addItem(self.lineItemB)
        
    def connections(self): 
        connections = []
        for trace in self.toTracing():
            connections.extend(trace.connections())
        return connections 

    def clearanceIntrusions(self):
        """Returns a 2-tuple (legal:list, illegal:list). legal/illegal hold the legal/illegal clearance intrusions for this ffline's traceA and traceB"""
        illegals = [] 
        legals = []
        tracing = self.toTracing()
        for trace in tracing:
            legal, illegal = trace.clearanceIntrusions()
            
            legals.extend(legal)
            illegals.extend(illegal)
        return legals, illegals

    # def illegalClearanceIntrusions(self):
    #     illegals = []
    #     tracing = self.toTracing() 
    #     for trace in tracing:
    #         illegal = trace.illegalClearanceIntrusions()
    #         illegals.extend(illegal)
    #     return illegals

    def connectionsRecursive(self):
        pass
    # def clearanceIntrusionsRecursive(self): # In what situations would we be needing this? 
        # pass

    def toTracing(self):
        """Returns a list of non-null traces in this ffline."""
        tracing = []
        if not self._traceA.line().isNull(): # null aka line of 0 length
            tracing.append(self._traceA) 
        if not self._traceB.line().isNull():
            tracing.append(self._traceB)
        return tracing 
        
    def traceWidth(self):
        return self._traceWidth 
    def clearance(self):
        return self._clearance 
    
    def net(self):
        return self._net 
    
    def setNet(self, net):
        self._net = net
        self._traceA.setNet(net)
        # self._traceB.setNet(net)
        
        
    def dx(self):
        return self._dx
    def setDx(self):
        self._dx = self.there.x() - self.here.x() 
    
    def setDy(self): 
        self._dy = self.there.y() - self.here.y()
    def dy(self):
        return self._dy

    def theta(self):
        return self._theta
    def setTheta(self):
        self._theta = self.normalizeAngle( math.atan2( -self.dy(), self.dx() ) ) # Note y is flipped because in QT, positiveY is downwards while atan2 positiveY is upwards. Also, atan2 returns from -pi to 0 to pi, so normalize that angle to 0-2Pi
        # print('THETA(degrees):', self._theta * 180/math.pi)
            
    def withinThreshold(self): 

        if math.sqrt(self.dx()**2 + self.dy()**2) < self.startAngleThreshold(): # if we are within threshold, assign startAngle
            return True 

    # def octant(self):
    #     return self._octant 
    # def setOctant(self , octant):
    #     self._octant = octant
        
    def startAngle(self):
        return self._startAngle 
    def setStartAngle(self, startAngle): 
        self._startAngle = startAngle
        
    def startAngleThreshold(self):
        return self._startAngleThreshold 
    def setStartAngleThreshold(self, startAngleThreshold):
        self._startAngleThreshold = startAngleThreshold

    # elif self.getOctant(self.theta()) != self.octant(): # If we are in a new octant, assign startAngle
    #     print('WE ARE IN A NEW OCTANT')
    #     self.setStartAngle(self.getStartAngle(self.theta()))
    #     self.setOctant(self.getOctant(self.theta())) 


    def setPoints(self, here , there): # Draw ffline from here to there, if no clearanceIntrusions. 
        # print('SETTING FFLINE POINTS:')

        if isinstance(here, tuple):
            here = QPointF(*here)
            there = QPointF(*there)
            
        self.here = here
        self.there = there 

        self.setDx() 
        # self.dxLineItem.setLine(QLineF(self.here, self.here + QPointF(self.dx(), 0)))
        self.setDy() 
        # self.dyLineItem.setLine(QLineF(self.dxLineItem.line().p2() , self.there))
        self.setTheta()

        if self.withinThreshold(): 
            print('WITHIN THRESHOLD')
            self.setStartAngle(self.snapAngle(self.theta()))

        self._lineA.setP1(self.here)
        self._lineA.setP2(self.there) # This is gonna be overwritten; just need to ensure line is not null

        if (self.startAngle() + (math.pi/4) < self.theta() ) or  (self.startAngle() - (math.pi/4) > self.theta()):  # implement a sort of 'angle locking' thing that lets user draw traces more comfortably; we only want to change the start angle of our trace if its move 45degrees past current startangle 
            self.setStartAngle(self.snapAngle(self.theta()))

        self.drawTraces()
        print('TRACEA/B NET:', self._traceA.net(), self._traceB.net())
        legals, illegals = self.clearanceIntrusions()# Try snap to legal intrusions, go around illegal intrusions
        # Say both traces of 0 length: clearanceIntrusions should use equivalent of a circle for intrusion testing.
        
        if illegals: 
            self.altAttempt()
            legals, illegals = self.clearanceIntrusions()# Try snap to legal intrusions, go around illegal intrusions
            if illegals:
                print('FFLINE IS OBSTRUCTED: ILLEGALS:', len(illegals), illegals)
                for illegal in illegals: 
                    illegal.setPen(QPen(Qt.black, 0))
                return False 

        return True 
    
    def drawTraces(self):
        """Draw one or two traces as needed, self._traceA and/or self._traceB, at angles of multiples of 45 degrees. Robust: Works just fine if one or both traces are of 0-length """
        # print('STARTANGLE:', self.startAngle())
        # print('SELF.HERE == LINEA.P1():', self.here == self._lineA.p1())
        self._lineA.setAngle(self.startAngle()*180/math.pi)
        # print('SELF.HERE == LINEA.P1():', self.here == self._lineA.p1())

        # Depending on whether trace a is at an angle, or hor/vert, the distance varies:
        if self._lineA.angle() % 90 == 0: # If the angle is hor/vert, 
            # print('STARTING OUT HOR/VERT')
            self._lineA.setLength( abs(abs(self.dx()) - abs(self.dy())) )
        else:
            # print('STARTING OUT FORTYFIVEN DEGREES')
            self._lineA.setLength( math.sqrt(2) * abs(min(abs(self.dx()) , abs(self.dy()))) ) # This is the fortyfivedegree distance component of our ffline. see ffline distance.

        self._lineB.setPoints( self._lineA.p2() , self.there )  # better be QPointFs

        self._traceA.setLine(self._lineA)
        self._traceB.setLine(self._lineB)
        # print('TRACEA.BR():', self._traceA.boundingRect())

    # def shorts(self):
    #     """Returns a list of items which short-circuit with this ffline. 
    #     """
    #     return list(set(self._traceA.shorts().extend(self._traceB.shorts()))) # Gather shorts of both traceA and B, cast to set to remove any redundancies. 

        
    def netCollision(self):
        pass
        
    def altAttempt(self): # Change the start angle and try again
        print('ALT ATTEMPT')
        pi = math.pi
        
        if self.theta() < self.startAngle() : 
            # self.setStartAngle( Ffline.getStartAngle(self.theta() - pi/4 ) ) 
            self.setStartAngle( self.snapAngle(self.theta() - pi/4 ))
        elif self.theta() > self.startAngle(): 
            # self.setStartAngle( Ffline.getStartAngle(self.theta() + pi/4 ) )
            self.setStartAngle( self.snapAngle(self.theta() + pi/4 ))
        # Note that if self.theta == self.startAngle, the fflines only viable startAngle is startAngle_degreess current value, & startAngle will NOT change, will get tested again, and again be found to collide-- no compute hit bc so rarely happens 
        
    def finalize(self): # remove null traces if present
        
        if self._traceA.line().isNull(): # null aka line of 0 length
            print('TRACEA IS NULL, REMOVING')
            self.scene().removeItem(self._traceA) # standin QGLi no longer needed

        if self._traceB.line().isNull():
            print('TRACEB IS NULL, REMOVING')
            self.scene().removeItem(self._traceB)
        
    def scene(self): # B/c this class takes a reference to a scene, 
        return self._scene

        
    def snapAngle(self , angle, snapTo=math.pi/4): # angle in radians. return angle snapped to nearest multiple of snapTo, default pi/4
        
        angle = round(angle / (snapTo)) * snapTo # pemdas 12/3/4 different 12/(3/4)
        # print('SNAPPED TO ANGLE(degrees):', angle *180/math.pi)
        return self.normalizeAngle(angle) 
    
    @staticmethod
    def normalizeAngle(theta): # Return an angle between 0 and 2 pi
        pi = math.pi 
        while theta > 2*pi : # as long as theta is out of bounds
            theta -= 2*pi
        while theta < 0: 
            theta += 2*pi
        # print('NORMALIZED THETA:', theta)
        return theta 