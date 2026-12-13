from utils import * 
from LayersItem import * 
from Net import Net

class ConnectivityItem(LayersItem): # Base class of TR ZN VA PD & ConnectivityRectItem, etc. Not useful by itself
    # def __init__(self, layers, net, clearance, *args, **kwargs) # Should CI constructor deal with layers, net and clearance? Unsure
    def __init__(self, clearance, layers, *args, **kwargs): 
        self._clearance = clearance # setClearance Explicitly NOT called in constructor, b/c setClearance relies on board.scene()'s rtree, and item may not have a scene upon construction. 
        super().__init__(layers, *args, **kwargs)
        # self.takeOnNet          = Net() 
        self.takeOnNet          = None
        self._terminals             = None 
        self._nonNullNets           = None 
        # self._sceneTerminal         = None      # 3-Tuple (scenePosX,scenePosY,layer) 
        # self._sceneTerminals        = None      # self.terminals are point(s) on a pad, via, which are connectable. Ex TraceItem self.terminals are p1,p1. Via self.terminals are center aka origin, pad self.terminals are pad origin(NOT necessarily pad centroid, think solder bridge pads), and Footprint self.terminals are pads/vias contained in the footprint
        # self._stroker                = None      # QGraphicsPolygonItem representing item's shape, buffered by (mostLikely) scene.tracewidth
        # self._sceneStroker           = None      # A QPolygonF(?) representing item's shape, buffered by .bufferDistance(), in scene coordinates 
        self._bounds                = None      # A 4-tuple(left top right bottom). unbuffered. used by ... ?
        self._sceneBounds           = None      # A 4-tuple(left top right bottom), buffered by .bufferDistance(). Used in the rtree
        # self._bufferedBounds        = None      # A 4-tuple(left top right bottom) buffered by .bufferDistance(). local coordinates 
        # self._sceneBufferedBounds   = None      # ._bufferedBounds in scene coordinates
        self._id                    = None 
        self._clearanceBounds       = None
        self._net                   = None 
        
    def setPos(self, *args, **kwargs):
        super().setPos(*args, **kwargs) # Move to proposed position
        if self.scene():
            self.updateRtree() # Let the rtree know 

    def connections(self):
        """Returns a 2-tuple(legal:list , illegal:list). legal is a list of legally connected items. Illegal is a list of illegally connected items, aka short circuits aka shorts.
        Note return includes only immediate connections; this function is NOT recursive:  To get all items which connect to self, as well as all items which connect to those items, and all items which connect to those items, recursively, see connectionsRecursive.
        """
        print('CONNECTIONS:')
        legal = []
        illegal = [] 
        hitItems = self.queryRtrees()
        for hitItem in hitItems: 
            print('HITITEMS:', [hitItem for hitItem in hitItems if hitItem is not self])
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
    
    def connectionsRecursive(self):
        legal = [] 
        illegal = [] 
        visitedItems = []
        queue = [] 

        queue = [self]

        while queue: 
            item = queue.pop(0)
            
            if item in visitedItems:
                continue 
            visitedItems.append(item)

            hitItems = item.queryRtrees()
            for hitItem in hitItems:
            
                if hitItem in visitedItems:
                    continue

                connects, isLegal = item.connectsWithItem(hitItem)
                if connects: 
                    queue.append(hitItem) # Now we need to investigate hitItem for further connectioons
                    if isLegal: 
                        legal.append(hitItem)
                    if not isLegal:
                        illegal.append(hitItem) # If all I want to know is whether ANY recursive connections are illegal, this is where I should stop

        print('CONNECTIONSRECURSIVE:')
        print('LEGAL:', legal)
        print('ILLEGAL:', illegal)
        return legal, illegal
    
        
        
        
    def layerMatch(self, item):
        """Returns True if at least one of self's layers are equal to item's layers. If layers don't match, then there's no way two items connect."""
        layerMatch = False
        for layer in self.layers(): 
            for otherLayer in item.layers(): 
                if layer == otherLayer: 
                    layerMatch = True                 
                    print('LAYERS MATCH UP')
        return layerMatch 
    
    def connectsWithItem(self, item):
        # err connects is always False
        """returns a 2-tuple(connects:bool , isLegal:bool). connects is a bool indicating whether or not self and item are electrically connected, and isLegal is a bool indicating whether the connection is legal or illegal. 
        Electrical connections are determined by comparing layers and doing collision tests. If two items have a layer in common, and they collide, then they are connected. 
        Legality of connections is determined by comoparing the nets of the items. If nets are the same, the connection is legal. If nets are different, the connection is illegal, aka a short circuit or short.
        Note degenerate cases, such as if item is not a ConnectivityItem, will return (False,False)
        """       
        connects = False 
        isLegal = False 
        print()
        if not isinstance(item, ConnectivityItem): # I THINK its fine to just return False False for degenerate cases 
            print('NOT A CONNECTIVITY ITEM')
            return connects, isLegal

