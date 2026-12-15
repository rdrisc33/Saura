from utils import * 
from Shapes import * 
import shapeCollisions

from PySide6.QtCore import QPointF
import numpy as np 

def tracePadCollision(trace, pad, clearance):
# Bc pads can be rotated, which necessitates tranforms, there isn't a shapeCollision for capsule Rectangle. 

    
    if pad._padShape == 'rect':
        rect = pad.boundingRect()
        a = pad.mapFromItem(trace, trace.p1())
        b = pad.mapFromItem(trace, trace.p2())
        if pad.contains(a) or pad.contains(b):
            return True 
        for i in range(4):
            
            corners= [rect.topLeft() , rect.topRight() , rect.bottomRight(), rect.bottomLeft()]
            u = corners[i] 
            v = corners[(i+1) % 4]
            r = trace.traceWidth()/2
            if Utils.segmentSegmentDistanceSquared(a, b, u, v) <= r**2:
                return True 
        return False 
                
    elif pad._padShape == 'circle': 
        circle = Circle(pad.left(), pad.top(), pad.bottom(), pad.right())
        capsule = Capsule(trace.p1() , trace.p2() , trace.traceWidth/2)
        return shapeCollisions.circleCapsuleCollision(circle, capsule)
    
    elif pad._padShape == 'custom': 
        print('CUSTOM PADS NOT YET IMPLEMENTED')
        return None




def viaContains(via, point, clearance):
    circle = Circle(via.center() , via.outerRadius() + clearance) 
    return shapeCollisions.pointInCircle(circle, point)
    
def viaViaCollision(via1, via2, clearance): #considerClearance):

    # clearance = 0
    # if considerClearance:
    #     clearance = max(via1.clearance(), via2.clearance())
            
    circle1 = Circle( via1.center() , via1.outerRadius() + clearance)  # Bake clearance into circle1. clearance need only be applied once, to one of the two shapes
    circle2 = Circle( via2.center() , via2.outerRadius()) 

    collision = shapeCollisions.circleCircleCollision(circle1 , circle2)
    
    if collision:
        print('VIAVIACOLLISION:', collision)
    
    return collision

def viaTraceCollision(via, trace, clearance):# considerClearance):

        
    circle = Circle(via.center(), via.outerRadius() + clearance)
    capsule = Capsule(trace.p1() , trace.p2() , trace.traceWidth() / 2)
    print('CAPSULE:', capsule.A, capsule.B, capsule.radius)

    return shapeCollisions.circleCapsuleCollision(circle, capsule)

def traceTraceCollision(trace1, trace2, clearance):# considerClearance):
    """Returns True if traces collide, else False. 
    Accounts for trace clearance.
    Only works with traces with round caps
    """
    # clearance = 0
    # if considerClearance:
    #     clearance = max(trace1.clearance(), trace2.clearance())
        
    r1 = trace1.traceWidth() / 2 + clearance
    r2 = trace2.traceWidth() / 2

    A, B = trace1.line().p1() , trace1.line().p2() 
    C, D = trace2.line().p2() , trace2.line().p2() 

    print('CAPSTYLE:', trace1.pen().capStyle())
    if not (trace1.pen().capStyle() == Qt.PenCapStyle.RoundCap and trace2.pen().capStyle() == Qt.PenCapStyle.RoundCap): # I am assuming that traces are 'capsule' shapes, aka swept circles aka minkowski sum of a disk on a line aka QGraphicsLineItem with round caps 
        print('PROBLEM: TRACE CAPS ARE NOT ROUND BUT ROUND CAPS ARE THE ONLY SUPPORTED CAPSTYLE ATM.') 

    return shapeCollisions.capsuleCapsuleCollision(A, B, r1, C, D, r2) 

# Say have trace and a via, and we move the trace closer to the via. Trace has big clearance, while via has small clearance. The trace's clearance will be violated by the via, and then the via's clearance will be violated by the trace. This is why we take the larger of the two clearances as the ultimate clearance. If one item violates the clearance of a second item, BOTH items are in an illegal state together.
# Clearance buffers should have rounded corners . Circles and traces naturally have rounds, but a rectangle's buffer is not itself a rectangle, but a roundedRect; aka a minkowski sum of a rect+disk. Note that if a rectangle buffered to a rectangle, its sharp corners would 'overrepresent' the clearance area.
 


    


# #Claude Haiku: 

# bool hitsCappedLine(const QPointF &pt, const QPointF &p1, const QPointF &p2, double r)
# {
#     const QPointF ab = p2 - p1;
#     const double len2 = QPointF::dotProduct(ab, ab);

#     // Project pt onto the segment and clamp to [0, 1]. We clamp because beyond an endpoint, the closest point is the endpoint itself.
#     double t = 0.0;
#     if (len2 > 0.0)
#         t = std::clamp(QPointF::dotProduct(pt - p1, ab) / len2, 0.0, 1.0); # Note divide the dot product by length, would give the length of the projection, divide by lengthSquared, would give a decimal representing the projection as a proportion of length, like 10% along the line, or 90% along the line.
        # t = t / len2 #DIVIDE AGAIN by length, to get t as a proportion along the line (Haiku missed this ) ( NO it did not. len2 is length squared, thus, implicitly we were already dividing by length*length. )
#     const QPointF closest = p1 + t * ab;
    
