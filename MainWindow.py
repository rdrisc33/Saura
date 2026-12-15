from utils import * 

from PySide6.QtCore import QModelIndex
from SchematicScene import SchematicScene
from Schematic import Schematic
from board import Board
from PySide6.QtWidgets import QFileDialog
from Spreadsheet import Spreadsheet
from MyCreatePartDialog import CreatePartDialog
from DigikeyParser import DigikeyParser
from DigikeyAPI import DigikeyAPI
from CentralWidget import CentralWidget
from MyCreateDialog import MyCreateDialog
from ComponentSymbol import ComponentSymbol
from FootprintItem import FootprintItem
from Database import database 
from MyGraphicAssign import MyGraphicAssign
from MyGraphicAssign import MyGraphicsAssign
from PySide6.QtWidgets import *
from Symbol import Symbol 
from Label import Label
from Label import Label
from Label import LocalLabel
from Label import HierarchyLabel
from Label import GlobalLabel
from Symbol import Symbol
# from 

from WireItem import WireItem
from utils import Utils
# from Label import Label 
from NetSymbol import NetSymbol
from Component import Component

import numpy as np
from scipy.sparse import coo_array
from scipy.spatial.distance import squareform, pdist
import matplotlib.pyplot as plt

from Net import Net 
        

class MainWindow(QMainWindow):
    on_graphic_assign_all_done = Signal()

    def __init__(self):
        super().__init__()        
        self.veins = {0:None}                   # 'veins' after veins of ore, 
        self.nets = defaultdict(dict)                          # 
        self.connectedVeins = set()               # Track any veins connected to the vein currently being drawn
        self.ratsnests = defaultdict(list)                     # {'3V3': [QGraphicsLineItem1, ...], 'GND':[...], ... }
        # self.ratsnestGraphs = defaultdict(list)
        G = []
        self.mst = None

        defaultdictInfinite = lambda: defaultdict(defaultdictInfinite) # see infinite default dict
        # self.components = defaultdict(defaultdict) # Not deep enough defaultdict 
        # self.components = defaultdictInfinite() # {"R": {1:<Component>, '5':<Component> } , "U": {4:<Component>} } # Note netSymbols go in schematic.scene.netSymbols 
        # self.netSymbols = defaultdictInfinite() # { 'GND': {1: <NetSymbol>} , '3V3': {1:<NetSymbol , 2: {NetSymbol}}}}
        # self.labels     = defaultdictInfinite() # { 'HI_A', {1 :<Label>}}
        
        self.components = defaultdict(defaultdict) # {"R": {1:<Component>, '5':<Component> } , "U": {4:<Component>} } # Note netSymbols go in schematic.scene.netSymbols 
        self.netSymbols = defaultdict(defaultdict) # { 'GND': {1: <NetSymbol>} , '3V3': {1:<NetSymbol , 2: {NetSymbol}}}}
        self.labels     = defaultdict(defaultdict) # { 'HI_A', {1 :<Label>}}
        
        self.setAcceptDrops(True)
        self.schematic= Schematic() #Shown on start. part of stacked_widget
        self.board = Board() # hidden on start. part of stacked widget 
        self.spreadsheet = Spreadsheet() # MySchematic has self.spreadsheet and its visible while editing .brd and .sch
        
        self.spreadsheet.table.clicked.connect(self.onTableClicked)
        self.setupStatusBar()
        self.create_actions()
        self._create_menus()
        self.create_schematic_toolbar()
        self.create_board_toolbar()
        
        database.changed.connect(self.reloadPart) # When the database changes, reload all parts on all scenes
        
### How to add part to both brdScene & schScene @same time-- Use a signal, to .emit on a sceneDropEvent, .connecting that symbol at the MainWindow level, below: 
        
        self.schematic.scene().droppedPart.connect(self.placePart)
        self.board.scene().droppedPart.connect(self.placePart)
        
        self.schematic.scene().deleteComponent.connect(self.deletePart)
        self.board.scene().deleteComponent.connect(self.deletePart)
        
        self.board.scene().tracingLaid.connect(self.onTracingLaid)
        self.schematic.scene().wiringLaid.connect(self.onWiringLaid)
        
        self.board.scene().footprintMoved.connect(self.onFootprintMoved)
        # self.parts = {}# A dict representing all parts placed on our sch & brd.  keys are reference_value. values are the symbol and  {C1:}
        
        self.setCentralWidget(CentralWidget(self.schematic, self.board)) # Bc QMainWindow deletes old central widgets upon assignment of create central widgets, protect schematic&board from deletion inside a stackedwidget.
        # self._addWireAction.trigger()# The triggered signal is emitted when an action is activated, such as when the user clicks a menu button, or when .trigger() was called
        self.dock_spreadsheet = QDockWidget()
        self.dock_spreadsheet.setWidget(self.spreadsheet)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea , self.dock_spreadsheet)
        self.dock_spreadsheet.setAllowedAreas(Qt.DockWidgetArea.AllDockWidgetAreas)
        
        # self.dock_standin = QDockWidget()
        # self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_standin)
        