# Ensure layers match
        if not self.layerMatch(item):
            return connects, isLegal
        
# Check if any terminals are equal 
        print('SELF.SCENETERMINALS:', self.sceneTerminals())
        print('ITEM.SCENETERMINALS:', item.sceneTerminals())
        print('ITEM IS SELF:', item is self) #This is reading as true half the time...
        
        for t in self.sceneTerminals(): # Try cheap check: do terminal exact positions match 
            # print("SELF:", self)
            # print('SELF.SCENETERMINALS():', self.sceneTerminals())
            if any(t == otherTerminal for otherTerminal in item.sceneTerminals()): 
                connects = True
                print('TERMINALS MATCH EXACTLY')
                if self.isJoinableWith(item):
                    isLegal = True 
                return connects , isLegal 
                
# Check if self contains any itemTerminal
        for otherTerminal in item.sceneTerminals(): # Try cheap-ish check: does shape contain termianal
            if self.contains(otherTerminal): 
                print('TERMINALS CONTAINED WITHIN OTHER')
                connects = True
                if self.isJoinableWith(item):
                    isLegal = True 
                return connects, isLegal 
            
# Check if item contains any selfTerminal
        for terminal in self.sceneTerminals():
            if item.contains(terminal):
                print('TERMINALS CONTAINED WITHIN OTHER')
                connects = True
                if self.isJoinableWith(item):
                    isLegal = True 
                return connects, isLegal
            
# Check if the shapes collide. Goes last b/c expensive
        print('TESTING COLLISION: SELF:', self, 'ITEM:', item)
        
        if self.collidesWithItem(item): 
            print('ITEMS COLLIDE')
            connects = True 
            if self.isJoinableWith(item): # If they connect, have None nets take on the nonNone connected net, if applicable
                isLegal=True
                
        return connects, isLegal 
        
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

    def illegalClearanceIntrusions(self):
        """Returns a list of illegal clearance collisions 
        """
        illegals = [] 
        hitItems = self.queryRtrees()
        for hitItem in hitItems: 
            if hitItem == self: 
                continue 
            # intrudes , isLegal = self.clearanceIntrusionWithItem(hitItem)
            if self.illegalClearanceIntrusionWithItem(hitItem):
                illegals.append(hitItem)
        return illegals

    def illegalClearanceIntrusionWithItem(self, item):
        """Returns True if there is an illegal clearance intrusion with item, else returns False. 
        I think this saves compute(Q: ever significant?) bc can skip collision testing of items of same net
        """
        if not isinstance(item, ConnectivityItem):
            return False

        layerMatch = False 
        for layer in self.layers(): 
            for otherLayer in item.layers(): 
                if layer == otherLayer: 
                    layerMatch = True 

        if not layerMatch: 
            return False 

        if self.isJoinableWith(item):
            return False # If they are joinable, clearance Intrusions are legal 
    
        if self.collidesWithItem(self, item, clearance = max(self.clearance, item.clearance())):
            return True 

        return False 
        

        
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


