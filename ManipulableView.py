from utils import * 

# QGraphicsView subclass which implements zoom in/out(PUT THIS BACK IN), can scroll via click and drag, and other basic view stuff. Inherited by BoardView and SchematicView, which are further configured to work for the board/schematic respectively.

# class manipulableView(PhysicalDimensionView, QGraphicsView): 
class ManipulableView(QGraphicsView):
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setAcceptDrops(True) # Must enable to allow drops (as in drag and drop drops)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        # self.grabGesture(Qt.GestureType.PinchGesture) # Zoom in by pinching the trackpad. NOTE: trackpad zoom works fine w/o this line 
        # self.setDragMode(QGraphicsView.ScrollHandDrag) # Behavior for LMB clicking & dragging the mouse the scene. This behavior only affects mouse clicks, that are not handled by any item. (NOTE: I like this mode, but for the cursor becomes hand cursor all the time... not just when i click/drag...)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        # Qt::ScrollBarAlwaysOff
        # self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # self.horizontalScrollBar().setRange(-100000, 100000)
        # self.verticalScrollBar().setRange(-100000, 100000)
        self.setSceneRect(-10000, -10000, 20000, 20000)
        # dpi = qApp.screens()[0].physicalDotsPerInch()
     

    def mousePressEvent(self, event): 
        """Reimplement to set drag mode to ScrollHandDrag or RubberBandDrag, based on whether lmb or rmb is pressed"""
        # print()
        # print(event.button())
        # print(event.buttons())#returns the button state(as an OR'd combination of button enums) when the event was generated. https://doc.qt.io/qt-6/qsinglepointevent.html#buttons
        # print( event.buttons() & Qt.MouseButton.LeftButton) # remember to use the bitwise AND opertor, &, because we're comparing bitwise values here. 
        if event.buttons() & Qt.MouseButton.LeftButton: 
            self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        elif event.buttons() & Qt.MouseButton.RightButton: 
            self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)

        super().mousePressEvent(event)
        
    def mouseMoveEvent(self,event):
        super().mouseMoveEvent(event)



# TODO : Put back the zoom functions, which were removed & put in physicalDimensionView. But they can also be here, & just be overwritten by physDimView when needed.