# I need to be able to talk to the database 
        # database.changed.connect(self.spreadsheet.table.setTableName) TYPING MISMATCH: .changed emits DICT but .setTableName accepts STR # Now every time the database gets an update or insert, the table will refresh, w/ changes 
        # database.changed.connect(self.spreadsheet.reload_part)  #Every time the database gets an update or insert, the table will refresh, based on part.get('table_name')
        # database.changed.connect(self.schematic.scene().reload_part) #This belongs in scene() constructor # Refresh all the symbols belonging to 'table_name' when we update the db (Bc the symbols hold their own part record) This may not make any visiblie changes, unless you change the 'symbol' attribute 
        # database.changed.connect(self.board.scene().reload_part)  # This belongs in scene()'s constructor # Refresh all the footprints belonging to 'table_name' when we update the db( Bc the footprints also hold heir own part record) This may not make any visible changes, unless you change the 'footprint' attribute...
        
    def setupStatusBar(self): 
        self.activeNetLabel = QLabel('None')
        self.workspaceLabel = QLabel('Schematic')
        
        self.statusBar().addPermanentWidget(self.activeNetLabel)
        self.statusBar().addPermanentWidget(self.workspaceLabel)
        self.schematic.scene().activeNetSet.connect(lambda activeNet : self.activeNetLabel.setText(activeNet))
        self.board.scene().activeNetSet.connect(lambda activeNet : self.activeNetLabel.setText(activeNet))

        
    def onFootprintMoved(self, footprint):
        footprint.setNets()

        print()
        print('FOOTPRINT:', footprint)
        print('FOOTPRINT.NETS():', footprint.nets())
        for net in footprint.nets():
            
            self.updateRatsnest(net)

    def resolveVeinNets(self, vein): 
        """The vein collected all its pads, wires, pins, NetSymbols, & Labels. 
        Now, we need to deduce the net of the vein. """
        
        # print()
        # print('RESOLVEVEINNETS')
        net = None 
        
        highestPriority = max(vein)# ValueError: max() iterable argument is empty
        # print('HIGHESTPRIORITY:', highestPriority)
        
        if highestPriority == Utils.SchematicItemKinds.Wire.value: # .value!!
            print('WIRES FLOATING IN SPACE') 
            # vein['nets'].append(None)
            # net = Net()
            # vein['nets'].append(Net())
            net = None 
            
        elif highestPriority == Utils.SchematicItemKinds.Pin.value: 
            
            pins = vein[Utils.SchematicItemKinds.Pin.value]
            if len(pins) == 1: 
                print()
                print('DRC NOTIFICATION: PIN IS NOT CONNECTED') 
            
            pins = sorted(pins, key = lambda pin: pin.name()+str(pin.number())) # Sort by pin name ('C3_1') as it is unique. We need a deterministic way of sorting pins, because we need to resolve net chimeras to a single net (?)
            pin = pins[0]
            # net = Net()
            # net.setNet( pin.parentItem().reference() + '_' + pin.number())
            # net.setPriority(Utils.NetPriority.Pad) # Note schematic PIN links to a board PAD 
            # vein['nets'].append(net)
            net = pin.parentItem().reference() + '_' + pin.number()
            

        elif highestPriority == Utils.SchematicItemKinds.LocalLabel.value: 
            print()
            print('NET ASSIGNMENTS VIA LABELS NOT YET IMPLEMENTED')
            
        elif highestPriority == Utils.SchematicItemKinds.NetSymbol.value: 
            netSymbols = vein[Utils.SchematicItemKinds.NetSymbol.value]
            print('HIGHEST PRIO: NET SYMBOL:', len(netSymbols), netSymbols)
            nets = sorted(set([netSymbol.net() for netSymbol in netSymbols]))
            # Trying strategy of raising error but then ignoring extra nets
            net = nets[0]
            if len(nets) > 1 : 
                print('FOUND NETS:', nets, 'ONLY USING:', net)                
            # vein['nets'].extend( nets )

        else: 
            print()
            print('NET ASSIGMENT VIA HIGHEST PRIORITY SCHEMATICITEM NOT YET IMPLEMENTED')
            
        # Note use of nets rather than net. This is because its possible user conencted two nets to same vein, in which case, we want to raise a DRC error 
        # Note that if HP is Global label, most prios below must also be checked for conflicts 
        return net 
    
    def onWiringLaid(self, pos): # This slot runs when schematic.scene emits wiring_laid. pos: the position of any terminal of laid wiring. If user added wire, pos equals mouseDoubleClickEvent.event.scenePos(). 
        # We need to:
            # update MW.veins
            # update MW.nets
            # update the ratsnest for this net
            # All of which updateVeins does
        print()
        print('WIRING LAID', pos.toPoint())
        self.updateVeins(pos)

    def onTracingLaid(self, net): # Slot runs when board.scene emits tracing_laid
        #We need to 
        # update ( nets@BIs, ratsnest )
        # First, update nets@BI's, because, ratsnest will use padTerminals=nets[BI.Pad]  
        self.updateRatsnest(net)
        print()
        print(f'TRACING LAID ON NET {net}')

    # def propagations(self, xYLayer, net): # xYLayer is a 3-tuple (x,y,layer). pos already taken to refer to 2-tuple|QPointF(x,y)
    #     startxYLayer = xYLayer

    #     xYLayerQueue = [xYLayer]
    #     visitedItems = set()
    #     visitedxYLayers = set()
    #     propagatedItems=  set()
    #     while xYLayerQueue: 
    #         xYLayer = xYLayerQueue.pop(0)
    #         visitedxYLayers.add(xYLayer)
    #         for hitItem in self.queryRtrees(xYLayer):
    #             if hitItem in visitedItems: continue 
    #             visitedItems.add(hitItem)
    #             # item = hitItem):
    #             for hitItem2 in self.queryRtrees(item=hitItem, layer=xYLayer[2]):
    #                 if hitItem2 in visitedItems: continue 
    #                 elif hitItem2 == hitItem: continue 
    #                 if hitItem2.connectsTo(hitItem): # Note .connectsToItem() has no layer checking; structure of .propagations() is such that we already know hitItem & hitItem2 are on the same layer 
    #                     propagatedItems.add(hitItem)
    #                     propagatedItems.add(hitItem2)
    #                     for layer in hitItem2.copperLayers():
    #                         for terminal in hitItem2.sceneTerminals():
    #                             xYLayer = (*terminal.toTuple(), layer)
    #                             if (xYLayer not in visitedxYLayers) and (xYLayer not in xYLayerQueue): 
    #                                 xYLayerQueue.append( xYLayer )
                                    
    #             # if not isinstance(hitItem ,FootprintItem):
    #             #     if hitItem.net() != None and  hitItem.net() != net: 
    #             #         raise ValueError(f'HITITEM.NET(): {hitItem.net()} AND TRACE NET: {net} DO NOT MATCH')
    #             #     hitItem.setNet(net) # Set net on every BoardItem, (but not here-- done before) so that brdScene knows net info w/o relying on MW.nets, which it cannot ez access.  
    #     print(f'xYLayer {startxYLayer} PROPAGATED TO { len(visitedxYLayers) } POINTS:', list(visitedxYLayers)) 
    #     return list(visitedxYLayers) , propagatedItems
        
    # def queryRtrees(self, xYLayer=None , item=None, bounds=None, layer=None ): 
    #     """Query rtree for either pos, item&layer, or bounds&layer.
    #     pos: 3-tuple (x,y,layer) 
    #     item: a PadTraceViaZone item
    #     bounds: 4-tuple 
    #     layer: str representing which rtree layer to query
    #     """
    #     if xYLayer: 
    #         x, y, layer = xYLayer
    #         bounds = ( x, y , x , y )
    #     elif item: 
    #         bounds = item.sceneBounds()
            
    #     hitIds = self.board.scene().rtrees[layer].intersection(bounds)
    #     hitItems = [self.board.scene().ids[id] for id in hitIds]
    #     return hitItems 
        
    def updateRatsnest(self, net, verbose=False): # Modified Kruskal Minimum Spanning Tree https://www.w3schools.com/dsa/dsa_algo_mst_kruskal.php  https://en.wikipedia.org/wiki/Kruskal's_algorithm#Pseudocode. Note uses indices of vertices as ordered in G, rather than vertices.
        if verbose: 
            print()
            print('UPDATE RATSNEST, NET:', str(net))
            print('MW.RATSNESTS:', self.ratsnests)
        
        G = [ [ [2,0,'F.Cu'] , [0,0,'F.Cu'],  [1,1,'F.Cu' ] , [1,3,'F.Cu'] ] , [ [3,2,'F.Cu'], [4,2,'F.Cu'] ] ]
        G = self.ratsnestGraph(net) 
        # print('G:', G) # G: [[(55.0, 55.0, 'F.Cu')], (55.0, 55.0, 'F.Cu')]
        if not G: 
            print('NO GRAPH WITH WHICH TO UPDATE RATSNEST')

        flat = [] 
        for subgraph in G: 
            for pos in subgraph: 
                flat.append([pos.x(), pos.y()]) # Flat doesn't have nested part. Also, b/c scipy, cant use Qpoint, use (x,y)

        if verbose: 
            print('FLAT:', flat)
        self.addRatsnestToScene(G , flat, net, verbose)
        
    def ratsnestGraph(self, net, verbose = False):
        G = [] # ratsnest lines arent wanted between connected items. Collect vertices of connected items in G
        # self.subgraphs = [] # ratsnest lines arent wanted between connected items. Collect vertices of connected items in self.subgraphs  
        if verbose: 
            print()
            print('MW.RATSNESTGRAPH:')
            print('NET:', net)
            print('MW.NETS:')
            for k,v in self.nets.items(): 
                print(k , ':', v)
            print(f'MW.NETS[{net}]:', self.nets[net])

        pads =  self.nets[net].get(Utils.BoardItemKinds.Pad.value, [])
        if verbose: 
            print('PADS:', len(pads), pads)
        if not pads: 
            return []
        


        for pad in pads: 
            pos = pad.sceneTerminal()
            print('G:', G)
            if any( pos in subgraph for subgraph in G):
                continue 
            G.append(pad.propagations())



        # padTerminals = []
        # for pad in pads :
        #     pad.setSceneTerminal()
        #     for layer in pad.layers(): 
        #         if layer in Utils.copperLayers: 
        #             padTerminals.append( (*pad.sceneTerminal().toTuple() , layer) ) # xYLayer form.          # padTerminals is a precursor G, includes pad terminals, but G requires terminals of any connected pads/traces/zones as well 


        # if verbose: 
        #     print('PADTERMINALS:', len(padTerminals), padTerminals) 

        # while padTerminals: 
        #     pos = padTerminals.pop(0)
            
        #     if any(pos in subgraph for subgraph in G):
        #         continue
        #     propagations = self.propagations(pos, net)[0]
        #     G.append(propagations) #  Accumulate all pad, trace, via, and zone terminals connected to pads. L8r, G used to disallow ratsnest lines intra-subgraph. Bc connected items dont get a ratsnest line.

        return G

    def ratsnestMST(self, G, flat, verbose = False  ): 
        # Graph Theory: 
            # Tree: a graph. Vertices connected by 1 path. Undirected, acyclic.
            # Forest: a graph. Vertices connected by 0 or 1 path. Undirected, acyclic,  ( so named because a 'forest' can contain many 'trees') 
            # Minimum Spanning Tree MST: A Tree, connecting all nodes in the graph, with minimum weight
            # Kruskal: The most common MST algo. Orders edges by increasing weight, then adds them as long as no cycle is formed. Uses set data structures to detect cycles.
            # graphComponent : as subgraphs is used elsewhere, decided to call mst subgraph graphComponent
        # Modifications: 
            # Kruskal algo insufficient for my use case as-written. The board may have wires, vias, zones, connected to each other. Since we want ratsnest wires to span between unconnected items, we collect connected vertices in self.subgraphs. intra-subgraph connections are not allowed. Inter-subgraph connections only. To this end we have .propagations() method to collect subgraphs; connected vertices. Propagations considers not just pad terminals, but also terminals of connected vias and wires and zones-- these are all viable vertices for the ratsnest to connect to 
            # .propagations method detects vertices connected to a given point; self.subgraphs. Used to prevent intra-subgraph connections
        # G started with padTerminals, then we added all points of propagation. Now, G is a list of points representing possible ratsnest vertices for this net. But that's not enough for a ratsnest-- we need to not draw wires between connected items -- so we also have self.subgraphs, containing sets representing connected items. 

        if verbose: 
            print()
            print('RATSNESTMST')
            print('G:', G)
            print('FLAT:', flat)
        
        def findSubgraph(index, G): # find the subgraph of G of the pos represented by index 
            pos  = flat[index] 
            for subgraph in G: 
                for otherPos in subgraph: 
                    if pos == otherPos:
                        return subgraph
