'use client'

import { useMemo } from 'react'
import ReactFlow, {
  Node,
  Edge,
  Position,
  MarkerType,
  useNodesState,
  useEdgesState,
  Background,
  Controls,
  Handle,
  ConnectionLineType,
  EdgeProps,
  getBezierPath,
  EdgeLabelRenderer,
} from 'reactflow'
import dagre from '@dagrejs/dagre'
import 'reactflow/dist/style.css'
import { StatePolicy } from '@/lib/types'

interface PolicyGraphProps {
  policy: StatePolicy[]
}

// Custom node for states - shows mods in a cleaner format
function StateNode({ data }: { data: { label: string; mods: string[]; isTerminal: boolean; isStart: boolean; action?: string } }) {
  return (
    <div
      className={`rounded-xl border-2 shadow-lg min-w-[140px] overflow-hidden
        ${data.isStart 
          ? 'border-forge-primary bg-forge-primary/10' 
          : data.isTerminal 
            ? 'border-green-500 bg-green-500/10' 
            : 'border-forge-border bg-forge-surface'
        }`}
    >
      <Handle type="target" position={Position.Left} className="!bg-forge-accent !w-3 !h-3 !border-2 !border-forge-bg" />
      
      {/* Header */}
      <div className={`px-3 py-1.5 text-[10px] font-bold uppercase tracking-wider text-center border-b
        ${data.isStart 
          ? 'bg-forge-primary/20 text-forge-primary border-forge-primary/30' 
          : data.isTerminal 
            ? 'bg-green-500/20 text-green-400 border-green-500/30' 
            : 'bg-forge-bg text-forge-text-muted border-forge-border/50'
        }`}
      >
        {data.isStart ? '🔥 Start' : data.isTerminal ? '✓ Goal' : `${data.mods.length} mod${data.mods.length !== 1 ? 's' : ''}`}
      </div>
      
      {/* Mods list */}
      <div className="px-3 py-2 space-y-1">
        {data.mods.length === 0 ? (
          <p className="text-xs text-forge-text-dim italic text-center">Empty item</p>
        ) : (
          data.mods.map((mod, i) => (
            <div key={i} className="text-xs text-forge-text truncate flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-forge-accent flex-shrink-0" />
              {mod}
            </div>
          ))
        )}
      </div>
      
      {/* Action badge - what to do from this state */}
      {data.action && !data.isTerminal && (
        <div className="px-3 py-1.5 border-t border-forge-border/50 bg-forge-bg/50">
          <div className="text-[10px] font-semibold text-forge-accent text-center uppercase tracking-wide">
            → {data.action}
          </div>
        </div>
      )}
      
      <Handle type="source" position={Position.Right} className="!bg-forge-accent !w-3 !h-3 !border-2 !border-forge-bg" />
    </div>
  )
}

