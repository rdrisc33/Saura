from utils import Utils 
from Ffline import Ffline


def greedyPathfind1(self, here, there, traceWidth, clearance, net, layers, scene):
    ffline = Ffline(here, there, traceWidth, clearance, net, layers, scene)
    tracing = ffline.toTracing() 
    for trace in tracing: 
        for collision in trace.collisions
    collisions = list(set(collision for collision in trace.collisions(considerClearance=True) for trace in tracing))
    
    
    