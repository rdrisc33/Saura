from utils import Utils 
from Ffline import Ffline


def greedyPathfind1(self, here, there, traceWidth, clearance, net, layers, scene):
    ffline = Ffline(here, there, traceWidth, clearance, net, layers, scene)
    tracing = ffline.toTracing() 
    for trace in tracing: 
        connecteds = list(set(connected for connected in trace.connecteds(considerClearance=True)))

    if not connecteds: 
    buffers = []
    for connected in connecteds: 
        bufferDistance = traceWidth / 2 + max(clearance, connected.clearance())
        buffers.append(connected.buffer(bufferDistance))

    unionOfBuffers = [] 
    if buffers: 
        unionOfBuffers = buffers[0]
        for buffer in buffers[1:]: 
            unionOfBuffers = unionOfBuffers.united(buffer)


    
    