# Some verbiage: The following words have specific meaning in Saura:      
# Collision: Used by Qt. Do two shapes collide. Accounts not for electrical properties like layer, or net, or clearance. Default, Qt collision functions test collision on the paths returned by .shape. Paths approximate arcs as bezier curves, and bezier curves as segments. Reimplement to do 'true' collision testing.
# Connect:Not in Qt. Do two shapes on the scene electrically connect, based on collision checking, and layers. Two items that connect could be ok, or they could be a short circuit. 
# Short: Not in Qt . Do two shapes on the scene electrically connect, when they shouldn't. Based on connections, and net.  (aka net collision)
# Clearance Violation: Used by Saura. Does two items have a clearance violation. Cant think of a better name. 
# Obstructing/Blocking/Interfering/trespass/Incursion/Infringe/Impinge/Intrude/ClearanceViolating/Invasion/
        
    def mousePressEvent(self, event): 
        print('CONNECTIVITYITEM.MPE')
        self._offset = event.scenePos() - self.scenePos()
        super().mousePressEvent(event)
        
    def mouseMoveEvent(self, event): 
        print()
        print('CONNECTIVITYITEM.MME')
        if (event.buttons() & Qt.MouseButton.LeftButton ) and (self.flags() & QGraphicsItem.GraphicsItemFlag.ItemIsMovable): # Only move if the item is movable, and the mouse left button is clicked. https://github.com/qt/qtbase/blob/dev/src/widgets/graphicsview/qgraphicsitem.cpp if ((event->buttons() & Qt::LeftButton) && (flags() & ItemIsMovable)) {
            pos = self.scene().snapToGrid(event.scenePos() - self._offset )
            self.tentativeMove(pos, event) # Try to move to pos, as long as we detect no net collisions  
        
    def tentativeMove(self, pos, event): # Move here but move back if there are obstructions # This implementation really only suits via&zone. trace don't move like them, and pad never mouseMoves. 
        print()
        print('TENTATIVEMOVE')
        self._previousPos = self.scenePos()  # Save the previous position
        
        self.setPos(pos) # Move to proposed position ( Know we may have to undo this if move is illegal )
        
        legal, illegal = self.connections() 
        print('LEGAL:', legal)
        print('ILLEGAL:', illegal)
# Fine movement if user is holding ctrl
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier: # If ctrl is held:
            print('CTRL HELD')
            if illegal: # revert
                self.setPos(self._previousPos)
