from utils import Utils 
import math 
from Shapes import Circle 
# Note there is no parameter for clearance, if you wish to consider clearance, it should be baked into shapes. Collision only tests whether two shapes collide.

def rectangleCapsuleCollision(rectangle, capsule):
    pass 

def pointInCircle(circle, point):
    """Returns True if point is inside circle, else returns False. On the circumference is considered inside."""
    x, y, radius = circle.xyRadius 

    distanceSquared = (x - point.x())**2 + (y-point.y())**2

    radiusSquared = radius**2

    if distanceSquared <= radiusSquared: 
        return True 
    return False 

    
def circleCircleCollision(circle1 , circle2):
    """Returns True if circle1 collides with circle2. Circumferences touching at a single point is considered colliding.
    """
    # https://ericleong.me/research/circle-circle/
    
    x1, y1, r1 = circle1.xyRadius
    x2, y2, r2 = circle2.xyRadius

    # print("X1Y1R1", x1, y1, r1)
    # print('X2Y2R2', x2, y2, r2)
    dx = x2 - x1 
    dy = y2 - y1 

    distSquared = dx**2 + dy**2 

    if (r1 + r2) **2 < distSquared: 
        return False 
    return True

def circleRectCollision(circle, rect, clearance=0):
    """Note rect is a flat/not rotated rect. Thus to compare say a rectangular pad rotated 45 degrees and a via , one would first transform the via center into pad coordinates, then reconstruct the via circle, then run this function, circleRectColision, on that new circle."""
    pass 

def capsuleCapsuleCollision(A, B , r1, C, D, r2, clearance=0): 
    """Returns true if capsule1 collides with capsule2, taking into account clearance
    """
    distance = math.sqrt( Utils.segmentSegmentDistanceSquared(A, B, C, D) ) # Get the distance between AB and CD
    collision = distance <= r1 + r2 + clearance # If the distance between AB and CD is less than the sum of their radii, plus clearance, these traces collide
    return collision
# This function is able to handle the edge case where one or both of the capsules' core segment is of 0 length, then the capsule is basically treated as a circle.

def circleCapsuleCollision(circle, capsule, clearance=0):
    print()
    print('CIRCLE CAPSULE COLLISION')
    print('CAPSULE:', capsule.A, capsule.B, capsule.radius)
    nearest = Utils.nearestPointOnLineToPoint(capsule.A, capsule.B, circle.center)
    print('NEAREST:', type(nearest), nearest) # This is sometimes returning a float...

    fauxCircle = Circle(nearest, capsule.radius)
    print('FAUXCIRCLE:', fauxCircle.xyRadius)

    return circleCircleCollision(circle, fauxCircle)