# Q: What is the name for datastructure of nested lists, where indices are tracked as if flat? 

            
        def findSet(index, subsets):
            for subset in subsets: 
                if index in subset: 
                    return subset 
            
        # kruskal starts w/ each vertex index its own set 
        
        # sets = [ set([index]) for index in range(len(flat))]
        
        if not G: 
            return []
        
        subsets = [] 
        count = 0
        for subgraph in G: 
            subset = set() 
            for _ in subgraph: 
                subset.add(count)
                count +=1 
            subsets.append(subset)
        if verbose:
            print('SUBSETS:', subsets)

        # Generate edges 
        coo = coo_array(squareform(pdist(flat))) # pdist as in pairwise distance from scipy. squareform as in square form of matrix from scipy. Coo as in 'coordinate' also scipy. 
        edges = list(zip(coo.row, coo.col, coo.data)) # This zip -> [ [rowIdx, colIdx, distance], ... ]
        for edge in edges:  # Remove redundant edges 
            u, v, dist = edge 
            if (v,u,dist) in edges: 
                edges.remove((v,u,dist))
        edges = sorted(edges, key= lambda x: x[2]) # sort edges keyed on distance 
        if verbose:
            print('EDGES:', len(edges), edges)# EDGES: 1 [(np.int32(0), np.int32(1), np.float64(1.8542000000000058))]

        
        for edge in edges[:]: # Remove intra-subgraph edges. Unlike kruskalMST, ratsnestMST disallows intra-subgraph connections, implemented by removing intra-subgraph edges. 
            u,v,dist = edge
            # print('uPos:', uPos) 
            # print('vPos:', vPos)
            subgraphU, subgraphV = findSubgraph(u, G), findSubgraph(v, G)
            if verbose: 
                print('subgraphU:', subgraphU)
                print('subgraphV:', subgraphV)
            # print('SUBGRAPHU:', subgraphU)
            # print('SUBGRAPHV:', subgraphV)
            if subgraphU == subgraphV: 
                edges.remove(edge)
        if verbose:
            print('EDGES:', len(edges), edges)

        forest = set()
        for edge in edges: 
            if verbose:
                print() 
                print('EDGE:', edge)
            u,v,dist = edge
            
            setU, setV = findSet(u, subsets), findSet(v, subsets)
            if verbose: 
                print('SETU:', setU)
                print('SETV:', setV)
            if setU != setV: 
                forest = forest.union({ frozenset([u,v]) }) # note in python, sets are mutable; unhashable. Unhashable types can't be part of a set. Use tuples or frozenset(which creates an immutable set) instead
                subsets.append(setU.union(setV))
                subsets.remove(setU)
                subsets.remove(setV)

        if verbose: 
            print('FOREST:', forest)# MST: {frozenset({3, 4}), frozenset({1, 2}), frozenset({2, 6})}
        return forest
    
    def addRatsnestToScene(self, G, flat, net, verbose=False):       
        if verbose:      
            print()
            print('ADDRATSNESTTOSCENE')
            print('NET:', str(net))
            print('MW.RATSNESTS:', self.ratsnests)
        
        ratsnest = self.ratsnests[net]
        if verbose:
            print('RATSNEST:', ratsnest) # [] 
        for line in ratsnest: # Remove from scene each existing line in ratsnest, then, clear ratsnest
            self.board.scene().removeItem(line)
        self.ratsnests[net] = []

        # if G is None: 
        #     print('G is None') # W/o G, we can just return immediately
        #     return 
        
        for edge in self.ratsnestMST(G, flat): 
            u,v = list(edge)
            print('FLAT[u]:', flat[u])
            line = QLineF(*flat[u], *flat[v])
            # line = QGraphicsLineItem(line)
            line = QGraphicsLineItem( line)
            # line = BoardLineItem(None, line)
            line.setPen(QPen(Qt.blue, 0 ))
            self.board.scene().addItem(line)
            self.ratsnests[net].append(line) # Track ratsnest lines for later removal from scene

    def updateVeins(self, pos): 

        def normalizeWiring(pos, verbose=False ): 
            """Normalize entire wiring using queues. Collect wires, pins, NetSymbols, Labels, into vein as we go.
            The only known case where this dnw is when adding an overlapping wire to the wiring. NOthing huge, just won't merge. But that is a future problem
            See normalizeWiring Tutorial<LINK TUTORIAL> 
            Note usage of break break continue to stop processing a wire which needs to be split/merged.
            Note usage of while loops rather than for loops so as to be able to add split/merged wires as they're created
            
            a 'wiring' is one or more connected wires. 
            a wire is a line segment used to connect things on the schematic. 
            Note difference between 'wires floating in space' and 'wire end' and 'wire terminals'
            'wire(s) floating in space' means wiring never connects to anything, besides other wires. 
            'wire end' is a wire endpoint not connected to anything else
            'wire terminal' is either p1 or p2; its the point where wire can connect to other stuff
            'junction': a node, a point in the wiring where wires meet end-to-end. Normalizing wiring may involve preserving sensible junctions/ridding unneeded junctions

            Algorithm overview:
            User changes wiring: Adds wire or wires or symbol to the scene, or repositions a symbol or wire.
            This algo needs to 'normalize' the wiring, that is, tidy it up, make sure no wires on top of each other, no duplicate wires, no overlapping wires, if you place a symbol terminal on a wire, wire breaks into two on symbol terminal, etc. 
            
            Begin at any position in the wiring.
            Find all items at pos.
            For each position, check all items intersecting pos. Items may intersect pos, or terminate on pos. Note we denote pos as a junction, if orthagonal wires or symbol terminals present at pos.
                if item is Symbol:
                    Collect any NetSymbols & ComponentSymbol & Labels at pos into vein. If any, mark _junction True 
                If item is Wire: normalize wire, if needed:
                    Split any wires which intersect pos, without terminating on pos
                    Split any wires with symbol terminals which intersect intra-segment( not at endpoints )
                    Find any duplicate wires. Merge them.
                    Find any orthagonal wires at pos. If any, mark _junction True
                    Find any orthagonal wires terminating intra-wire(not at endpoints; not adjacent). If any, split wire at intersection point. NOtE This part is never reached, but its ok bc algo tests fine 
            After all items processed, check if pos is wire end or connected to mergeable wire, in which case merge. Then move on to the next pos 
            AFTER Looking & normalizing every item at pos, if _junction is still False, there must be collinear adjacent, non backcrossing wires at pos; there must be mergeable wires at pos. Or, a wire ends at pos. If there are mergeable wires, merge them. 
            Move to the next position. 
            
            """

            def merge(wire, otherWire ): 
                """Merge wires. Given wires must be collinear and adjacent at pos, though checks to ensure existence of adjacent collinear wires with no Symbol terminals on pos, nor any orthagonal wires on pos, are implemented elsewhere
                 """

                # p1 = [wire.p1() , wire.p2()][wire.p1()==pos] # Concise code to select whichever point is NOT pos, remember, [0,1][True] acts like [0,1][1]. THIS DNW IN ALL SCENARIOS
                # p2 = [otherWire.p1() , otherWire.p2()][otherWire.p1()==pos] 
                x1, y1 = wire.p1().toTuple()
                x2, y2 = wire.p2().toTuple()
                x3, y3 = otherWire.p1().toTuple()
                x4, y4 = otherWire.p2().toTuple()

                xmin = min(x1,x2,x3,x4)
                xmax = max(x1,x2,x3,x4)
                ymin = min(y1,y2,y3,y4)
                ymax = max(y1,y2,y3,y4)

                p1 = (xmin, ymin)
                p2 = (xmax, ymax)

                
                self.schematic.scene().removeItem(wire)
                self.schematic.scene().removeItem(otherWire)
                if otherWire in items: 
                    items.remove(otherWire) # We cannot remove wire from items bc wire already got .pop()ed from items. But we do have to remove otherWire from items as it no longer exists
                # Also remove wire, otherWire from vein TODO
                merged = WireItem(*p1, *p2)
                merged.setPen(QPen(Qt.darkCyan, 1 ))
                merged.setVeinId(wire.veinId())
                self.schematic.scene().addItem(merged)
                return merged

            def split(pos , wire): ### 
                """Split wire in two at pos. Remove wire from scene. Add splits to scene. Returns split1, split2, the newly split wires"""
                split1 = WireItem(QLineF(wire.p1(), pos))
                split2 = WireItem(QLineF(pos, wire.p2()))
                split1.setPen(QPen(Qt.magenta, 1))
                split2.setPen(QPen(Qt.darkMagenta, 1))
                split1.setVeinId(wire.veinId())
                split2.setVeinId(wire.veinId())
                self.schematic.scene().addItem(split1)
                self.schematic.scene().addItem(split2)
                self.schematic.scene().removeItem(wire) 
                
                return split1 , split2
            if verbose: 
                print()
                print('NORMALIZEWIRING')
            visitedPositions = []
            positionQueue = [pos] 
            
            while positionQueue: 
                pos = positionQueue.pop(0)
                if pos in visitedPositions: 
                    continue 
                visitedPositions.append(pos)
                if verbose: 
                    print()
                    print('POS:', pos.toPoint())
                _junction = False # flag _junction tracks whether this pos makes for a wiring junction. A junction would have a symbol terminal, and/or an orthagonal adjacent wire @ pos. If pos does not make for a wiring junction, there are mergeable wires present (aka collinear adjacent, nonbackcrossing) @ pos.
                
                # for item in self.schematic.scene().items(pos): #  Usage of WHILE loops not for loops, so as to be able to add split/merged wires back into items
                items = self.schematic.scene().items(pos) 
                while items: 
                    item = items.pop(0)
                    if not isinstance(item,( WireItem, Symbol) ):  # Ignore the seeker, which is a QGraphicsEllipseItem
                        continue 