# # Normal movement
        else: # If control is NOT held, normal, snap to other connectivityItems
            print('CTRL NOT HELD')
            if (illegal) and (not legal): #revert
                self.setPos(self._previousPos)
                
            elif legal: # If snap targets found, sort legal, then snap to nearest 
                # for l in legal: 
                    # print('L:', l)
                    # print('NEARESTSNAP(EVENT.SCENEPOS()):', l.nearestSnap(event.scenePos()))
                    
                legal.sort(key = lambda l: Utils.distance(l.nearestSnap(event.scenePos()) , event.scenePos()))
                self.setPos(legal[0].nearestSnap(event.scenePos()))
                # But revert if there are illegals @snapPos. Involves checking connections 
                legal , illegal = self.connections()
                if illegal:
                    self.setPos(self._previousPos)
            
                
    def mouseReleaseEvent(self, event): # NOTE Something about this function causes kernel crash upon completing laying of trace.
        print('CONNECTIVITYITEM.MRE')
        legal, illegal = self.connectionsRecursive() # No crash
        if illegal: 
            print('PROBLEM: WE ARE NOT SUPPOSED TO BE ABLE TO MOVE ANYWHERE ILLEGAL YET WE DID')
            # raise ValueError('WE ARE NOT SUPPOSED TO BE ABLE TO MOVE ANYWHERE ILLEGAL YET WE DID')# RAISE CRASHES KERNEL!!!
        else: 
            nets = set( [self.net()] )
            for connection in legal: 
                nets.add(connection.net())


            if None in nets: # Then we have a chance to resolve the None net(s)
                nonNoneNets = [ net for net in nets if net is not None ]
                if len(nonNoneNets) == 1: # Then the None net resolves to nonNoneNets[0]. And 
                    print()
                    print('NONNONENETS:', nonNoneNets)
                    for connection in legal: 
                        if connection.net() == None: 
                            connection.setNet(nonNoneNets[0]) 
                            # We had to iterate over legal twice. The first time to look at all the nets in legal, so we could see if any were None, and there was another net that the None net could resolve to. Then a second time, to reassign the None net to a nonNone net. 
                # else: 
                #     raise ValueError('len(nonNoneNets) is expected to be 1 here but is > 1')
                print('PROBLEM: len(nonNoneNets) is expected to be 1 here but is > 1')
                
        super().mouseReleaseEvent(event) 
        

    def sceneBounds(self):
        return self._sceneBounds
    def setSceneBounds(self): 
        rect =self.mapToScene(self.boundingRect()).boundingRect()
        self._sceneBounds = ( rect.left() , rect.top() , rect.right() , rect.bottom() ) 
        # print('SET SCENE BOUNDS: ', self._sceneBounds)


    # def setSceneTerminals(self): # Note Connectivity(Rect,Ellipse, etc)Items have no sceneTerminals. Most other classes reimplement this function.
    #     return None 
    #     # r = self.boundingRect() mapped to scene 
        


    def net(self):
        return self._net     
    def setNet(self, net):
        self._net = net 

    def nearestTerminal(self, point): # Returns nearest terminal to point, point is in scene coordinates. If two or more terminals are equidistant to point, will return just one of these terminals
        if len(self.sceneTerminals()) ==1: 
            return self.sceneTerminals()[0]
        elif len(self.sceneTerminals()) > 1: 
            return sorted(self.sceneTerminals() , key = lambda t : Utils.distance(t , point))[0]

    def queryRtrees(self):
        """query self.scene().rtrees for self.clearanceBounds() at each layer in self.layers """
        # print('self.SceneBufferedBounds():', self.sceneBufferedBounds())
        hitIds = [] 
        for layer in self.layers(): 
            # hitIds.extend( self.scene().rtrees[layer].intersection(self.sceneBufferedBounds()) )
            hitIds.extend( self.scene().rtrees[layer].intersection(self.clearanceBounds()) )
        # print(f'HIT {len(hitIds)} ITEMS')
        hitItems = [self.scene().ids[hitId] for hitId in hitIds]
        return hitItems
            
    def insertIntoRtree(self): 
        for layer in self.layers(): 
            # self.scene().rtrees[layer].insert(self.id() , self.sceneBufferedBounds()) #OBSOLETE
            self.scene().rtrees[layer].insert(self.id() , self.clearanceBounds())


    def itemType(self):
        return self._itemType
    
    def net(self):
        return self._net 
    def setNet(self, net):
        self._net = net
      
    def setBufferDistance(self, bufferDistance): # Upon construction, item may not have a scene, thus it cannot know scene.traceWidth aka bufferDistance, thus we must wait until item is added to scene to implement buffer functions. 
        self._bufferDistance = bufferDistance 
        # self.setStroker()
        # print('BUFFER:', self.buffer())
        # self.setSceneStroker() 
        # print('SETSCENEBUFFER')
        # self.setBufferedBounds() # OBSOLETE Must have bounds to insert into rtree ( Would do this in constructor, except requires bufferWidth, which is taken from scene)
        # self.setSceneBufferedBounds() #obsolete
        
    # def insertIntoRtree(self):
    #     self.scene().rtrees[self.layer()].insert(self.id() , self.sceneBufferedBounds())
        
    def removeFromRtree(self):
        for layer in self.layers(): 
            self.scene().rtrees[layer].delete(self.id() , self.clearanceBounds())
            # print('ID:', self.id() )
            # print('SBB:', self.sceneBufferedBounds())
            # self.scene().rtrees[layer].delete(self.id() , self.sceneBufferedBounds()) # OBSOLETE
        
    def updateRtree(self): # Update existing entry in rtree
        self.removeFromRtree() # rtree removal demands (id, bounds). Thus we must remove B4 .setSceneBufferedBounds()
        # self.setSceneBufferedBounds() # OBSOLETE
        self.setClearanceBounds()
        self.insertIntoRtree()

    def clearance(self):
        return self._clearance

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
        

    

        
    # def stroker(self):
    #     return self._stroker
    # def setStroker(self):#, bufferDistance = None): 
    #     """Stroker is a piecewise approx inflation of this shape. Uses QPainterPathStroker. It is a buffer, but not named that, bc buffer is used by Saura for 'true' inflation"""
            
    #     stroker = QPainterPathStroker()
    #     stroker.setWidth(self._bufferDistance)
    #     stroker.setJoinStyle(Qt.BevelJoin) # ry roundJoin for irl
    #     stroker.setCapStyle(Qt.FlatCap)
        
    #     path = self.shape() 
    #     path.closeSubpath() # Often, .shape() -> an unclosed shape
    #     strokerPath = stroker.createStroke(path)
    #     expandedPath = path.united(strokerPath) #Unite the fillable areas of the paths into one consolidated path
    #     self._stroker = expandedPath.toFillPolygon()  # convert to a QPolygonF then to a QGPolygonItem.

    # def sceneStroker(self): # OBSOLETE
    #     return self._sceneStroker
    # def setSceneStroker(self):
    #     self._sceneStroker = self.mapToScene(self.stroker())


    # def bufferedBounds(self): # OBSOLETE
    #     return self._bufferedBounds
    # def setBufferedBounds(self):#, self._bufferDistance=None): # calulate and set new bounds. Bounds describes a bounding rectangle around a shape, in the form of a 4-tuple (xmin ymin xmax ymax), aka (left top right bottom). Bounds is borrowed from how the the python modules Shapely/rtree use bounds; bounds is not from Qt. calculate_bufferedBounds returns the bounds, buffered by self._bufferDistance(most likely = currently selected scene.traceWidth()). The bounds 4-tuple is used bt the rtree module to describe rectangles. Note that, because Qt considers pen_width in .boundingRect, I have to manually set a 0 width pen away from the default width-of-1 pen, else the buffered bounds will be .5 wider than supposed to.
    #     rect = self.boundingRect().adjusted(-self._bufferDistance,-self._bufferDistance, self._bufferDistance,self._bufferDistance)
    #     self._bufferedBounds = ( rect.left() , rect.top() , rect.right() , rect.bottom() ) 
    
    # def sceneBufferedBounds(self): # OBSOLETE
    #     return self._sceneBufferedBounds
    # def setSceneBufferedBounds(self):
    #     # print('BR:', self.boundingRect())
    #     rect = self.boundingRect().adjusted(-self._bufferDistance/2,-self._bufferDistance/2, self._bufferDistance, self._bufferDistance)
    #     # print('RECT', rect)
    #     bufferedBr = self.mapToScene(rect).boundingRect() # 
    #     # print('BUFFEREDBR:', bufferedBr)
    #     self._sceneBufferedBounds = ( bufferedBr.left() , bufferedBr.top() , bufferedBr.right() , bufferedBr.bottom() ) 
    #     # print('SET SCENE BUFFERED BOUNDS: ', self._sceneBufferedBounds)

    def clearanceBounds(self):
        """ Returns a 4-tuple (minX, minY, maxX, maxY) aka (left top right bottom). minY and maxY are top and bottom respectively b/c Qt's positive Y is screen downwards.
        The rtree accepts this 4-tuple, along with an item id, to store spatial info for this item. 
        Note that we must update clearance bounds manually, for the old clearance bounds are required to delete this item from the rtree. We can only update the clearanceBounds after we know we don't need to delete this item from the rtree
        """
        return self._clearanceBounds 


    def setClearance(self, clearance):
        self.removeFromRtree()
        self._clearance = clearance 
        self.setClearanceBounds()
        self.insertIntoRtree()
        
    def setClearanceBounds(self):
        rect = self.boundingRect().adjusted(-self.clearance()/2,-self.clearance()/2, self.clearance(), self.clearance())
        sceneRect = self.mapToScene(rect).boundingRect()
        self._clearanceBounds = (sceneRect.left() , sceneRect.top() , sceneRect.right() , sceneRect.bottom() ) 

    def resolveNoneNets(self, nets): # Keeping in mind that we only move where legal: If self's net is None, or self moved over an item(s) whose net is None, upon mouseRelease, items can take on a nonNone net

        nets = self.netsBeneath()
        nonNoneNets = [net for net in nets if not net is None] 
        
        if len(nonNoneNets) == 0: # Then the only net was None, which is allowed
            return 
                
        elif len(nonNoneNets) == 1: 

            if ( self.net() is not None) and (self.net() != nonNoneNets[0]): # If self.net() is something, but we found another net,  that is unresolvable
                print(f'UNRESOLVABLE NETS: { nonNoneNets[0], self.net()}')
                return 'unresolvable'
            else: 
                print('RESOLVED TO:', nonNoneNets[0])
                return nonNoneNets[0] 
            
        elif len(nonNoneNets) >1 : 
            print(f'UNRESOLVABLE NETS: { *nonNoneNets, self.net()}')
            return 'unresolvable'
     
            self.takeOnNet = self.resolvedNet
        self.takeOnNet = self.resolveNets(self.netsBeneath())  
        if self.takeOnNet is not None:
            self.setNet(self.takeOnNet)
        
    def netsBeneath(self): 
        """Returns a set of all nets electrically connected to this item """
        # legal, illegal = self.connections()
        # if illegal
        netsBeneath = set([self.net()])
        for item in self.scene().items(): 
            if not isinstance(item, ConnectivityItem): 
                continue 
            if item is self: 
                continue 
            if not self.layerMatch(item): # Two items cannot connect if they are not on the same layer 
                continue 
            connects , isLegal = self.connectsWithItem(item)
            if connects:
                print('CONNECTION BETWEEN:', self, 'AND', item)
                netsBeneath.add(item.net())
                if not isLegal: 
                    print('PROBLEM: CONNECTION IS ILLEGAL/THIS IS A SHORT')
            print('NETSBENEATH:', netsBeneath)
        return netsBeneath
    
    # def resolveNets(self, nets): # Moved to utils Return True if a net is resolvable from given list of nets 
    #     nonNullNets = [net for net in nets if net != None] 
        
    #     if len(nonNullNets) == 0: # Then net was None, which is allowed
    #         return None 
              
    #     elif len(nonNullNets) == 1: 
    #         if (self.net() is not None) and (self.net() != nonNullNets[0]): # 
    #             print(f'UNRESOLVABLE NETS: { nonNullNets[0], self.net()}')
    #             return 'unresolvable'
    #         else: 
    #             print('RESOLVED TO:', nonNullNets[0])
    #             return nonNullNets[0] 
            
    #     elif len(nonNullNets) >1 : 
    #         return 'unresolvable'
        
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
    # def sceneTerminals(self): # As a connectivityItem, We must implement sceneTerminals. Because there's not well defined endpoints for a rect, at least for now, there are no terminals, so return emptylist.
    #     return []


# from AdjustablePath import AdjustablePath 
# class ConnectivityPathItem(ConnectivityItem ,AdjustablePath):
    