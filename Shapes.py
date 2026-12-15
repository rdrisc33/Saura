from utils import *

class Point():
    def __init__(self, x, y):
        self.x = x 
        self.y = y 

class Rectangle(): 
    def __init__(self, top, left, bottom, right): 
        self.top = top 
        self.left = left 
        self.bottom = bottom 
        self.right = right

    def width(self):
        return self.right - self.left 
    def height(self):
        return self.bottom - self.top # b/c positive y is screen downwards 
    


        

    def center(self):
        return 
class Circle():
    def __init__(self, center, radius):
        # print('CENTER:', type(center), center)
        # print('RADIUS:', radius)
        self.center = center
        self.radius = radius 
        self.x      = center.x()
        self.y      = center.y()
        self.xyRadius   =   self.x , self.y , self.radius
    

# class Rect():
#     def __init__

class Capsule(): 
    """A capsule is the shape created by sweeping a circle along a line. A capsule is the minkowski sum of a disk on a line. A capsule is the shape of a QGraphicsLineItem with round end caps, and the shape of a trace.
    The capsule is defined by segment AB with radius."""
    
    def __init__(self, A, B, radius): 
        self.A = A 
        self.B = B 
        self.radius = radius 

class Polygon():
    def __init__(self, points):
        super().__init__()
        
        self.points = points 

class RegularPolygon(Polygon):
    def __init__(self, points):
        super().__init__( points)


class RegularOctagon(RegularPolygon): 
    """ 
    A regular octagon. see wikipedia. 
    r                   inradius 
    R                   circumradius
    a                   side length 
    b                   sqrt(a)
    """
    
    def __init__(self, points):
        super().__init__(points)


    @classmethod 
    def withInradius(cls, r, center = QPointF(0,0)):
        """Construct a regular octagon with inradius 'r' centered at 'center'. Default center is QPointF(0,0). See wikipedia for formulas. Build the 8 points of the octagon by vector offsetting starting at center"""
        a = 2*r / (1 + math.sqrt(2)) # side length 
        b = a/math.sqrt(2)             
        
        points = [] 

        p1 = center + QPointF(r, -a/2) 
        p2 = p1 + QPointF(-b, -b)
        p3 = p2 + QPointF(-a, 0) 
        p4 = p3 + QPointF(-b, b) 
        p5 = p4 + QPointF(0, a)
        p6 = p5 + QPointF(b, b)
        p7 = p6 + QPointF(a, 0) 
        p8 = p7 + QPointF(b, -b)
        
        points.extend( [ p1, p2, p3, p4, p5, p6, p7, p8])

        return cls(points)
        
        
