from utils import Utils 
import math 

def circleCircleCollision(circle1 , circle2, clearance=0):
    """https://ericleong.me/research/circle-circle/"""
    x1, y1, r1 = circle1 
    x2, y2, r2 = circle2 

    dx = x2 - x1 
    dy = y2 - y1 

    distSquared = dx**2 + dy**2 

    if (r1 + r2 + clearance) **2 <= distSquared: 
        return True 
    return False

def circleRectCollision(circle, rect, clearance=0):
    """Note rect is a flat/not rotated rect. Thus to compare say a rectangular pad rotated 45 degrees and a via , one would first transform the via center into pad coordinates, then reconstruct the via circle, then run this function, circleRectColision, on that new circle."""
    pass 

def capsuleCapsuleCollision(A, B , r1, C, D, r2, clearance=0): 
    """Returns true if capsule1 collides with capsule2, taking into account clearnace
    """
    distance = math.sqrt( Utils.segmentSegmentDistanceSquared(A, B, C, D) ) # Get the distance between AB and CD
    collision = distance <= r1 + r2 + clearance # If the distance between AB and CD is less than the sum of their radii, plus clearance, these traces collide
    return collision

