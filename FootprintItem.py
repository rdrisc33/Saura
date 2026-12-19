import lxml.etree as etree
from utils import *
from Reference import Reference 
from LayersItem import LayersItem
from ConnectivityItem import ConnectivityItem
from Net import Net
from NonConnectivityItem import *
from CourtyardItem import CourtyardItem
from ClearanceVisualizerItem import ClearanceVisualizerItem
# from Component import Component


# class Polygon():
#     def __init__(self, elem, parent):
#         super().__init__(elem, parent)
        
#         points_str = elem.get('points')
#         points = [ list(map(float , pt.split(','))) for pt in points_str.split() ] # get a list of lists from a string
#         points = [QPointF(pt[0] , pt[1]) for pt in points] # Make points into QPointFs
#         polygon = QGraphicsPolygonItem( points, parent=self) # Create polygon item
#         polygon.setPen(QPen(Qt.GlobalColor.darkYellow , 0))
#         self.setChildItem(polygon)

    

# Items are stacked according to zValue, then insertion order. Default zValue is 0. 
class FootprintItem(Reference, QGraphicsItem):
    font = footprint_font


    def __init__(self, referenceDesignator, referenceNumber, file, layer = "F.Cu"): # Note 'layer' argument: Footprints tend to (always?) exist on either F.Cu or B.Cu. (Don't think dual sided footprints exist nor would be supported by any pcb manufacture ). However , BoardItems take a 'layers' argument
        super().__init__(referenceDesignator=referenceDesignator, referenceNumber=referenceNumber) 
        # print('FOOTPRINTITEM.INIT')
        self._file = None 
        self._layer = None 
        self._courtyard = None 
        self._courtyardBounds = None 
        self._courtyardPathItem = None 
        self._nets = None 
        # self._copperItems = defaultdict(list)
        # self._layerItems = None 
        
        self.setFile(file)
        self.setLayer(layer)
        
        # self._referenceItem = LayersSimpleTextItem(self.layer(), self.reference(), self)
        self._referenceItem = QGraphicsSimpleTextItem(self.reference(), self)
        self._referenceItem.setZValue(2)
        self._referenceItem.setBrush(QColor(0,0,0, 100))
        self._referenceItem.setFont(Utils.footprintFont)

        self._pads = []
        self.courtyard = defaultdict(list)
        
        # self.terminal_items = set() # A set of items(think pads) whose origin makes for connection points: In a footprint, pads are what you connect to
        self.drawGraphics()
        
        self.generateCourtyardPath(self.courtyard)

        self.setNets()
        
        self.nameItem = QGraphicsSimpleTextItem("", self)
        # self.nameItem = LayersSimpleTextItem(self.layer(), "", self)
        self.nameItem.setFont(self.font)
        self.nameItem.setZValue(20)
        self.setFlags(QGraphicsItem.GraphicsItemFlag.ItemIsMovable | QGraphicsItem.ItemIsSelectable)
        # print('FOOTPRINTITEM CREATED') 
        # print('FOOTPRINTITEM.COPPERITEMS:', self.copperItems()) # {'F.Cu': [<FootprintItem.PadItem(0x21be98e6b00, parent=0x21be98e6a00, pos=0,0) at 0x0000021BE7617FC0>, <FootprintItem.PadItem(0x21be98e7400, parent=0x21be98e76c0, pos=0,0) at 0x0000021BE8493D00>], 'F.Paste': [<FootprintItem.PadItem(0x21be98e7740, parent=0x21be98e6a00, pos=0,0) at 0x0000021BE8493800>, <FootprintItem.PadItem(0x21be98e7440, parent=0x21be98e76c0, pos=0,0) at 0x0000021BE8493FC0>], 'F.Mask': [<FootprintItem.PadItem(0x21be98e7380, parent=0x21be98e6a00, pos=0,0) at 0x0000021BE8493A40>, <FootprintItem.PadItem(0x21be98e7b80, parent=0x21be98e76c0, pos=0,0) at 0x0000021BE84A0200>]})

    # NOTE FP collision is by courtyard not individual pads
    def mouseMoveEvent(self, event): #QGI.mmE default moves all child items, so would call super() for that-- if we didn't need custom snapping behavior. And, still have to update rtrees & sceneBounds & sceneTerminals etc of all descendant Items # Note that when parent footprint gets a moveEvent, parent footprint does NOT send that event to children# QGI.mmE moves all decendant items,but we need custom snapping behavior, so can't just call super(), AND still have to update rtrees & bounds of all descendant Items
        print()
        print('FOOTPRINTITEM.MME')
        
        # ToDo: fill courtyard red alpha based on self.courtyardPath

        self.setPos(self.scene().snapToGrid(event.scenePos() - self.offset))
        self.collidingCourtyards()
        # Note Fp Turning red happens in CourtyardItem.paint() Actually that didnt meet my needs so now scene will track who is colliding 
            
        for child in self.childItems():
            if not isinstance( child, ConnectivityItem):
                continue 
            child.updateRtree()
            # child.setSceneBounds()
            # child.setSceneStroker()
            # child.setSceneTerminals()

        # When footprint moves, need to update ratsnest. How do I run MainWindow.updateRatsnest from here? A: signals and slots. As QObjects have sig/slots, and QGraphicsItems are not Qobjects, we would need to subclass QObject to use signals/slots... (Ended up emitting signal if scene.mouseGrabber is FootprintItem)
        # self.moved.emit()
        
    def collidingCourtyards(self, verbose=False): 
    # def collidingCourtyards(self, footprint=None, verbose=False): 
        """return footprints whose courtyards collide with self's courtyard. """
        
        if not self.scene(): 
            print('THIS FOOTPRINT HAS NO SCENE AS SUCH CANNOT USE COLLIDINGCOURTYARDS')
            return []
        
        # First, implement 'Footprints stop being red once you stop moving them' behavior. This is accomplished by setting NoBrush on all previously-accrued footprints, then clearing the set(same thing also happens in mouseReleaseEvent)
        for footprint in self.scene()._collidingCourtyards: 
            footprint.courtyardPathItem().setBrush(Qt.NoBrush)
        self.scene()._collidingCourtyards.clear() 
        # Then, find all the current collisions
        
        if self.courtyardPathItem():
            collidingFootprints = [item for item in self.scene().items(self.mapToScene(self.courtyardPathItem().boundingRect())) if isinstance(item, FootprintItem) and ( item is not self)]
            if verbose:
                print('COLLIDINGFOOTPRINTS:', len(collidingFootprints), collidingFootprints)
            for collidingFootprint in collidingFootprints: 
                if collidingFootprint.courtyardPathItem():
                    if self.courtyardPathItem().collidesWithItem(collidingFootprint.courtyardPathItem()):
                        if verbose:
                            print('CPI COLLISION')
                        self.scene()._collidingCourtyards.add(self)
                        self.scene()._collidingCourtyards.add(collidingFootprint)              

        if verbose: 
            print()
            print('THESE FOOTPRINTS HAVE COLLIDING COURTYARDS:',len(self.scene()._collidingCourtyards), list(self.scene()._collidingCourtyards))

        for footprint in self.scene()._collidingCourtyards:
            redAlpha = QColor(255,0,0,65)
            footprint.courtyardPathItem().setBrush(redAlpha)    
            
    # def collidingCourtyardItems(self): 
    #     """Analogous to QGraphicsScene.collidingItems(). Returns any courtyardItems colliding with 'footprint'"""
    #     collidingCourtyardItems = [] 

    #     layer = None 
    #     if self.layer() == 'F.Cu': 
    #         layer = 'Front'
    #     elif self.layer() == 'B.Cu':
    #         layer = 'Back'

    #     print('LAYER:', layer)
    #     if not layer: 
    #         print()
    #         print('DETECTED NO LAYER FOR FOOTPRINT:', self)
    #         return 
        
    #     if self.courtyardPathItem():
    #         print('SELF HAS CPI')
    #         # print(self.scene().courtyardItems[layer])
    #         for cydItem in self.scene().courtyardItems[layer]: 
    #             print('CYDITEM:', cydItem)
                
    #             if cydItem.parentItem() is self: 
    #                 print('PARENTITEM IS SELF, SKIPPING')
    #                 continue 

            
    #             if self.courtyardPathItem().collidesWithItem(cydItem): #Guess  I don't understand how collidesWithItem works...
                    
    #                 print('COURTYARDS COLLIDE')
    #                 collidingCourtyardItems.append(cydItem)
    #             else: 
    #                 print('No Collision')    
    #     return collidingCourtyardItems 

    def mouseReleaseEvent(self, event): 
        super().mouseReleaseEvent(event)
        
        for footprint in self.scene()._collidingCourtyards: # Need to clear  set colliding courtyards to NoBrush then clear self._collidingCourtyards on mouseReleaseEvent
            footprint.courtyardPathItem().setBrush(Qt.NoBrush)
        self.scene()._collidingCourtyards.clear()
        
    def courtyardPathItem(self):
        """A CourtyardItem representing this footprint's courtyard"""
        return self._courtyardPathItem
    
    def setCourtyardPathItem(self, courtyardPathItem): 
        self._courtyardPathItem = courtyardPathItem
        
    # def courtyardBounds(self): 
    #     r = self.mapToScene(self.courtyardPath.boundingRect()).boundingRect()
    #     print()
    #     print('R:', r)
    #     self._courtyardBounds = ( r.left() , r.top() , r.right() , r.bottom()) # Shapely .bounds: (minx, miny, maxx, maxy) aka qt left top right bottom. miny is top / maxy is bottom because of qts flipped y axis
    #     return self._courtyardBounds
    # def setCourtyardBounds(self):
        # r = self.mapToScene(self.courtyardPath.boundingRect()).boundingRect()
        # print()
        # print('R:', r)
        # self._courtyardBounds = ( r.left() , r.top() , r.right() , r.bottom()) # Shapely .bounds: (minx, miny, maxx, maxy) aka qt left top right bottom. miny is top / maxy is bottom because of qts flipped y axis

    def showLayer(self, layer): 
        pass 
    def hideLayer(self, layer): 
        pass

    def mousePressEvent(self, event): 
        self.offset = event.scenePos() - self.scenePos()
        super().mousePressEvent(event)











    def nets(self):
        # print('FOOTPRINTITEM.COPPERITEMS():', self.copperItems()) # FOOTPRINTITEM.COPPERITEMS(): defaultdict(<class 'list'>, {})
        return self._nets 
    
    def setNets(self):
        self._nets = set()
        # print('FOOTPRINT CHILDITEMSATHAT ARE CONNECTIVITYITEMS:')
        for childItem in self.childItems(): 
            if not isinstance(childItem, ConnectivityItem):
                continue 
            print(childItem)
            self._nets.add(childItem.net())
            
        if None in self._nets: 
            self._nets.remove(None)
            
        self._nets = list(self._nets)
        # self._nets = set()
        # for copperItems in self.copperItems().values(): 
        #     print('COPPERITEMS:', copperItems)
        #     for copperItem in copperItems: 
        #         print('COPPERITEM.NET():', copperItem.net())
        #         self._nets.add(copperItem.net())
                