# Collect net info from symbols into vein
                    if isinstance(item, Symbol): # Symbol includes ComponentSymbol, NetSymbol, Label 
                        # sceneTerminals = item.sceneTerminals() # For ComponentSymbol, sceneTerminals
                        if any(otherTerminal == pos for otherTerminal in item.sceneTerminals()): # If there is a symbol terminal at pos, we do not want to merge adjacent wires
                            _junction = True 
                            # Collect pins and symbols and labels into vein
                            if isinstance(item, ComponentSymbol):
                                if verbose: 
                                    print('COMPONENT SYMBOL PINS:', item.pins())
                                
                                for pin in item.pins(): 
                                    if verbose: 
                                        print('PIN SCENETERMINAL:', pin.sceneTerminal())
                                    if pin.sceneTerminal() == pos: 
                                        if verbose: 
                                            print('ADDING PIN TO VEIN')
                                        vein[Utils.SchematicItemKinds.Pin.value].append(pin)
                            if isinstance(item, NetSymbol):
                                vein[Utils.SchematicItemKinds.NetSymbol.value].append(item)
                            # print('VEIN:', vein)

                    if isinstance(item, WireItem): 
                        wire = item 
                        if verbose: 
                            print('WIRE.SCENETERMINALS():', wire.sceneTerminals())
                        wireNormal = True # This flag indicates whether or not the wire is 'normal' -- abnormal wires will get either split or merged, and then cease to be processed, while normal wires are included as part of the vein
                        
                        if not any(terminal == pos for terminal in wire.sceneTerminals()): # Then this wire intersects pos, without terminating on pos; therefore we must split wire
                            if verbose: 
                                print('WIRE DOES NOT TERMINATE ON POS. SPLITTING WIRE')
                            split1, split2 = split(pos, wire)
                            items.append(split1)
                            items.append(split2)
                            continue # If we split a wire, we need to stop processing this wire, since we took it off the scene. Go to the next item in items. 
                        
#Lets look for wires equal to wire. equal wires have same p1 and p2. Can be placed by user and definitely are placed as result of split()       
                        if verbose: 
                            print('CHECKING FOR EQUALS TO WIRE')
                        # otherWires = [otherWire for otherWire in self.schematic.scene().collidingItems(wire) if isinstance(otherWire, WireItem)]
                        # for otherWire in otherWires: 
                        for otherWire in [otherWire for otherWire in self.schematic.scene().items(pos) if isinstance(otherWire, WireItem) and  (not otherWire is wire)]:

                            # print('WIRE.SCENETERMINALS():', wire.sceneTerminals())
                            # print('OTHERWIRE.SCENETERMINALS():', otherWire.sceneTerminals())
                            if Utils.wiresAreEqual(wire,otherWire): 
                                if verbose: 
                                    print('EQUAL WIRE FOUND')
                                merged = merge( wire, otherWire)
                                items.append(merged) # Add merged to items
                                wireNormal = False
                                break # Break out of 'for otherWire in otherWires'
                        if not wireNormal: 
                            continue # If we merged, then wire no longer exists, onto the next item in 'while items'
# Look for symbol junctions. If any found, split and then cease processing wire, and move on to the next in 'while items'
                        #for symbols terminating inside wire segment: 
                        for symbol in [i for i in self.schematic.scene().collidingItems(wire) if isinstance(i, Symbol)] : 
                            for symbolTerminal in symbol.sceneTerminals(): 

                                if Utils.pointWithinSegment(symbolTerminal, wire.line()):
                                    if verbose: 
                                        print('SYMBOL TERMINAL WITHIN WIRE SEGMENT')

                                    if (symbolTerminal not in positionQueue) and (symbolTerminal not in visitedPositions):
                                        positionQueue.append(symbolTerminal)
                                        if verbose: 
                                            print('SPLITTING')
                                        split1, split2 = split(pos, wire)
                                        items.append(split1)
                                        items.append(split2)
                                        wireNormal = False
                                        break # If we split a wire, we need to stop processing this wire, since we took it off the scene.
                            if not wireNormal: # break out of 'for symbol in symbols'
                                break

                        if not wireNormal: # Then we split this wire, and it no longer exists. continue to the next in 'while items' 
                            continue 

#Lets look for junctions made by other wires orthagonal to wire. Junction @ pos, _junction=True. Junction at wire distal, ignore. Otherwise, Junction is inter-wire, split wire.
                        if verbose: 
                            print('CHECKING FOR ORTHAGONALS TO WIRE:')
                        otherWires = [otherWire for otherWire in self.schematic.scene().collidingItems(wire) if isinstance(otherWire, WireItem)]
                        # print('FOUND', len(otherWires), 'OTHER WIRES COLLIDING WITH WIRE')
                        for otherWire in otherWires: 
                            if Utils.wiresAreOrthagonal(wire,otherWire):
                                if Utils.wiresAreAdjacentAtPos(wire, otherWire, pos): # Then there is a junction here, there is no merge to take place at pos 
                                    if verbose: 
                                        print('FOUND WIRE ORTHAGONAL AT POS. SET _junction TRUE.')
                                    _junction = True 
                                    continue 
                                else: 
                                    
                                    if wire.p1() == pos: 
                                        distal = wire.p2()
                                    elif wire.p2() == pos: 
                                        distal = wire.p1() 
                                        
                                    if Utils.wiresAreAdjacentAtPos(wire, otherWire, distal): # If wires junction at wire distal, we know we will catch it later
                                        continue 
                                    # else: # if intersect some where inter-segement: # This loop never actually executes--(algo tests fine so its fine) must be locked out by other conditions
                                    #     print('FOUND WIRE ORTHAGONAL INTRA-SEGEMENT. SPLITTING.')
                                    #     split1, split2 = split(pos, wire) # TODO: SPLIT WIRE @ POS IS POINTLESS. SHOULD BE SPLITTING WIRE @ INTERSECTION W/OTHERWIRE
                                    #     #add one split, the split w/pos, back to items. Both splits are added to scene 
                                    #     if split1.p1() == pos or split1.p2() == pos: 
                                    #         items.append(split1)
                                    #     elif split2.p1() == pos or split2.p2() == pos:
                                    #         items.append(split2)
                                    #     wireNormal=False 
                                    #     break # break out of 'for otherWire in otherWires'
                            
                        if not wireNormal: # If there was an orthagonal junction, then we split wire, thus wire no longer exists, thus continue to the next in 'while items' 
                            continue 