// Custom edge with better label positioning
function CustomEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  data,
  markerEnd,
  style,
}: EdgeProps) {
  const [edgePath, labelX, labelY] = getBezierPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
    curvature: 0.25,
  })

  return (
    <>
      <path
        id={id}
        className="react-flow__edge-path"
        d={edgePath}
        style={style}
        markerEnd={markerEnd}
      />
      {data?.label && (
        <EdgeLabelRenderer>
          <div
            style={{
              position: 'absolute',
              transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
              pointerEvents: 'all',
            }}
            className="px-2 py-1 rounded-md bg-forge-bg/95 border border-forge-border text-[10px] text-forge-text-muted font-medium shadow-md"
          >
            {data.label}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  )
}

const nodeTypes = { stateNode: StateNode }
const edgeTypes = { custom: CustomEdge }

// Layout nodes using dagre - left to right by craft depth
function getLayoutedElements(nodes: Node[], edges: Edge[]) {
  const g = new dagre.graphlib.Graph()
  g.setDefaultEdgeLabel(() => ({}))
  g.setGraph({ 
    rankdir: 'LR', 
    nodesep: 80,
    ranksep: 180,
    marginx: 40,
    marginy: 40,
    ranker: 'network-simplex',
  })

  nodes.forEach((node) => {
    const height = 60 + (node.data.mods?.length || 0) * 18 + (node.data.action ? 24 : 0)
    g.setNode(node.id, { width: 160, height })
  })

  edges.forEach((edge) => {
    g.setEdge(edge.source, edge.target)
  })

  dagre.layout(g)

  const layoutedNodes = nodes.map((node) => {
    const nodeWithPosition = g.node(node.id)
    const height = 60 + (node.data.mods?.length || 0) * 18 + (node.data.action ? 24 : 0)
    return {
      ...node,
      position: {
        x: nodeWithPosition.x - 80,
        y: nodeWithPosition.y - height / 2,
      },
    }
  })

  return { nodes: layoutedNodes, edges }
}

// Create unique state ID
function stateToId(state: string[]): string {
  return state.length === 0 ? 'empty' : [...state].sort().join('|')
}

export function PolicyGraph({ policy }: PolicyGraphProps) {
  const { nodes: initialNodes, edges: initialEdges } = useMemo(() => {
    const nodesMap = new Map<string, Node>()
    const edgesMap = new Map<string, Edge>()
    const terminalStates = new Set<string>()
    const stateActions = new Map<string, string>()

    // First pass: identify terminal states and actions per state
    policy.forEach((sp) => {
      stateActions.set(stateToId(sp.state), sp.action)
      sp.transitions.forEach((t) => {
        if (t.is_terminal) {
          terminalStates.add(stateToId(t.next_state))
        }
      })
    })

    // Build nodes and edges from policy
    policy.forEach((sp) => {
      const sourceId = stateToId(sp.state)
      
      // Add source node
      if (!nodesMap.has(sourceId)) {
        nodesMap.set(sourceId, {
          id: sourceId,
          type: 'stateNode',
          position: { x: 0, y: 0 },
          data: {
            label: sp.state.join(', ') || 'Empty',
            mods: sp.state,
            isTerminal: false,
            isStart: sp.state.length === 0,
            action: sp.action,
          },
        })
      }

      // Add edges and target nodes for each transition
      sp.transitions.forEach((t) => {
        const targetId = stateToId(t.next_state)
        
        // Add target node if not exists
        if (!nodesMap.has(targetId)) {
          nodesMap.set(targetId, {
            id: targetId,
            type: 'stateNode',
            position: { x: 0, y: 0 },
            data: {
              label: t.next_state.join(', ') || 'Empty',
              mods: t.next_state,
              isTerminal: t.is_terminal,
              isStart: false,
              action: stateActions.get(targetId),
            },
          })
        }

        // Dedupe edges - combine probabilities if same source->target
        const edgeKey = `${sourceId}->${targetId}`
        if (!edgesMap.has(edgeKey)) {
          const isTerminalEdge = t.is_terminal
          edgesMap.set(edgeKey, {
            id: edgeKey,
            source: sourceId,
            target: targetId,
            type: 'custom',
            data: { 
              label: `${(t.probability * 100).toFixed(0)}%`,
            },
            style: { 
              stroke: isTerminalEdge ? '#22c55e' : '#6366f1', 
              strokeWidth: Math.max(1.5, t.probability * 4),
            },
            markerEnd: { 
              type: MarkerType.ArrowClosed, 
              color: isTerminalEdge ? '#22c55e' : '#6366f1', 
              width: 20, 
              height: 20,
            },
            animated: isTerminalEdge,
          })
        }
      })
    })

    const nodes = Array.from(nodesMap.values())
    const edges = Array.from(edgesMap.values())
    return getLayoutedElements(nodes, edges)
  }, [policy])

  const [nodes, , onNodesChange] = useNodesState(initialNodes)
  const [edges, , onEdgesChange] = useEdgesState(initialEdges)

  return (
    <div className="w-full h-[600px] bg-forge-bg rounded-xl border border-forge-border overflow-hidden">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        connectionLineType={ConnectionLineType.SmoothStep}
        fitView
        fitViewOptions={{ padding: 0.3 }}
        minZoom={0.2}
        maxZoom={1.5}
        defaultViewport={{ x: 0, y: 0, zoom: 0.8 }}
        proOptions={{ hideAttribution: true }}
      >
        <Background color="#374151" gap={20} size={1} />
        <Controls 
          showInteractive={false}
          className="!bg-forge-surface !border-forge-border !rounded-lg !shadow-lg [&>button]:!bg-forge-surface [&>button]:!border-forge-border [&>button]:!text-forge-text [&>button:hover]:!bg-forge-primary/20" 
        />
      </ReactFlow>
      
      {/* Legend */}
      <div className="absolute bottom-4 left-4 flex gap-4 text-xs text-forge-text-muted bg-forge-surface/90 backdrop-blur-sm px-3 py-2 rounded-lg border border-forge-border">
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded border-2 border-forge-primary bg-forge-primary/20" />
          <span>Start</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded border-2 border-forge-border bg-forge-surface" />
          <span>Intermediate</span>
        </div>
        <div className="flex items-center gap-1.5">
          <div className="w-3 h-3 rounded border-2 border-green-500 bg-green-500/20" />
          <span>Goal</span>
        </div>
      </div>
    </div>
  )
}