# need a system for assigning nets 
# also need to know if CuIC or CuI that means more

    def updateRtrees(self): 
        for childItem in self.childItems(): 
            if not isinstance(childItem, ConnectivityItem): 
                continue
            childItem.updateRtree()
            # childItem.updateRtrees()
        # for pad in self.pads():
        #     pad.updateRtrees()
                      


        
    def sceneTerminalsOnNet(self, net):
        terminals = []
        for pad in self.pads(): 
            if pad.net() == net: 
                terminals.append(pad.sceneTerminal())
    
    def file(self):
        return self._file 
    def setFile(self, file):
        self._file = file
    def layer(self):
        return self._layer 
    def setLayer(self, layer):
        self._layer =  layer
    
    def boundingRect(self):
        return self.childrenBoundingRect() or QRectF()
    
    def paint(self, painter, option, widget):
        pass # ChildItems draw themselves
    
    def mirror(self): # 
        pass 

    def pads(self):
        return self._pads 
    


    # def terminals(self): # NOTE 'terminal' is place where traces connect, which is the job of pads, NOT FP. thus fp has  .terminals().
    
    def drawGraphics(self):
        
        root = etree.parse(self.file()).getroot() # lxml.parse returns an Elementroot as opposed to an Element. Use ET.getroot() to get the root elem.
        self.name = root.attrib.get('name')
        # if self.name: 
        #     self.nameItem.setText(self.name)
            
        # pad_elems = root.findall('pad')                            #
        line_elems = root.findall('line')                            #
        arc_elems = root.findall('arc')                              #
        circle_elems =root.findall('circle')    
        polygon_elems =root.findall('polygon')                       #
        # Not yet supported:
        # texts =root.findall('text')                              #
        # text_boxes =root.findall('text_box')                      #
        # rects =root.findall('rect')                              #
        # quad_bez_curve =root.findall('quad_bez_curve')          #
        # keep_out_zone =root.findall('keep_out_zone')            #
        # model =root.findall('model')   
        # print()                         #
        # print("MYFOOTPRINTITEM SELF:", type(self), self)
        
        for pad_elem in root.findall('pad') : 
            # print('PAD_ELEM:', pad_elem)
            # p = PadItem(pad_elem, self) 
            pad = Pad.fromElem(pad_elem, self) # A pad parented on self, this footprint
            # for layer in pad.layers(): 
            #     if layer in Utils.CopperLayers: # Pads also appear on the mask and silks layers, but we can ignore those as copperItems
            #         self.addCopperItem(layer, pad )
            self.pads().append(pad)# Note if p is not referenced by anything, p will be garbage collected; deallocated; deleted. When p is deallocated, its childrenItems are, too, so no more pads. To avoid this, maintain a reference to p; put p in a list
            pad.setZValue(1) 
            net= pad.parentItem().reference() + '_' + pad.name# Ex 'C3_1' 
            # net.setPriority(Utils.NetPriority.Pad)
            pad.setNet(net)
        
        for line in line_elems: 
            x1 = float(line.get('x1')) 
            y1 = float(line.get('y1')) 
            x2 = float(line.get('x2')) 
            y2 = float(line.get('y2')) 
            
    
            stroke_width = float(line.get('stroke_width', 0))
            stroke_width = .1 # For debugging
    
            layer = line.get('layer')
            if layer:
                # print('LAYER:', layer)
                if layer not in Utils.copperLayers:
                    lineItem = NonConnectivityLineItem( [layer] , x1,y1,x2,y2, parent=self)
                    # print('LINEITEM:', lineItem)
                    # print('STROKEWIDTH:', stroke_width)

                    lineItem.setPen(QPen(Utils.layerColors[layer] , stroke_width))


                if 'crtyd' in layer.lower(): 
                    self.courtyard['lines'].append(QLineF(x1,y1,x2,y2))# Line objects must change to polygons, bc polygons have area which can be used to detect courtyard overlaps. This raises the challenge of knowing which lines form closed shapes. Also, a closed shape could be made of lines, and arcs, and bezier curves.




                    
                    
                    
                # lineItem = QGraphicsLineItem(x1, y1, x2, y2, self)
                # lineItem.setPen(QPen(Utils.layerColors[layer] , stroke_width))
    

    def generateCourtyardPath(self, courtyard, verbose = False): 
        
        def createGraph( courtyard, verbose=False): # represent courtyard geometry with a graph
            G = nx.Graph()

            for line in courtyard['lines']: 
                p1,p2 = line.p1().toTuple() , line.p2().toTuple()
                G.add_edge(p1  , p2    , geometryType=Utils.GeometryTypes.Line           , geometry=(p1, p2))
            # for bez in courtyard['curves']:  # Not supported 
            #     G.add_edge(bez[0]   , bez[3]     , geometryType= Utils.GeometryTypes.Curve         , geometry = bez)
            # for arc in courtyard['arcs']:     # Not supported
            #     G.add_edge(arc[0]   , arc[2]     , geometryType = Utils.GeometryTypes.Arc          , geometry = arc)
            if verbose: 
                print('EDGES:',  type(G.edges)  , G.edges)
                print('NODES:',  type(G.nodes)  , G.nodes(data=True))
                print('ADJ:',    type(G.adj)    , G.adj) # The third dict is the node? attribute dictionary
            return G

        def createClosedPaths(G, verbose=False ): # Given graph G, detect any closed shapes, and represent them with a QPainterPath. open shapes are ignored. 
            components = list(nx.connected_components(G))
            if verbose: 
                print('COMPONENTS:', len(components), components)
            subgraphs = [G.subgraph(component).copy() for component in components]
            # eulerian_circuits = [list(nx.eulerian_circuit(subgraph)) for subgraph in subgraphs]

            from PySide6.QtGui import QPainterPath
            path = QPainterPath()

            for subgraph in subgraphs: 
                if verbose: 
                    print()
                    print('SUBGRAPH:')
                    print('EDGES:',  type(G.edges)  , G.edges(data=True))
                    print('NODES:',  type(G.nodes)  , G.nodes)
                    print('ADJ:',    type(G.adj)    , G.adj) # The third dict is the edge attribute dictionary
                subpath = QPainterPath()
                if not nx.is_eulerian(G):
                    continue
                eulerian_circuit=list(nx.eulerian_circuit(subgraph))
                if verbose: 
                    print('EULERIAN_CIRCUIT:', list(eulerian_circuit))

                start = eulerian_circuit[0][0]
                if verbose: 
                    print('START:', start)
                subpath.moveTo(QPointF(*start))
                
                for edge in eulerian_circuit:
                    # print('EULERIANCCTEDGE:', edge)
                    
                    geometry = subgraph.edges[edge]['geometry']
                    geometryType = subgraph.edges[edge]['geometryType']
                    
                    if geometryType == Utils.GeometryTypes.Line: 
                        subpath.lineTo(QPointF(*edge[1]))
                    elif geometryType == Utils.GeometryTypes.Arc:
                        subpath.lineTo(QPointF(*edge[1])) # For now, arc not supported. replace arcs w/ line
                        # arc = Arc.fromStartMidEnd(geometry)
                        # rect, startAngle, arcLength = arc.QtPathArc()
                        # subpath.arcTo(rect,startAngle,arcLength)
                    elif geometryType == Utils.GeometryTypes.Curve:
                        ctrlPt0, ctrlPt1, ctrlPt2, ctrlPt3 = geometry
                        subpath.cubicTo(QPointF(*ctrlPt1), QPointF(*ctrlPt2), QPointF(*ctrlPt3))

                path.addPath(subpath)
            return path

        G = createGraph(courtyard, verbose)
        self.courtyardPath = createClosedPaths(G, verbose)
        if verbose: 
            print('SELF.COURTYARDPATH:', self.courtyardPath)

        if self.layer() == 'F.Cu' :
            layer = 'Front'
        elif self.layer() == 'B.Cu':
            layer = 'Back'
        if verbose: 
            print('LAYER:', layer)
        courtyardItem = CourtyardItem(layer, self, self.courtyardPath)
        if verbose: 
            print('CI:', courtyardItem)
        self.setCourtyardPathItem ( courtyardItem )
        self.courtyardPathItem().setPen(QPen(Qt.black, 0)) # Note the courtyard is drawn elsewhere, in magenta, as possibly open shapes. The courtyardPathItem is for courtyard collision detection, and is usually invisible, save for debugging. If visible, it appears as same shape as magenta courtyard. They are the same shape, bc couryardPathItem is used for courtyard collision detection
        # self.setCourtyardBounds()


    @classmethod
    def from_part(cls, part, referenceNumber):
        file = part.get('footprint')
        referenceDesignator = part.get('referenceDesignator', '?')
        
        c=  cls(file, referenceDesignator, referenceNumber)
        # c.setPart(part) # FPItems dont track part. Component tracks both FPI & part
        return c
    
    # def setBuffer(self, buffer_width , net=None): # DesignItem reimplemt. A buffer is the expanded border of a _padShape. traceWidth() and net are important. A buffer represents where a trace cant enter. Items whose net is currently selected, do not get buffered, because nets are able to join with items of the same net. Vias/pads/kozs/traces can all get buffered. A single footprint, may have many pads, each of which will be buffered 
    #     print()
    #     self._buffer = QPainterPath()
    #     for childItem in self.childItems():
    #         # print("TYPE(CHILDITEM):" ,type(childItem))
    #         # print('ChildItem:', childItem)
    #         # print('Item.net:', childItem.net)
    #         if childItem.net is None: 
    #             continue # skip over items with None net
            
    #         if childItem.net != net: # Items of the same net are joinable; don't become buffer. Also, items might not have a net, ex pads of newly placed fp don't have net yet, and the act of joining netless items with netted item will assign net to the netless item.
    #         # if isinstance(item, (MyViaItem, MyPadItem, MyZoneItem, MyTraceItem) )  : # Contrast usage of .isinstance against always using a QGraphicsItem subclass w/ a .hull() implementation : the second one likely flows better.
    #             childItem.calculate_buffer(buffer_width)
    #             print()
    #             print("CHILDITEM:", childItem)# CHILDITEM: <FootprintItem.PadItem(0x28c4685fe40, parent=0x28c4685ee00, pos=0,0, z=1) at 0x0000028C47152100>
    #             print("CHILDITEM.BUFFER:", childItem.buffer())
    #             buffer = childItem.buffer()
    #             # print('BUFFER:', buffer)
    #             if buffer: 
    #                 self._buffer.addPolygon(buffer)
                
    #     return self.mapToScene(self._buffer.toFillPolygon())
    #     # return self._buffer.toFillPolygon() WHICH IS IT: MAPTO SCENE OR NAY? BC item.buffer() already did .mapToScene  

    def snap(self, seeker, net=None , layer=None): 
        # print('FPITEM.SNAP')
        seeker.setPos(self.scenePos())
        
    

    def mouseDoubleClickEvent(self, event): # If we double click on a footprint...
        # self.doubleClicked.emit(self.part) # self.footprint_assign = MyGraphicsAssign
        # part = self.data(PartData.PART.value)
        # print('PartData.PART.value:', part)
        if self.scene().mode() == BoardSceneModes.normalMode:# We can't import BoardScene here, bc we import this module in BoardScene, that would be a circular import. so, put BoardModes in  :AttributeError: Error calling Python override of QGraphicsObject::mouseDoubleClickEvent(): type object 'Utils' has no attribute 'BoardSceneModes'
            pass
            # self.graphic_assign = MyGraphicAssign(self.part(), 'footprint')
            # self.graphic_assign.open()
        elif self.scene().mode() == BoardSceneModes.addTraceMode:
            pass
        super().mouseDoubleClickEvent(event)
    