#Look for overlapping wires(wires intersecting at 1+ points. That means collinear, and ranges overlap, endpoint exclusive) If any found, merge.
                        # B/c of previous check for junctions,  @ this point, we know any overlappers wont have junctions on wire; we can merge 
                        otherWires = [otherWire for otherWire in self.schematic.scene().collidingItems(wire) if isinstance(otherWire, WireItem)]
                        for otherWire in otherWires: 
                            if Utils.wiresAreOverlapping(wire, otherWire):
                                if verbose: 
                                    print('OVERLAPPING WIRES FOUND. MERGING:')
                                # if Utils.wiresAreCollinearIntersecting(wire,otherWire):
                                    print('COLLINEAR INTERSECTING FOUND. MERGING')
                                    print('WIRE.SCENETERMINALS():', wire.sceneTerminals())
                                    print('OTHERWIRE.SCENETERMINALS():', otherWire.sceneTerminals()) 

                                merged = merge( wire, otherWire)
                                items.append(merged) # Add merged to items, then break out of 'while items'
                                wireNormal = False
                                break # Break out of 'for otherWire in otherWires'
                        if not wireNormal: 
                            continue # break out of 'while items'.  THINK THIS SHOULD BE CONTINUE yes but then infinite loop happens 

                        # Reaching this point means wire is normal; we can use it as an edge in final result, Add wire to our vein and append distal to pQ 
                        if verbose: 
                            print('WIRE IS NORMAL')
                        if not (wire in vein[Utils.SchematicItemKinds.Wire.value]): 
                            vein[Utils.SchematicItemKinds.Wire.value].append(wire)
                        # print('VEIN WIRES:', len(vein[Utils.SchematicItemKinds.Wire.value]), vein)
                        if wire.veinId() is not None: 
                            self.connectedVeins.add(wire.veinId())

                        p1 = wire.p1()
                        p2 = wire.p2()
                        if pos == p1: 
                            distal = p2 
                        elif pos == p2: 
                            distal = p1 

                        if ( distal not in positionQueue) and (distal not in visitedPositions) : 
                            positionQueue.append(distal)
                            if verbose: 
                                print('DISTAL:', distal.toPoint())
                
                if not _junction: # At this point, we have checked EVERY ITEM AT POS. if _junction is still False, pos may be a wire or symbol terminal that is unconnected to anything, @ pos, should be either one item(wire), in which case pos must be a wire end,  or two items, both WireItems, which are collinear and adjacent and non-back-crossing, in which case they should be merged, then we are DONE with pos, in fact, we just merged pos away; pos was found to NOT be a junction. 
                    if verbose: 
                        print('SHOULD BE UNCONNECTED TERMINAL OR JUST ONE WIRE OR TWO MERGEABLE WIRES @ POS')
                    wires = [wire for wire in self.schematic.scene().items(pos) if isinstance(wire, WireItem)]
                    if verbose: 
                        print('WIRES:',len(wires), wires)
                    if not wires: # This would mean pos is an symbol terminal, unconnected to anything
                        if verbose: 
                            print('NO WIRES?') 

                    elif len(wires) == 1: 
                        if verbose: 
                            print('POS IS WIRE END')
                        
                    elif len(wires) == 2: 
                        if verbose: 
                            print('POS IS MERGEABLE')
                            print('MERGING WIRES @ POS')
                        merged = merge( wires[0], wires[1]) # We already checked for othagonals, and found none, and backcrossers, and found none, so, these wires must be non backcrossing collinear adjacent, aka, mergeable. 
                    # At this point, we are DONE with current pos, having found it NOT to be a junction. We merged the only two collinear adjacent wires @pos (or did nothing, if there was only one wire at pos) and now we expect items to be empty, and we will continue to add distals of wire to pQ, then go to next position.
                    if verbose: 
                        print('AT THIS POINT EXPECT ITEMS TO BE EMPTY:', len(items), items)
            if verbose: 
                print('NORMALIZEWIRING DONE')
                print('VEIN:', vein)
            return None
        
### BEGIN UPDATEVEINS ###
        if verbose: 
            print()
            print('UPDATEVEINS:')
        vein = defaultdict(list)              
        normalizeWiring(pos, verbose )
        if verbose: 
            print('VEIN:', vein)
            print('MW.CONNECTEDVEINS:', self.connectedVeins)
        
        if self.connectedVeins: # Kill any veins which were connected to. Remove that vein from vein, nets, & ratsnest. Connected-to veins will become absorbed into the vein we're currently laying
            if verbose: 
                print('KILLING CONNECTED VEINS:')
            for id in self.connectedVeins: 
                if verbose: 
                    print('VEIN ID:', id)
                    print('SELF.VEINS:', self.veins)
                net2Rm = self.veins.pop(id)['net']
                if verbose: 
                    print('NET2RM:', net2Rm)
                self.nets[net2Rm]['veinIds'].remove(id)
                
                ratsnest = self.ratsnests[net2Rm]
                for line in ratsnest:  # Remove from scene each existing line in ratsnest, then, clear ratsnest
                    self.board.scene().removeItem(line)
                self.ratsnests[net2Rm] = [] 
        
        veinId = max(self.veins) + 1 
        if verbose: 
            print('NEW VEIN ID:', veinId)
        # Put vein in veins, nets, and ratsnest
        self.veins[veinId] = vein 

        net = self.resolveVeinNets(vein) 
        vein['net'] = net
        if verbose: 
            print('RESOLVED VEIN NETS TO:', net)
            
        if net == None : # Then we're dealing with wires floating in space, and as such, there is no vein to update
            if verbose: 
                print()
                print('NET == NONE')
            return 
        
        if not self.nets[net]: 
            self.nets[net] = defaultdict(list) 
            
        self.nets[net]['veinIds'].append(veinId)
        
