from utils import * 
from LayersItem import * 
from Net import Net

class ConnectivityItem(LayersItem): # Base class of TR ZN VA PD & ConnectivityRectItem, etc. Not useful by itself
    # def __init__(self, layers, net, clearance, *args, **kwargs) # Should CI constructor deal with layers, net and clearance? Unsure
    def __init__(self, layers, *args, **kwargs): 
        super().__init__(layers, *args, **kwargs)
        # self.mousedOverNet          = Net() 
        self.mousedOverNet          = None
        self._terminals             = None 
        self._nonNullNets           = None 
        # self._sceneTerminal         = None      # 3-Tuple (scenePosX,scenePosY,layer) 
        # self._sceneTerminals        = None      # self.terminals are point(s) on a pad, via, which are connectable. Ex TraceItem self.terminals are p1,p1. Via self.terminals are center aka origin, pad self.terminals are pad origin(NOT necessarily pad centroid, think solder bridge pads), and Footprint self.terminals are pads/vias contained in the footprint
        self._buffer                = None      # QGraphicsPolygonItem representing item's shape, buffered by (mostLikely) scene.tracewidth
        self._sceneBuffer           = None      # A QPolygonF(?) representing item's shape, buffered by .bufferDistance(), in scene coordinates 
        self._bounds                = None      # A 4-tuple(left top right bottom). unbuffered. used by ... ?
        self._sceneBounds           = None      # A 4-tuple(left top right bottom), buffered by .bufferDistance(). Used in the rtree
        self._bufferedBounds        = None      # A 4-tuple(left top right bottom) buffered by .bufferDistance(). local coordinates 
        self._sceneBufferedBounds   = None      # ._bufferedBounds in scene coordinates
        self._id                    = None 
        # self._net                   = Net() 
        self._net                   = None 
        
    def connections(self):
        """Returns a 2-tuple(legal:list , illegal:list). legal is a list of legally connected items. Illegal is a list of illegally connected items, aka short circuits or shorts.
        Note return includes only immediate connections; this function is NOT recursive:  To get all items which connect to self, as well as all items which connect to those items, and all items which connect to those items, recursively, see connectionsRecursive.
        """
        # connections = [] 
        legal = []
        illegal = [] 
        hitItems = self.queryRtrees()
        for hitItem in hitItems: 
            if hitItem == self: 
                continue 
            # if self.connectsWithItem(hitItem, considerClearance=False): # 
            collides, isLegal = self.connectsWithItem(hitItem)
            if collides: 
                if isLegal: 
                    legal.append(hitItem)
                else:
                    illegal.append(hitItem)

        return legal , illegal 
    
            
            
        #         connections.append(hitItem)
        # return connections 

    # def shorts(self):
    #     """returns a list of items which short-circuit with this item. Not recursive.
    #     Determines shorted items based on layers & net and collision checks.
    #     This function is used mainly to determine illegal moves."""
    #     shorts = []
    #     hitItems = self.queryRtrees()
    #     for hitItem in hitItems: 
    #         if hitItem == self: 
    #             continue 
            
    #         if self.shortsWithItem(hitItem):
    #             shorts.append(hitItem) 

    #     return shorts  # if shorts is [], item does not short w/ anything 

    def connectsWithItem(self, item):
        """returns a 2-tuple(connects:bool , isLegal:bool). connects is a bool indicating whether or not self and item are electrically connected, and isLegal is a bool indicating whether the connection is legal or illegal. 
        Electrical connections are determined by comparing layers and doing collision tests. If two items have a layer in common, and they collide, then they are connected. 
        Legality of connections is determined by comoparing the nets of the items. If nets are the same, the connection is legal. If nets are different, the connection is illegal, aka a short circuit or short.
        Note degenerate cases, such as if item is not a ConnectivityItem, will return (False,False)
        """       
         # """ -> True if self is electrically connected to other. 
        # Uses layer info and collision checks to determine connections.
        # """
        # print('CONNECTIVITYITEM.CONNECTSTOITEM')
        connects = False 
        isLegal = False 
        
        if not isinstance(item, ConnectivityItem): # I THINK its fine to just return False False for degenerate cases 
            return connects, isLegal

# Ensure layers match
        layerMatch = False
        for layer in self.layers(): 
            for otherLayer in item.layers(): 
                if layer == otherLayer: 
                    layerMatch = True 

        if not layerMatch:
            return connects, isLegal
        