class Pad(ConnectivityItem, QGraphicsItem):

    # def __init__(self, elem, parent): 
    def __init__(self, name, geometry, parent, layers, padShape='rect', rotation=0, clearance = Utils.presets['default']['clearance']):  # parent: the Footprint to which this pad belongs 
        # shape: the QRectF or QPolygonF or QPainterPath which describes this pad's shape 
        # padShape: needed when shape is an ellipse( circle ) to distinguish from QRectF
        self._itemType = Utils.ItemType.Pad
        self.name               = name 
        self.geometry           = geometry
        # self.setLayers(layers)
            
        super().__init__(clearance=clearance, layers = layers, parent = parent) 
        self.setAcceptedMouseButtons(Qt.MouseButton.NoButton) # Turn off accepted mouse buttons so that Pads cannot get mouseMoveEvents;cannot become mouse grabber; cannot 'eat up' the mouse events for the pad's footprint
        # self._terminal          = None 
        self._sceneTerminal     = None 
        self._centroid          = None 
        self._net = None 

        self.setBrush(Qt.black)
        self.setPen(Qt.NoPen)
        
        self._terminals = []
        self.setPadShape(padShape)
        self.createPath()    
        self.setRotation(rotation)

        # self.setSceneTerminals() # Pad only has one terminal, but have the option of having it in a list, for a consistent api, with Trace, which has two terminals.
        self.setupNameItem()
        self._clearanceItem = ClearanceVisualizerItem(self)
        
    @classmethod
    def fromElem(cls, elem, parent): # elem: xml describing this pad.

        layers = elem.get('layers')
        if layers == '': 
            layers = "F.Cu, F.Paste, F.Mask"
        layers = [layer.strip() for layer in layers.split(',')] # Convert string into list 

        rotation =      float(elem.get('angle', 0))
        padShape =      elem.get('shape').lower().strip()
        clearance =     elem.get('clearance', Utils.presets['default']['clearance']) 
        name =          elem.get('name') # Kicad calls the pad name 'number'
        left =          float(elem.get('left')) 
        top =           float(elem.get('top')) 
        width =         float(elem.get('width'))
        height=         float(elem.get('height'))

        if padShape == 'rect' or padShape == 'circle': 
            geometry = QRectF(left, top, width, height)

        else: 
            print('PROBLEM: PADSHAPE IS:', padShape, 'BUT ONLY "rect" AND "circle" ARE SUPPORTED')


        c = cls(name, geometry, parent, layers, padShape, rotation, clearance)

        c.elem = elem 
        return c
    
    def propagations(self):
        """Returns a list of positions, representing terminals recursively connected to this pad. Used to make ratsnest. This is under Pad b/c pads are the only CI in the business of propagating."""
        print()
        print('PROPAGATIONS:')
        propagations = self.sceneTerminals() # propagations starts off as/includes self's terminals 
        legals , illegals = self.connectionsRecursive()
        
        legals.extend(illegals) # compose both legals & illegals into one list, connections 
        connections = legals
        
        for connection in connections:
            propagations.extend(connection.sceneTerminals())
            
        print('PROPAGATED TO',len(propagations), 'POSITIONS')

        return propagations 
    
    def boundingRect(self):
        return self._boundingRect

    def paint(self, painter, option, widget):
        painter.setPen(self.pen())
        painter.setBrush(self.brush())
        painter.drawPath(self.path())
    
    def setColor(self, color): 
        self._color = color 
        self.setBrush(color)
        self.update() # Manually update for an immediate color change. w/o, item won't update until mouse over scene 

    def pen(self):
        return self._pen 
    def setPen(self, pen):
        self._pen = pen
    def brush(self):
        return self._brush 
    def setBrush(self, brush):
        self._brush = brush
        
    def pointOfInaccessibility(self):
        pass # Need to implement POI for freaky shaped pads. NO simply demand that origin==terminal. See shapely.polylabel. POI guarantees centroid inside shape.
    
    def centroid(self):
        if (self._padShape == 'rect') or (self._padShape == 'circle'): 
            self._centroid = QPointF( self.left + self.width/2 , self.top + self.height/2 )
        elif self._padShape == 'custom': 
            self._centroid = self.pointOfInaccessibility()    

        return self._centroid

    # def setCentroid(self): # Recalculate centroid 
    #     if (self._padShape == 'rect') or (self._padShape == 'circle'): 
    #         self._centroid = QPointF( self.left + self.width/2 , self.top + self.height/2 )
    #     elif self._padShape == 'custom': 
    #         self._centroid = self.pointOfInaccessibility()
            
    def nearestSceneSnap(self, pos): 
        return self.mapToScene(self.centroid())
    


    
    # def name(self):
    #     return self.name 
    # def setName(self, name):
    #     self.name = name 
        
    # def nameItem(self):
    #     return self.nameItem 
    # def setNameItem(self, nameItem):
    #     self.nameItem = nameItem
        
        
    def padShape(self):
        return self._padShape
    def setPadShape(self, padShape):
        self._padShape = padShape
        
    # def createPath(self):
              
    def createPath(self):
        # I can't see this function needing to be called more than one time. Is there a better paradigm for these kinds of functions; is a setter the best option"""
        path = QPainterPath()

        if (self._padShape == 'rect') or (self._padShape == 'circle'): 

            rect = self.geometry
            self._boundingRect = rect 
            self.left = rect.left()
            self.top = rect.top()
            self.width = rect.width()
            self.height = rect.height()
            
            if self._padShape == 'rect':
                path.addRect(self.left, self.top, self.width, self.height)
            elif self._padShape == 'circle': 
                path.addEllipse(self.left, self.top, self.width, self.height)
                
        elif self._padShape == 'custom': 
            print('CUSTOM PADS NOT YET IMPLEMENTED')
                
        self._path = path

        # self._shapeItem = QGraphicsPathItem(self._path, self)
        # self._shapeItem.setPen(QPen(Qt.black, 0 ))
        
    def path(self):
        return self._path
    
    def shape(self):
        return self.path() # default imp probably does the same thing 


    def setupNameItem(self ):

        if self.name: 
            self.nameItem = QGraphicsSimpleTextItem( self.name, self) # nameItem is parented on self, the container_item representing this pad 
            # self.nameItem = LayersSimpleTextItem(self.layers(), self.name, self) # nameItem is parented on self, the container_item representing this pad 
            self.nameItem.setFont(footprint_font)
            self.nameItem.setPos(QPointF(self.left, self.top))
            self.nameItem.setZValue(2) # Stack padname atop the backgroundpads(z0) and topmostLayer(z1)

        
    def sceneTerminal(self):
        return self.mapToScene(self.centroid())
        
    def sceneTerminals(self):
        return [self.sceneTerminal()]


    def nearestSnap(self, pos): # Via only has one snap; center. But since TraceItem has two snaps, all items need this method to maintain consistent API.
        return self.centroid() # which should be scenePos, unless pad is freaky shape
        
    # def terminal(self):
    #     return self._terminal
    # def terminals(self): # Pad Item only has one terminal. Still, to keep the api consistent, reimplement .terminals 
    #     return [self.terminal()]