# Maybe try keying nets on a frozenset of nets rather than just nets, at least for nets which dont resolve to one net. While this would work, I think better to do what kicad does, and just pretend any extra nets dont exist. After rasing drc warning.
        
        veinPins =vein[Utils.SchematicItemKinds.Pin.value] 
        if verbose: 
            print()
            print('VEINPINS:' ,veinPins)
        if not veinPins: 
            if verbose: 
                print('NO veinPins')
                print('VEIN:', vein)
            for key, value in vein.items(): 
                if verbose: 
                    print('KEY:',key)
                    print('VALUE:', value)
            return 

        for pin in veinPins: 
            refDes = pin.parentItem().referenceDesignator()
            refNum = pin.parentItem().referenceNumber() 
            
            symbol = self.schematic.scene().symbols[refDes][refNum]
            if isinstance(symbol, ComponentSymbol): #  CompSyms are the only symbols that have pads. NS and Labels have no pads. 
                component = self.components[refDes][refNum]
                pads = component.footprintItem().pads()

                for pad in pads: 
                    if pad.name == pin.number():  # Then this pin and pad are linked
                        if verbose: 
                            print('PADNAME MATCHES PINNUMBER', pad, pin)
                        pad.setNet(net) # initial pad net is set in constructor, but pad nets may be overridden
                        vein['pads'].append(pad) 
                        self.nets[net][Utils.BoardItemKinds.Pad.value].append(pad)# update nets with pads whose pad.name matches the pin.number(). 
                        # veinPins/pads are linked via their padName matching their pinNumber. Based on looking at 2 kicad files.
                # self.nets[vein['net']][Utils.BoardItemKinds.Pad.value].extend(pinPads) NO BAD fetches all pads 

        # print('VEIN:', vein)
        if verbose: 
            for key, value in vein.items(): 
                print('KEY:',key)
                print('VALUE:', value)
            
        self.updateRatsnest(net, verbose)
        

    def onAddNetSymbolActionTriggered(self):

        path = os.path.join(Utils.SauraPath, Utils.SymbolDirectoryName, Utils.NetSymbolDirectoryName)
        print(path)

        filePath, fileFilters = QFileDialog.getOpenFileName(self, 'Select Net Symbol', path)

        head, tail = os.path.split(filePath)
        netSymbolFile = tail 
        root, ext = os.path.splitext(tail)
        referenceDesignator = root 

        print(netSymbolFile)
        print(referenceDesignator)

        if self.netSymbols[referenceDesignator]: # Give netSymbol a referenceNumber
            referenceNumber = max(self.netSymbols[referenceDesignator]) + 1 
        else: 
            referenceNumber = 1 
        netSymbol = NetSymbol(referenceDesignator, referenceNumber, filePath)
        
        self.schematic.scene().addItem(netSymbol)
        netSymbol.setPos(self.schematic.scene().seeker().scenePos())
        self.netSymbols[referenceDesignator][referenceNumber] = netSymbol 
        
        
    @Slot(dict) # part . The part which was changed.
    def reloadPart(self, part): # part was just updated in db. I need to propogate fresh part to all symbols/footprints. 
        print()
        print('MySCENE.RELOAD_PART')
        for item in self.schematic.scene().items():
            if isinstance(item, ComponentSymbol):
                if item.part.get('mpn') == part.get('mpn'):
                    print('MPNS MATCH ! RELOADING PART:')
                    newItem = ComponentSymbol.fromPart(part, item.referenceNumber() ) # referenceNumber didn't change; Grab item.referenceNumber() for new_item
                    newItem.setPos(item.scenePos())
                    self.schematic.scene().removeItem(item)
                    self.schematic.scene().addItem(newItem)
                # item.setPart(part) # Not enough-- if we changed part's symbol, must update that, as well... 
                # There actually is no reloading of parts-- 

        for item in self.board.scene().items():
            if isinstance(item, FootprintItem):
                newItem = FootprintItem.from_part(part, item.referenceNumber()) # Will be same graphic as old item if we didn't update 'footprint' field
                newItem.setPos(item.scenePos())
                self.board.scene().removeItem(item)
                self.board.scene().addItem(newItem)


        
    # @Slot(str , int)
    # def delete_footprint(self, reference , referenceNumber):
    #     print(f'Deleting Footprint & Symbol: {reference}{referenceNumber}')
        
    #     deleted_symbol = False 
    #     deleted_footprint = False 
    #     for item in self.schematic.scene().items():
    #         if isinstance(item, MySymbolObject):
    #             if (item.reference , item.referenceNumber()) == ( reference , referenceNumber ):
    #                 self.schematic.scene().removeItem(item)
    #                 deleted_symbol = True
    #                 print('DELETED SYMBOL')
    #     for item in self.board.scene().items():
    #         if isinstance(item, FootprintItem):
    #             if (item.reference , item.referenceNumber()) == ( reference , referenceNumber ):
    #                 self.board.scene().removeItem(item)
    #                 deleted_footprint = True
    #                 print('DELETED FOOTPRINT')
    #     if (not deleted_footprint) or(not deleted_symbol): 
    #         print(f'SOMETHING WRONG, COULD NOT DELETE reference_value: {reference}{referenceNumber}')
            
        
    # @Slot( dict , QGraphicsSceneDragDropEvent, int) # event fresh from QGraphicsScene.dropEvent(self, event). part is dict, contained in drop's mimeData. sourceWidget is the widget where event happened, either Widgets.Schematic or Widgets.Board
    @Slot( dict , str, int) 
    def deletePart(self, referenceDesignator , referenceNumber): 
        # print("MW DELETING PART")
        # print('COMPONENTS:', self.components)
        # print('REFERENCEDESIGNATOR:', referenceDesignator)
        # print('REFERENCENUMBER:', referenceNumber)

        # print(self.board.scene().footprints)
        # print(self.schematic.scene().symbols)
        # footprint = self.board.scene().footprints[referenceDesignator].pop(referenceNumber)
        # symbol = self.schematic.scene().symbols[referenceDesignator].pop(referenceNumber)
        footprint = self.components[referenceDesignator][referenceNumber].footprintItem()
        symbol = self.components[referenceDesignator][referenceNumber].symbolItem()
        print('FOOTPRINT:', footprint)
        # # self.board.scene().ids[footprint.id] = None # set value in ids to 'None' 
        # self.board.scene().ids.pop(footprint.id) # Remove from ids 
        # self.board.scene().index.delete(footprint.id, footprint.buffered_bounds()) # Remove from index. Index().delete(id, bounds) : Deletes an item from the index by id and coordinates. Note Index id uniqueness is up to the user to implement

        self.board.scene().removeItem(footprint)
        self.schematic.scene().removeItem(symbol) # Remove reference_value from symbols
        
    def onTableClicked(self, part):
        pass

    def placePart(self, part, event , sourceWidget): # Place a part onto the board's & schematic's respective scenes ( the board gets a footprint, the schematic gets a symbol ) # Source_widget: a number, representing where this signal came in from, either the board, or schematic.
        # print()
        # print('placePart')
        # print('SOURCE_WIDGET:', sourceWidget)
        # print()
        
        referenceDesignator = part.get('referenceDesignator', '?')
        if self.components[referenceDesignator]:
            referenceNumber = max(self.components[referenceDesignator]) + 1
        else: 
            referenceNumber = 1 # initialize to 1. Don't want 0indexed referenceNumbers
            
        component = Component.fromPart(part, referenceNumber)
        
        self.components[referenceDesignator][referenceNumber] = component # Track the component
        print('ADDED COMPONENT:' , self.components)
        
        
        if sourceWidget == MyWidgets.Schematic.value:
            component.symbolItem().setPos(self.schematic.scene().snapToGrid(event.scenePos()))  # line symbol up on the grid 
            component.footprintItem().setPos(55,55)                                             # footprint @ arbitrary pos 
            self.schematic.scene().addItem(component.symbolItem())
            self.board.scene().addItem(component.footprintItem())
            # for terminal in component.symbolItem().sceneTerminals():                            # Update veins upon symbol placement. This also needs to happen every reposition
            #     self.updateVeins(terminal)              

        elif sourceWidget == MyWidgets.Board.value:
            component.symbolItem().setPos(111,111)                                              # Symbol @ arbitrary position
            component.footprintItem().setPos(self.board.scene().snapToGrid(event.scenePos()))   # Line footprint up with grid
            self.schematic.scene().addItem(component.symbolItem())
            self.board.scene().addItem(component.footprintItem())
        
        # self.parts.add(part)
        
# Be sure to add to: the scene, scene.ids, add one to components, and add to the scene.index
        

    def dropEvent(self, event): # This event handler is called when the drag is dropped on this widget. The event is passed in the event parameter.      
        print()
        print('MAINWINDOW.DROPEVENT()') # Does not execute when I drop on scene
        super().dropEvent(event)   # Why call this?   

        
    def _create_menus(self): 
        self._file_menu = self.menuBar().addMenu("&File") # -> QMenu, so we can add actions to file menu
        # self.menuBar().clear()
        
        self._file_menu.addAction(self.exit_action)
        # self._file_menu.addSeparator() # Aestheic line 
        # self._file_menu.addAction(self._addWireAction)
        # self._file_menu.addAction(self.delete_wire_action)
        
        self._preferences_menu = self.menuBar().addMenu("&Preferences")
        
        self._create_menu = self.menuBar().addMenu("Create")
        # self._create_menu.addAction(self.create_symbol_action)
        # self._create_menu.addAction(self.create_footprint_action)
        self._create_menu.addAction(self.create_part_action)
        # self._schematic_toolbar.addAction(self.create_footprint_action)
        # self._schematic_toolbar.addAction(self.create_part_action)

        self.drawMenu = QMenu('Draw') # Create DrawMenu but don't add bc DrawMenu belongs to brd but start on sch
        self.drawMenu.addAction(self.drawLineAction)
        self.drawMenu.addAction(self.drawRectAction)
        self.drawMenu.addAction(self.drawEllipseAction)