# Check legality of connection ( has to be done after attempted assimilation)
        # if item.net() == self.net(): 
        #     isLegal = True 
        
# Check if any terminals are equal 
        for t in self.sceneTerminals():  # Try cheap check: do terminal exact positions match 
            # print("SELF:", self)
            # print('SELF.SCENETERMINALS():', self.sceneTerminals())
            if any(t == otherTerminal for otherTerminal in item.sceneTerminals()): 
                connects = True
                self.assimilateNoneNets(item)
                if item.net() == self.net(): 
                    isLegal = True 
            return connects , isLegal 
                
             
# Check if self contains any itemTerminal
        for otherTerminal in item.sceneTerminals(): # Try cheap-ish check: does shape contain termianal
            if self.contains(otherTerminal): 
                connects = True
                self.assimilateNoneNets(item)
                if item.net() == self.net(): 
                    isLegal = True 
                return connects, isLegal 
            
# Check if item contains any selfTerminal
        for terminal in self.sceneTerminals():
            if item.contains(terminal):
                connects = True
                self.assimilateNoneNets(item)
                if item.net() == self.net(): 
                    isLegal = True 
                return connects, isLegal
            
# Check if the shapes collide. Goes last b/c expensive
        if self.collidesWithItem(item, considerClearance=False): 
            connects = True 
            self.assimilateNoneNets(item) # If they connect, have None nets take on the nonNone connected net, if applicable
            if item.net() == self.net(): 
                isLegal=True
            return connects, isLegal 
        
    def assimilateNoneNets(self, item): We don't want to assimilate until user releases mouse button. Instead, just check if items are joinable
        if item.net() == None and self.net() != None: # Unsure if None-net checking should be done here, I think it ought to be handled before getting to this point. Keep just in case 
            item.setNet(self.net())
        elif item.net() != None and self.net() == None: 
            self.setNet(item.net())
        
    # def shortsWithItem(self, item):
    #     """Returns True if self short circuits, or shorts, with item.
    #     If two items are connected, yet their nets are different, that is a short.
    #     """
    #     if item.net() == self.net(): 
    #         return False # Items on the same net are not shorts, these are joinable 
        
    #     if  self.connectsWithItem(item):
    #         if item.net() == None and self.net() != None: # Unsure if None-net checking should be done here, I think it ought to be handled before getting to this point. Keep just in case 
    #             item.setNet(self.net())
    #             return False 
    #         elif item.net() != None and self.net() == None: 
    #             self.setNet(item.net())
    #             return False 
    #         else: 
    #             return True # items short circuit w/ each other; the items connect yet nets are different.
            
    def clearanceIntrusions(self): 
        """Returns 2-tuple (legal:list, illegal:list). legal is a list of legal clearance collisions, and illegal is a list of illegal clearance collisions 
        """
        legal = [] 
        illegal = [] 
        hitItems = self.queryRtrees()
        for hitItem in hitItems: 
            if hitItem == self: 
                continue 
            intrudes , isLegal = self.clearanceIntrusionWithItem(hitItem)
            if intrudes: 
                if legal: 
                    legal.append(hitItem)
                else: 
                    illegal.append(hitItem)

    # def clearanceViolations(self):
    #     """Returns a list of all items who have a clearance violation with self. Note that items of the same net are not included, as they are joinable 
    #     """
    #     violations = [] 
    #     hitItems = self.queryRtrees()
    #     for hitItem in hitItems: 
    #         if hitItem == self: 
    #             continue 
    #         if self.connectsWithItem(hitItem, considerClearance=True): # 
    #             violations.append(hitItem)
    #     return violations 

    def clearanceIntrusionWithItem(self, item):
        """Returns a 2-tuple(intrudes:bool, isLegal:bool) where collision indicates whether self and item have a clearance collision, and legal indicates whether the clearance collision is allowed """
        # Hmm in the case where there is no intrusion, intrudes is False, and isLegal ceases to mean anything, so will just return false. 
        intrudes = False 
        isLegal = False 
        
        if not isinstance(item, ConnectivityItem): # CI not LayersItem bc don't care if connect to Footprint--padsTracesZoneViasOtherCopperOnly
            return intrudes, isLegal 

# Ensure layers match
        layerMatch = False
        for layer in self.layers(): 
            for otherLayer in item.layers(): 
                if layer == otherLayer: 
                    layerMatch = True 

        if not layerMatch: 
            return intrudes, isLegal