#     const QPointF d = pt - closest;

#     // Compare squared distances to avoid a sqrt.
#     return QPointF::dotProduct(d, d) <= r * r;
# }
#  # Point to segment distance check is better than unrotating/myway
 
 
# Haiku again: 
# I have two QGraphicsLineItems, with round caps. I want to implement a 'true' collision test for them, no piecewise approximations. Do you know a good method to do this? 

# The exact test is a capsule-versus-capsule check. A line with round caps of width w is the Minkowski sum of its segment and a disk of radius w/2, so it is a "capsule." Two capsules overlap if and only if the distance between their core segments is at most the sum of their radii. That gives you a closed-form test with no polygonization.

# Qt's built-in options don't give you this. QGraphicsItem::collidingItems() and shape() use polygonal approximations, and QPainterPathStroker flattens the round caps into a polygon, so the result is approximate.
# The Algorithm

#     Get the world-space endpoints. line() is in item coordinates, so map them with mapToScene().
#     Get the radii. Use pen().widthF() / 2 for each item. If the pen is cosmetic, its width doesn't scale with the view, so account for that if your items are transformed.
#     Compute the segment-to-segment distance. If the segments properly intersect, the distance is 0. Otherwise, the minimum distance is the smallest of the four endpoint-to-opposite-segment distances.
#     Compare. The items collide if distance <= r1 + r2.

# #include <QPointF>
# #include <cmath>

# // Distance from point p to the closed segment ab.
# static double pointSegDist(QPointF p, QPointF a, QPointF b)
# {
#     const QPointF ab = b - a;
#     const double len2 = QPointF::dotProduct(ab, ab);
#     if (len2 == 0.0)                          // degenerate segment
#         return std::hypot(p.x() - a.x(), p.y() - a.y());

#     double t = QPointF::dotProduct(p - a, ab) / len2;
#     t = std::clamp(t, 0.0, 1.0);
#     const QPointF proj = a + ab * t;
#     return std::hypot(p.x() - proj.x(), p.y() - proj.y());
# }

# // Signed cross product orientation of (a, b, c).
# static double orient(QPointF a, QPointF b, QPointF c)
# {
#     return (b.x() - a.x()) * (c.y() - a.y()) - (b.y() - a.y()) * (c.x() - a.x());
# }

# // True if closed segments p1p2 and q1q2 share at least one point.
# static bool segmentsIntersect(QPointF p1, QPointF p2, QPointF q1, QPointF q2)
# {
#     const double d1 = orient(q1, q2, p1);
#     const double d2 = orient(q1, q2, p2);
#     const double d3 = orient(p1, p2, q1);
#     const double d4 = orient(p1, p2, q2);

#     if (((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) &&
#         ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0)))
#         return true; // How does the speed of (d1 != 0 && d2!=0 ) compare with the speed of (d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0) 

#     // Above will not detect the case when an endpoint lies on the other segment. Test if both x&y ranges overlap
#     auto rangesOverlap = [](QPointF a, QPointF b, QPointF p) {
#         return std::min(a.x(), b.x()) <= p.x() && p.x() <= std::max(a.x(), b.x()) &&
#                std::min(a.y(), b.y()) <= p.y() && p.y() <= std::max(a.y(), b.y());
#     };
#     if (d1 == 0 && rangesOverlap(q1, q2, p1)) return true;
#     if (d2 == 0 && rangesOverlap(q1, q2, p2)) return true;
#     if (d3 == 0 && rangesOverlap(p1, p2, q1)) return true;
#     if (d4 == 0 && rangesOverlap(p1, p2, q2)) return true;
#     return false;
# }

# // Exact minimum distance between two closed segments.
# static double segmentSegmentDistance(QPointF p1, QPointF p2, QPointF q1, QPointF q2)
# {
#     if (segmentsIntersect(p1, p2, q1, q2))
#         return 0.0;

#     return std::min({ pointSegDist(p1, q1, q2),
#                       pointSegDist(p2, q1, q2),
#                       pointSegDist(q1, p1, p2),
#                       pointSegDist(q2, p1, p2) });
# }

# // Capsule (round-capped thick line) collision test.
# bool capsulesCollide(QGraphicsLineItem* a, QGraphicsLineItem* b)
# {
#     const QLineF la = a->line(), lb = b->line();
#     const QPointF a1 = a->mapToScene(la.p1()), a2 = a->mapToScene(la.p2());
#     const QPointF b1 = b->mapToScene(lb.p1()), b2 = b->mapToScene(lb.p2());

#     const double ra = a->pen().widthF() / 2.0;
#     const double rb = b->pen().widthF() / 2.0;

#     return segmentSegmentDistance(a1, a2, b1, b2) <= ra + rb;
# }

# Notes

#     Precision: The <= comparison treats touching as a collision. For a tolerance-free test, that's the exact boundary. Floating-point error only matters right at the threshold.
#     Speed: Before calling the function, reject pairs with a cheap bounding-box test. Expand each segment's bounding box by its radius and check overlap. Only run the full test on pairs that pass.
#     Avoiding sqrt: If you run this in a tight loop, you can compare squared distances against (ra + rb)² to skip the square roots, but the version above is clearer.
#     Transforms: If the items are scaled, the pen width may need to be multiplied by the item's scene scale to get the true visual radius. Cosmetic pens are the usual trap here.