# Actions are meant to be children of the application's main window, and live in menus, toolbars, and buttons. Actions shoiuld be connected to slots, which will execute the action

    def create_actions(self): # Later, Actions go on toolbar
        
    # Add Net Symbol
        self.add_net_symbol_action = QAction("Add Net Symbol", self, triggered = self.onAddNetSymbolActionTriggered)
    # Add Wire 
        self._addWireAction = QAction("Add Wire", self, triggered = self.onAddWireActionTriggered) # Hook up this action with  MyScene's slot. Equivalent : self._addWireAction.triggered.connect(MyScene.wiring_action_signal) # specifying triggered = func1 in the action's constructor is equivalent to  action.triggered.connect(func1) 
        self._addWireAction.setCheckable(True)
        # TODO # Pressing the esc key while in add_wire_mode should set scene.mode to default mode
        self._addWireAction.setShortcut(QKeySequence("W")) # Set the shortcut#Question: how can I code for self._addWireAction to emit integer '10' when i click its' button?
    # Delete Wire 
        self.delete_wire_action = QAction("Delete Wire", self, triggered = self.on_delete_wire_action_triggered)
        self.delete_wire_action.setShortcut(QKeySequence('D'))
    # # Create Symbol
    #     self.create_symbol_action = QAction("Create Symbol", self, triggered = self.on_create_symbol_action_triggered)
    #     self.create_symbol_action.setShortcut(QKeySequence('S'))
    # # Create Footprint
    #     self.create_footprint_action = QAction("Create Footprint", self, triggered = self.on_create_footprint_action_triggered)
    #     self.create_footprint_action.setShortcut(QKeySequence('F'))
    # Create Part 
        self.create_part_action = QAction("Create Part", self, triggered = self.on_create_part_action_triggered)
        self.create_part_action.setShortcut(QKeySequence('P'))
    #Gerber 
        self.gerberAction = QAction('Gerber', self, triggered = self.onGerberActionTriggered)
    # Show Board
        self.show_board_action = QAction('Show Board', self, triggered = self. on_show_board_action_triggered)
    # Show Schematic
        self.show_schematic_action = QAction('Show Schematic', self, triggered = self.on_show_schematic_action_triggered)
    #Draw Actions 
        self.drawLineAction = QAction('Line', self, triggered = self.onDrawLineActionTriggered )
        self.drawRectAction = QAction('Rectangle', self, triggered = self.onDrawRectActionTriggered)
        self.drawEllipseAction = QAction('Ellipse', self, triggered = self.onDrawEllipseActionTriggered)

#Board Actions 
    # Add Trace 
        self.addTraceAction = QAction('Add Trace' , self, triggered = self.addTraceActionTriggered)
    # Add Via
        self.addViaAction = QAction('Add Via' ,self, triggered = self.onAddViaActionTriggered)

    # Create Gerber 
        self.create_gerbers_action = QAction('Create Gerber Files', self, triggered = self.create_gerbers)
    # Exit 
        self.exit_action = QAction("Exit", self, triggered = self.close)
        