# Check if the shapes collide.
        if self.collidesWithItem(item, considerClearance=True): 
            intrudes = True
            if self.isJoinableWith(item):
                isLegal == True 

        return intrudes, isLegal
    
    def isJoinableWith(self, item):
        """Returns True if self is legally electrically joinable with item. Simply compares nets."""
        if item.net() == None or self.net() == None: # Unsure if None-net checking should be done here, I think it ought to be handled before getting to this point. Keep just in case 
            return True 
        if item.net() == self.net(): 
            return True 
        return False 
    
#     def clearanceViolationWithItem(self, item):
#         """Returns True if item and self have a clearance violation.
#         """
#         if not isinstance(item, ConnectivityItem): # CI not LayersItem bc don't care if connect to Footprint--padsTracesZoneViasOtherCopperOnly
#             return False 
            
# # Check if the shapes collide.
#         if self.collidesWithItem(item, considerClearance=True): 
#             return True 
#         else: 
#             return False 

    # Some verbiage:      
    # Collision: Used by Qt. Do two shapes collide. Accounts not for electrical properties like layer, or net, or clearance. Default, Qt collision functions test collision on the paths returned by .shape. Paths approximate arcs as bezier curves, and bezier curves as segments. Reimplement to do 'true' collision testing.
    # Connect: Used by Saura. Do two shapes on the scene electrically connect, based on collision checking, and layers. Two items that connect could be ok, or they could be a short circuit. 
    # Short: Used by Saura. Do two shapes on the scene electrically connect, when they shouldn't. Based on connections, and net.  (aka net collision)
    # Clearance Violation: Used by Saura. Does an item invade another item's clearance. Cant think of a better name. 
    # Obstructing/Blocking/Interfering/trespass/Incursion/Infringe/Impinge/Intrude/ClearanceViolating/Invasion/

    def resolveNets(self, nets): # Return True if the given list of nets is resolvable with this item
        # nonNullNets = [net for net in nets if not net.isNull()] 
        nonNullNets = [net for net in nets if not net is None] 
        
        if len(nonNullNets) == 0: # Then net was null, which is allowed
            # return Net() 
            return None 
                
        elif len(nonNullNets) == 1: 

            if ( self.net() is not None) and (self.net() != nonNullNets[0]): # If self.net() is something, but we found another net,  that is unresolvable
                print(f'UNRESOLVABLE NETS: { nonNullNets[0], self.net()}')
                return 'unresolved'
            else: 
                print('RESOLVED TO:', nonNullNets[0])
                return nonNullNets[0] 
            
        elif len(nonNullNets) >1 : 
            print(f'UNRESOLVABLE NETS: { *nonNullNets, self.net()}')
            return 'unresolved'
 
        
    def mousePressEvent(self, event): 
        print('CONNECTIVITYITEM.MPE')
        self._offset = event.scenePos() - self.scenePos()
        super().mousePressEvent(event)
        
    def mouseMoveEvent(self, event): 
        print('CONNECTIVITYITEM.MME')
        
        if (event.buttons() & Qt.MouseButton.LeftButton ) and (self.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsMovable): # Only move if the item is movable, and the mouse left button is clicked. https://github.com/qt/qtbase/blob/dev/src/widgets/graphicsview/qgraphicsitem.cpp if ((event->buttons() & Qt::LeftButton) && (flags() & ItemIsMovable)) {
            pos = self.scene().snapToGrid(event.scenePos() - self._offset )
            self.tentativeMove(pos) # Try to move to pos, as long as we detect no net collisions
            
        # else: 
        #     event.ignore() # This seems to do nothing 
    
    def tentativeMove(self, pos): # Move here but move back if there are obstructions # This implementation really only suits via&zone. trace don't move like them, and pad never mouseMoves. 
        self._previousPos = self.scenePos()  # Save the previous position
        
        self.setPos(pos) # Move to proposed position
        # nets = self.scene().netsBeneathItem(self)
        nets = self.netsBeneath()  # Accumulate list of all nets beneath this item. # Are there net conflicts, if so, we do NOT want to move here. Did a None net collide with another net? If so, None net joins to other net 
        self.resolvedNet = self.resolveNets(nets) # resolve nets into one net if possible, ex 'GND' or None. Else set net 'unresolved'
        print('RESOLVEDNET:', self.resolvedNet)
        print('SELF.NET:', self.net())
        
        if (self.resolvedNet == 'unresolved'): # Then revert
            self.setPos(self._previousPos) 
                    
        # elif ( not self.net().isNull() ) and (self.net() != self.resolvedNet ) : # If nets do not match, then revert Oh this is detected by resolvedNets
        #     self.setPos(self._previousPos)

        elif ( self.net() is None ) : # If self's net is null, and mouses over another net, we can take on that net
            # Take on this net(). Note this will change if we stop mousing over non null net
            # self.setPos(self._previousPos)
            self.mousedOverNet = self.resolvedNet
            
        else: # If we're staying here, set all sceneStuff
            self.setSceneTerminals() 
            self.setSceneBounds()
            self.setSceneBuffer()
            self.updateRtree()
              
    def mouseReleaseEvent(self, event):
        print('CONNECTIVITYITEM.MRE')
        # if ( self.net().isNull() ) and (self.resolvedNet != 'unres olved'): # None nets take on other nets upon mouseRelease
        #     self.setNet(self.resolvedNet)
        if self.mousedOverNet is not None:
            self.setNet(self.mousedOverNet)
        super().mouseReleaseEvent(event) 
        
    def bounds(self): 
        return self._bounds
    def setBounds(self): # UNBUFFERED bounds. Local position. Used for .... ? 
        rect =self.boundingRect()
        self._bounds = ( rect.left() , rect.top() , rect.right() , rect.bottom() ) 

    def sceneBounds(self):
        return self._sceneBounds
    def setSceneBounds(self):
        rect =self.mapToScene(self.boundingRect()).boundingRect()
        self._sceneBounds = ( rect.left() , rect.top() , rect.right() , rect.bottom() ) 
        # print('SET SCENE BOUNDS: ', self._sceneBounds)


    def setSceneTerminals(self): # Note Connectivity(Rect,Ellipse, etc)Items have no sceneTerminals. Most other classes reimplement this function.
        return None 
        # r = self.boundingRect() mapped to scene 
        


    def net(self):
        return self._net     
    def setNet(self, net):
        self._net = net 
        
    # def nets(self): # collects the net of any items which collide with this item.
    #     nets = set( [self.net()] ) 
        
    #     hitIds = [] 
    #     hitItems = [] 
    #     print('SELF.SCENEBOUNDS:', self.sceneBounds())
    #     if not self.sceneBounds(): 
    #         self.setSceneBounds
    #     for layer in self.layers(): 
            
    #         hitIds.extend( self.scene().rtrees[layer].intersection(self.sceneBounds() ) ) 
    #     hitItems = [self.scene().ids[hitId] for hitId in hitIds]
        
    #     for item in hitItems: 
    #         if self.collidesWithItem(item):
    #             nets.add(item.net())
    #     return nets 
    
    def nearestTerminal(self, point): # Returns nearest terminal to point, point is in scene coordinates. If two or more terminals are equidistant to point, will return just one of these terminals
        if len(self.sceneTerminals()) ==1: 
            return self.sceneTerminals()[0]
        elif len(self.sceneTerminals()) > 1: 
            return sorted(self.sceneTerminals() , key = lambda t : Utils.distance(t , point))[0]
        
    # def terminalsWithin(self, rect=None , sceneBounds=None): # Returns list of terminals found within rect|bounds in scene coordinates. If non found, returns an empty list. 
    #     terminalsWithin = [] 
    #     if sceneBounds: 
    #         l , t , r , b = sceneBounds 
    #         rect = QRectF( l ,t ,r-l , b-t) 
    #     for terminal in self.sceneTerminals():
    #         if rect.contains(terminal):
    #             terminalsWithin.append(terminal)
    #     return terminalsWithin 

    def queryRtrees(self):
        """query MainWindow.rtrees for self.sceneBufferedBounds() at each layer in self.layers """
        # print('self.SceneBufferedBounds():', self.sceneBufferedBounds())
        hitIds = [] 
        for layer in self.layers(): 
            hitIds.extend( self.scene().rtrees[layer].intersection(self.sceneBufferedBounds()) )
        # print(f'HIT {len(hitIds)} ITEMS')
        hitItems = [self.scene().ids[hitId] for hitId in hitIds]
        return hitItems
    
    # def showLayer(self, layer): 
    #     for childItem in self.childItems(): 
    #         if not isinstance(childItem, LayerItem):
    #             continue 
    #         childItem.showLayer(layer)
            
    # def hideLayer(self, layer):
    #     for childItem in self.childItems():
    #         if not isinstance(childItem, LayerItem):
    #             continue 
    #         if childItem.layer() == layer: 
    #             childItem.hide()
    #         # childItem.hideLayer(layer)
            
    def insertIntoRtree(self): 
        for layer in self.layers(): 
            self.scene().rtrees[layer].insert(self.id() , self.sceneBufferedBounds())


    def itemType(self):
        return self._itemType
    
    def net(self):
        return self._net 
    def setNet(self, net):
        self._net = net
      
    def setBufferDistance(self, bufferDistance): # Upon construction, item may not have a scene, thus it cannot know scene.traceWidth aka bufferDistance, thus we must wait until item is added to scene to implement buffer functions. 
        self._bufferDistance = bufferDistance 
        self.setBuffer()
        # print('BUFFER:', self.buffer())
        self.setSceneBuffer() 
        # print('SETSCENEBUFFER')
        self.setBufferedBounds() # Must have bounds to insert into rtree ( Would do this in constructor, except requires bufferWidth, which is taken from scene)
        self.setSceneBufferedBounds()
        
    # def insertIntoRtree(self):
    #     self.scene().rtrees[self.layer()].insert(self.id() , self.sceneBufferedBounds())
        
    def removeFromRtree(self):
        for layer in self.layers(): 
            # print('ID:', self.id() )
            # print('SBB:', self.sceneBufferedBounds())
            self.scene().rtrees[layer].delete(self.id() , self.sceneBufferedBounds())
        
    def updateRtree(self): # Update existing entry in rtree
        self.removeFromRtree() # rtree removal demands (id, bounds). Thus we must remove B4 .setSceneBufferedBounds()
        self.setSceneBufferedBounds()
        self.insertIntoRtree()
        
    def layers(self):
        return self._layers
    def setLayers(self, layers):
        self._layers = layers
        
    def copperLayers(self):
        return [layer for layer in self.layers() if layer in Utils.copperLayers]
        
    def id(self):
        return self._id 
    def setId(self, id):
        self._id = id
        
    # def mouseMoveEvent(self, event):
    #     print('CUITEM.MOUSEMOVEEVENT:')
    #     self.updateRtree()
    #     self.setSceneBuffer()
    #     self.setSceneTerminals()
    #     self.setSceneBounds()
    
            # # Also set sceneStuff every time we move 
            # self.updateRtree()
            # self.setSceneBuffer()
            # self.setSceneTerminals()
            # self.setSceneBounds()
            
    

        
    def buffer(self):
        return self._buffer
    def setBuffer(self):#, bufferDistance = None): 
            
        stroker = QPainterPathStroker()
        stroker.setWidth(self._bufferDistance)
        stroker.setJoinStyle(Qt.BevelJoin) # ry roundJoin for irl
        stroker.setCapStyle(Qt.FlatCap)
        
        path = self.shape() 
        path.closeSubpath() # Often, .shape() -> an unclosed shape
        strokerPath = stroker.createStroke(path)
        expandedPath = path.united(strokerPath) #Unite the fillable areas of the paths into one consolidated path
        self._buffer = expandedPath.toFillPolygon()  # convert to a QPolygonF then to a QGPolygonItem.

    def sceneBuffer(self):
        return self._sceneBuffer
    def setSceneBuffer(self):
        self._sceneBuffer = self.mapToScene(self.buffer())

    def bufferedBounds(self):
        return self._bufferedBounds
    def setBufferedBounds(self):#, self._bufferDistance=None): # calulate and set new bounds. Bounds describes a bounding rectangle around a shape, in the form of a 4-tuple (xmin ymin xmax ymax), aka (left top right bottom). Bounds is borrowed from how the the python modules Shapely/rtree use bounds; bounds is not from Qt. calculate_bufferedBounds returns the bounds, buffered by self._bufferDistance(most likely = currently selected scene.traceWidth()). The bounds 4-tuple is used bt the rtree module to describe rectangles. Note that, because Qt considers pen_width in .boundingRect, I have to manually set a 0 width pen away from the default width-of-1 pen, else the buffered bounds will be .5 wider than supposed to.
        rect = self.boundingRect().adjusted(-self._bufferDistance,-self._bufferDistance, self._bufferDistance,self._bufferDistance)
        self._bufferedBounds = ( rect.left() , rect.top() , rect.right() , rect.bottom() ) 
    
    def sceneBufferedBounds(self):
        return self._sceneBufferedBounds
    def setSceneBufferedBounds(self):
        # print('BR:', self.boundingRect())
        rect = self.boundingRect().adjusted(-self._bufferDistance/2,-self._bufferDistance/2, self._bufferDistance, self._bufferDistance)
        # print('RECT', rect)
        bufferedBr = self.mapToScene(rect).boundingRect() # 
        # print('BUFFEREDBR:', bufferedBr)
        self._sceneBufferedBounds = ( bufferedBr.left() , bufferedBr.top() , bufferedBr.right() , bufferedBr.bottom() ) 
        # print('SET SCENE BUFFERED BOUNDS: ', self._sceneBufferedBounds)


    def netsBeneath(self): # Return list of all nets beneath this item Note current imp not enough bc no distinction between layers
        netsBeneath = set([self.net()])
        for item in self.scene().items(): 
            if not isinstance(item, ConnectivityItem): 
                continue 
            if self.connectsWithItem(item): 
                netsBeneath.add(item.net())
            print('NETSBENEATH:', netsBeneath)
        return netsBeneath
    
    # def resolveNets(self, nets): # Moved to utils Return True if a net is resolvable from given list of nets 
    #     nonNullNets = [net for net in nets if net != None] 
        
    #     if len(nonNullNets) == 0: # Then net was None, which is allowed
    #         return None 
              
    #     elif len(nonNullNets) == 1: 
    #         if (self.net() is not None) and (self.net() != nonNullNets[0]): # 
    #             print(f'UNRESOLVABLE NETS: { nonNullNets[0], self.net()}')
    #             return 'unresolved'
    #         else: 
    #             print('RESOLVED TO:', nonNullNets[0])
    #             return nonNullNets[0] 
            
    #     elif len(nonNullNets) >1 : 
    #         return 'unresolved'
        
        # elif isinstance(other, QPoint): # idt this is used
        #     if any( t == other for t in self.terminals() ): # Initial fast check to see if terminals perfectly align
        #         return True 
        #     elif self.contains(other): # (low cost?) check to see if point is within other
        #         return True 
        #     # elif self.collidesWithItem No such thing as cWI for a point
            

    # def connectedNets(self): 
    #     return self._connectedNets
    def nonNullNets(self):
        return self._nonNullNets

    def connectedNets(self):
        for child in self.childItems(): 
            self._connectedNets.extend(child.connectedNets())
            
        return self._connectedNets
    # def setConnectedNets(self):
        # self._connectedNets = defaultdict(list)
        # for copperItems in self.copperItems().values(): 
        #     for copperItem in copperItems:
        #         copperItem.setConnectedNets()
        #         for net, items in copperItem.connectedNets():
        #             self._connectedNets[net].extend(items)
        # self._nonNullNets = [net for net in self._connectedNets if not net is None]
        # print() 
                            
                    # 
    # def updateStuff(self): 
    #     for layer, copperItems in self.copperItems().items(): 
    #         for copperItem in copperItems: 
    #             copperItem.updateStuff()
            
    # def mousePressEvent(self, event): 
    #     self.offset = event.scenePos() - self.scenePos()
    #     super().mousePressEvent(event)
        
    # def mouseMoveEvent(self, event): #QGI.mmE moves all child items, so would call super() for that-- if we didn't need custom snapping behavior. And, still have to update rtrees & sceneBounds & sceneTerminals etc of all descendant Items
    #     # print()
    #     # print('COPPERITEMCONTAINER.MME')
    #     self.setPos(self.scene().snapToGrid(event.scenePos() - self.offset))
        


                
        # super().mouseMoveEvent(event) Do NOT call as we want custom snapToGrid behavior.
        
    # def sceneTerminals(self):#  
    #     return self._sceneTerminals
            
    # def sceneTerminal(self):
    #     return self._sceneTerminal 
    # def setSceneTerminal(self):
    #     self._sceneTerminal = self.scenePos() # (*self.scenePos().toTuple(), self.layer()) # (x, y, layer) 

    # def setSceneTerminals(self): 
        # self._sceneTerminals = []
        # print(f'{self}.COPPERITEMS():', self.copperItems())
        # for layer, copperItems in self.copperItems().items(): 
        #     for copperItem in copperItems :
        #         copperItem.setSceneTerminal()
        #         copperItem.setSceneTerminals()
        #         self._sceneTerminals.append(copperItem.sceneTerminal())
    
    # def layerItems(self): # Moved to FP
    #     return self._layerItems
    # def setLayerItems(self, layerItems): 
    #     self._layerItems = layerItems  
    # def addLayerItem(self, layerItem):
    #     # print()
    #     # print('LAYERITEM:', layerItem)
    #     self.layerItems()[layerItem.layer()].append(layerItem)
    # def removeLayerItem(self, layerItem):
    #     self.layerItems()[layerItem.layer()].remove(layerItem)
        
    # def boundingRect(self):
    #     return self.childrenBoundingRect() or QRectF()
    # def paint(self, painter, option, widget):
    #     pass 
 