# Actions not on any toolbar: 
    # Assign Symbol To Part 
        self.assign_symbol_action = QAction("Assign Symbol To Part", self)
    # Assign Footprint to Part
        self.assign_footprint_action = QAction("Assign Footprint to Part")


    def onGerberActionTriggered(self):
        pass 
    
    def addTraceActionTriggered(self):
        print('addTraceActionTriggered')
        if self.board.scene().mode() != Utils.BoardSceneMode.AddTraceMode:
            self.board.scene().setMode(Utils.BoardSceneMode.AddTraceMode)
            if self.board.scene().activeLayer() not in Utils.copperLayers: # Ensure we draw traces on a Copper Layer
                self.board.scene().setActiveLayer('F.Cu')
                self.board.lvwsw.layersVisibilityWidget.lvwiDict['F.Cu']._visibilityButton.setChecked(True)
                self.board.lvwsw.layersVisibilityWidget.lvwiDict['F.Cu']._radioButton.setChecked(True)

        else: 
            self.board.scene().setMode(Utils.BoardSceneMode.NormalMode)
            self.board.scene().exitAddTraceMode() # Delete currently drawing scene._line & more if exiting

    def onDrawLineActionTriggered(self):
        print('drawLine')
        self.board.scene().setMode(Utils.BoardSceneMode.DrawLineMode)

    def onDrawRectActionTriggered(self): 
        print('drawRect')
        self.board.scene().setMode(Utils.BoardSceneMode.DrawRectMode)

    def onDrawEllipseActionTriggered(self):
        print('drawEllipse')
        self.board.scene().setMode(Utils.BoardSceneMode.DrawEllipseMode)

    def onAddViaActionTriggered(self): 
        self.board.scene().setMode(Utils.BoardSceneMode.AddViaMode)
    # def on_create_footprint_action_triggered(self):
    #     print('on_create_footprint_action_triggered')
    #     create_footprint_dialog = MyCreateDialog('footprint', self)
        
    # def on_create_symbol_action_triggered(self):
    #     # self.create_symbol_
    #     print("on_create_symbol_action_triggered")
    #     create_symbol_dialog = MyCreateDialog('symbol', self) #
    #     create_symbol_dialog.show() 
        
    # def on_create_symbol_dialog_finished(self):
    #     QFileDialog.getOpenFileName( self, "Select Symbol", os.path.join(kicad_third_party_path, 'symbols'), filter = "All Files (*)" )

    def on_create_part_action_triggered(self):
        
        #What should I do to create a new part? 1) launch mpn window
        self.create_part_dialog = CreatePartDialog( self )
        self.create_part_dialog.created_part.connect(self.on_created_part) # NOTE could be moved to create_part_dialog.accept(), as long as create_part_dialog is parented on MyMainWindow; as long as create_part_dialog has access to MainWindow.database.insert_into_table... Q: could I miss the dependence  on parentage by sig/slot usage? 
        self.create_part_dialog.open()
        
    @Slot(dict)
    def on_created_part(self, part):
        print()
        # table_name= part.get('table_name', None)
        # print('TABLE_NAME:', table_name)
        # self.created_part.emit(part) ??? in constructor: self.created_part.connect(database.insert_into_table())
        database.insert_into_table(part) # Do a sqlINSERT statement-- database API handles the nittygritty. Spreadsheet owns the database
    #Prompt user to assign this part a symbol &/or footprint # Symbol files don't exist yet, depending. QFileDialog.getOpenFileName(parent=None, caption="SelectFileToOpen", dir=start_dir, filter="All Files (*)")
        self.assign_graphics(part) # self.assign_graphics() is a Slot but here we'll call it directly.(Slots are normal functions if you didn't know)
    # Now refresh the table 
        # self.spreadsheet.setTableName(table_name) This is done within ss.reload_part, which is called later on down this chain
        # self.spreadsheet.reload_combo_box_tables() This also called later down chain
        self.create_part_dialog.deleteLater()

    @Slot(dict)
    def assign_graphics(self, part): # Dialog to assign both symbol and/or footprint to part 
        Graphics_assign = MyGraphicsAssign(part, self)
        Graphics_assign.open()
        
    # @Slot(dict)
    # def assign_graphic(self, graphic, part):
    #     Graphic_assign = MyGraphicAssign(self.parent(), graphic, part)
    #     Graphic_assign.open()
   

    def create_gerbers(self):
        self.board.create_gerbers()
        
    def on_show_schematic_action_triggered(self):    
        self.centralWidget().setCurrentIndex(0) # Schematic is at index 0
        self.setupSchematicMenuBar()
        
        self.board_toolbar.hide()
        self._schematic_toolbar.show()

        self.workspaceLabel.setText('Schematic')
        
    def on_show_board_action_triggered(self):
        self.centralWidget().setCurrentIndex(1) # Board is at index 1 
        self.setupBoardMenuBar()
        self.board_toolbar.show()
        self._schematic_toolbar.hide()

        self.workspaceLabel.setText('Board')

    
    def setupSchematicMenuBar(self):
        self.menuBar().clear()
        self.menuBar().addMenu(self._file_menu)
        self.menuBar().addMenu(self._preferences_menu)
        self.menuBar().addMenu(self._create_menu)
        
    def setupBoardMenuBar(self):
        self.menuBar().clear()
        self.menuBar().addMenu(self._file_menu)
        self.menuBar().addMenu(self._preferences_menu)
        self.menuBar().addMenu(self._create_menu)
        self.menuBar().addMenu(self.drawMenu)
        


        
    # def _create_menus(self): 
    #     self._file_menu = self.menuBar().addMenu("&File") # -> QMenu, so we can add actions to file menu
    #     # self.menuBar().clear()
        
    #     self._file_menu.addAction(self.exit_action)
    #     # self._file_menu.addSeparator() # Aestheic line 
    #     # self._file_menu.addAction(self._addWireAction)
    #     # self._file_menu.addAction(self.delete_wire_action)
        
    #     self._preferences_menu = self.menuBar().addMenu("&Preferences")
        
    #     self._create_menu = self.menuBar().addMenu("Create")
        # self._create_menu.addAction(self.create_symbol_action)
        # self._create_menu.addAction(self.create_footprint_action)
    #     self._create_menu.addAction(self.create_part_action)
    #     # self._schematic_toolbar.addAction(self.create_footprint_action)
    #     # self._schematic_toolbar.addAction(self.create_part_action)

    #     self.drawMenu = self.menuBar().addMenu('Draw')
    #     self.drawMenu.addAction(self.drawLineAction)
    #     self.drawMenu.addAction(self.drawRectAction)
    #     self.drawMenu.addAction(self.drawEllipseAction)
        
    def create_board_toolbar(self):
        self.board_toolbar = self.addToolBar("Board Toolbar")
        self.board_toolbar.setAllowedAreas(Qt.ToolBarArea.AllToolBarAreas)
        self.board_toolbar.hide() # Hide at start
        
        # print()
        # print('CURRENT TRACE_WIDTH:', self.board.scene().trace_width)
        board_grid_spacing_options = [.1, .2 , .25, .5, 1, 2, 4, 5, 10]
        board_grid_spacing_combo = QComboBox()
        board_grid_spacing_combo.addItems(map(str , board_grid_spacing_options))
        board_grid_spacing_combo.setCurrentText(str(self.board.scene().gridSpacingMm))
        board_grid_spacing_combo.currentTextChanged.connect(self.board.scene().setGridSpacingMm )
        board_grid_spacing_label = QLabel('Grid Spacing')
        board_grid_spacing_widget = QWidget()
        board_grid_spacing_widget.setLayout(QHBoxLayout())
        board_grid_spacing_widget.layout().addWidget(board_grid_spacing_label)
        board_grid_spacing_widget.layout().addWidget(board_grid_spacing_combo)
        
        trace_width_options = [.2,.3,.4,.5,.6,.7,.8,.9,1,1.2,1.4,1.5,1.6,1.8,2,3,4,5,6,7,8,9,10]
        
        self.trace_width_combo = QComboBox()
        self.trace_width_combo.addItems(map( str, trace_width_options))
        self.trace_width_combo.setCurrentText(str(self.board.scene().traceWidth()))
        self.trace_width_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        # print()
        # print(self.trace_width_combo.sizePolicy()) #<PySide6.QtWidgets.QSizePolicy(horizontalPolicy = QSizePolicy::Preferred, verticalPolicy = QSizePolicy::Fixed) at 0x000001791013DCC0>
        #Q: How do I set the sizes of the dropdown of the combobox? 
        # self.trace_width_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        # self.trace_width_combo.setBaseSize(QSize(100,100)) Seems to do nothing
        # self.trace_width_combo.setFixedSize(200,200) Makes a big square
        self.trace_width_combo.currentTextChanged.connect(self.board.scene().setTraceWidth)
        self.trace_width_label = QLabel('Trace Width:')
        self.trace_width_widget = QWidget()
        self.trace_width_widget.setLayout(QHBoxLayout())
        self.trace_width_widget.layout().addWidget(self.trace_width_label)
        self.trace_width_widget.layout().addWidget(self.trace_width_combo)
        
        self.board_toolbar.addAction(self.show_schematic_action)
        self.board_toolbar.addAction(self.create_gerbers_action)
        self.board_toolbar.addAction(self.addTraceAction)
        self.board_toolbar.addAction(self.addViaAction)
        self.board_toolbar.addSeparator()
        self.board_toolbar.addWidget(self.trace_width_widget)
        self.board_toolbar.addWidget(board_grid_spacing_widget)



    def create_schematic_toolbar(self):        # The signal actionTriggered() emits on toolbar button press 
        
        self._schematic_toolbar = self.addToolBar("Schematic Toolbar")  # toolbars are most often created with QMainWindow.addToolBar()
        
        # self._schematic_toolbar.addAction(self.dk_api_action) 
        self._schematic_toolbar.addAction(self.add_net_symbol_action)
        self._schematic_toolbar.addAction(self._addWireAction)
        self._schematic_toolbar.addAction(self.delete_wire_action)
        self._schematic_toolbar.addSeparator()
        self._schematic_toolbar.addAction(self.show_board_action)# May add toolbar buttons by adding actions 

        
        # self._schematic_toolbar.addAction(self.create_symbol_action)          # Moved to menuBar
        # self._schematic_toolbar.addAction(self.create_footprint_action)       
        # self._schematic_toolbar.addAction(self.create_part_action)
        # self._schematic_toolbar.addAction(self.show_schematic_action)         #Moved to Board Toolbar
        # self._schematic_toolbar.addAction(self.create_gerbers_action)

        # Set allowed toolbar areas: .allowedAreas()
        self._schematic_toolbar.setAllowedAreas(Qt.ToolBarArea.AllToolBarAreas)
        # self._schematic_toolbar.addWidget(QSpinBox())  May add toolbar buttons by adding widgets, too. # Other suitable actions include QDoubleSpinBox, QComboBox(aka dropdown selection)
        # Fix in place: .setMovable()
        # Toolbar hides overflowing items behind extension button if toolbar shrunk too small, clicking extension button will reveal a popup with hidden items( If QToolBar is not child of QMainWindow, popup doesn't work in all cases-- see docs )

    
    # def drawAction(self): 
        
    def contextMenuEvent(self, event): # RMB on a window to generate a contextMenuEvent, which is automatically passed to the widget beneath RMB. Default implementation will generates a menu with checkable actions from the DockWidgets & ToolBar(NotMenuBar). Reimplement to run your own code. Here, I make my own context menu for the MyMainWindow
        # context_menu= QMenu(self) # 
        # test_action = context_menu.addAction(QAction('TEST_ACTION', self)) # Add action to this menu. Save reference to action in test_action. 
        # context_menu.exec(event.globalPos()) # Execute menu where the event occurred
        # Or, call the base implementation, to do the default behavior 
        super().contextMenuEvent(event)
        

        
    def on_delete_wire_action_triggered(self):
        print("DELETE WIRE ACTION TRIGGERED")
        # self.schematic.scene().setMode(MyScene.DeleteWireMode)
        self.centralWidget().schematic().scene().setMode(SchematicScene.DeleteWireMode)
            
    def library_id_selector(self, parent=None):
        print( f'LIBRARY_ID {library_id} NOT FOUND IN FILE {self.library}')
        lst_widget = QListWidget(parent)
        for row_index, library_id in enumerate(self.library_ids):
            item = QListWidgetItem()
            item.setText(library_id)
            lst_widget.insertItem(row_index, item)
        lst_widget.show()

    # Q: should this be a slot? 
    def onAddWireActionTriggered(self):
        # print()
        # print('ACTIVATED ON_WIRING_ACTION_TRIGGERED') 
        # We have to get the scene first-- don't use signals/slots bc we need to access our instance of QGraphicsScene -- which we cannot emit (without fetching, anyway), and 
        # central_widget = self.centralWidget()
        # print()
        # print(type(central_widget))
        
        # scene.setMouseTracking(True) # Don't do this here Enable mouseMoveEvent to fire while no mouse button pressed down mouseMoveEvent. default fire only on mouse move when mouse button pressed down. 

        # .findChildren(QGraphicsView) # QObject.findChildren() -> all children with given name, of given type T. Note that a view's scene is NOT A CHILD WIDGET of the view.
        current_mode =self.schematic.scene().mode()
        if current_mode != SchematicScene.AddWireMode:
           self.schematic.scene().setMode(SchematicScene.AddWireMode)
        #    self.schematic.scene().set_cursor(Qt.CursorShape.CrossCursor)
        else: 
           self.schematic.scene().exitAddWireMode() # Note triggered is any time we press the btn, including when we've already pressed it & entered _addWireAction. In this case, we want to exit add_wire_mode
           self.schematic.scene().setMode(SchematicScene.NormalMode)
        #    self.schematic.scene().set_cursor(Qt.CursorShape.ArrowCursor)
        print(self.schematic.scene()._mode)

# app = QApplication(sys.argv)
# part = {'ultralibrarian': 'https://ultralibrarian.com' , 'snapmagic': 'https://snapmagic.com'}
# dialog = MySymbolAssign(part=part)
# dialog.open() # Shows the dialog as a window modal dialog, returning immediately. Connect to the 'finished' signal to know when the dialog has been QDialog.Accepted or QDialog.rejected


# sys.exit(app.exec())