# updateRtree()
# setSceneBuffer()
# setTerminals()
# setSceneBounds()  

    # def updateRtrees(self):# Update an existing entry in rtree
    #     self.removeFromRtrees() # rtree removal demands (id, bounds). Thus we must remove B4 .setSceneBufferedBounds()
    #     self.setSceneBufferedBounds()
    #     self.insertIntoRtrees()
        
    # def insertIntoRtrees(self):
    #     for layer in self.layers(): 
    #         self.scene().rtrees[layer].insert(self.id() , self.sceneBufferedBounds())
            
    # def removeFromRtrees(self): 
    #     for layer in self.layers(): 
    #         self.scene().rtrees[layer].delete(self.id() , self.sceneBufferedBounds())# rtree removal demands (id, bounds). Thus we must remove B4 .setSceneBufferedBounds()
    
    # def containsTerminal(self, terminal): # returns true if layers match and terminal pos is contained within shape. terminal: (layer:str, pos:QPoint)
    #     terminalPos = terminal['pos']
    #     terminalLayer = terminal['layer']
    #     if terminalLayer in self.layers(): 
    #         if self.contains(terminalPos): # QGraphicsItem.contains()
    #             return True 
    #     return False 
        

    # def setShowingLayers(self, layers): 

    #     for layer, layer_items in self.copperItems().items():
    #         if layer in layers: 
    #             for layer_item in layer_items: 
    #                 layer_item.show()
    #         else: 
    #             for layer_item in layer_items:
    #                 layer_item.hide()
            

    # def addLayer(self, layer):
    #     self._layers.append(layer)
    # def removeLayer(self, layer):
    #     self._layers.remove(layer)
          
    # def mousePressEvent(self, event):
    #     self.moveStart = event.scenePos()
    #     self.offset = event.scenePos() - self.scenePos() 
    #     super().mousePressEvent(event) # Does not prevent jumping bug # Note base implementation of mPE handles offsets while moving
                
    # def mouseMoveEvent(self, event):
    #     super().mouseMoveEvent(event)
    
    def hoverEnterEvent(self, event):
        self.setToolTip(f"Net: {self.net()}")
        return super().hoverEnterEvent(event)
    
    def hoverLeaveEvent(self, event):
        self.setToolTip("")
        super().hoverLeaveEvent(event)

# class ConnectivityRectItem(ConnectivityItem, QGraphicsRectItem): # Basically a doodle but with electrical connectivity; is made of copper
from AdjustableRect import AdjustableRect

class ConnectivityRectItem(ConnectivityItem, AdjustableRect): # Basically a doodle but with electrical connectivity; is made of copper. I actually don't know what you would want this for
    def __init__(self, layers, lineWidth, *args, **kwargs):
        super().__init__( layers, *args, **kwargs)

        self._lineWidth = lineWidth 

        self.setPen(QPen(Utils.layerColors[self.layers()[0]] , self._lineWidth))
        # print()
        # print('SELF.RECT:', self.rect())
        # for layer in self.layers(): 
        #     print('LAYER:', layer)
        #     rectItem = QGraphicsRectItem(self, self.rect())
        #     rectItem.setPen(QPen(Utils.layerColors[layer] , self._lineWidth))
    def sceneTerminals(self): # As a connectivityItem, We must implement sceneTerminals. Because there's not well defined endpoints for a rect, at least for now, there are no terminals, so return emptylist.
        return []


# from AdjustablePath import AdjustablePath 
# class ConnectivityPathItem(ConnectivityItem ,AdjustablePath):
    