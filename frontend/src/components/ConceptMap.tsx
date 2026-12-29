// The map of ideas, drawn with React Flow. An arrow goes from an idea to what builds on it.
import { useEffect, useState } from 'react'
import { Controls, Handle, MarkerType, Position, ReactFlow, type Edge, type Node, type NodeProps, type ReactFlowInstance } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import type { Concept, Status } from '../types/papertrace'

type IdeaData = { concept: Concept; status: Status; isGap: boolean; asking: boolean; onPick: (id: string) => void }
type IdeaNode = Node<IdeaData, 'idea'>

const WORDS: Record<Status, string> = { passed: 'passed', likely: 'likely known', missed: 'missed', blocked: 'blocked', unknown: '' }
const MARKS: Record<Status, string> = { passed: '✓', likely: '✓', missed: '✕', blocked: '', unknown: '' }

function Idea({ data }: NodeProps<IdeaNode>) {
  const { concept, status, isGap, asking, onPick } = data
  const words = isGap ? 'the gap' : WORDS[status]
  const look = ['idea', status, isGap && 'gap', asking && 'asking', !concept.page && 'background'].filter(Boolean).join(' ')
  return (
    <button className={look} onClick={() => onPick(concept.id)} aria-label={`${concept.name}${words ? `, ${words}` : ''}. Quiz me on this.`}>
      <Handle type="target" position={Position.Left} isConnectable={false} />
      <span className="name">{MARKS[status] && <span aria-hidden="true">{MARKS[status]} </span>}{concept.name}</span>
      <Handle type="source" position={Position.Right} isConnectable={false} />
      {words && <span className="state">{words}</span>}
    </button>
  )
}

const nodeTypes = { idea: Idea }

type Props = { concepts: Concept[]; status: Record<string, Status>; gap: string | null; asking: string | null; onPick: (id: string) => void }

export function ConceptMap({ concepts, status, gap, asking, onPick }: Props) {
  const stuck = (id: string) => id === gap || status[id] === 'missed' || status[id] === 'blocked'
  const known = (id: string) => status[id] === 'passed' || status[id] === 'likely'

  // On a phone the whole map is too small to read, so start bigger and move to the idea you are working on.
  const [flow, setFlow] = useState<ReactFlowInstance<IdeaNode> | null>(null)
  const phone = window.innerWidth < 700
  const focus = asking ?? gap
  useEffect(() => {
    if (phone && focus) flow?.fitView({ nodes: [{ id: focus }], minZoom: 0.85, maxZoom: 0.85, duration: 400 })
  }, [flow, phone, focus])

  const nodes: IdeaNode[] = concepts.map((c) => ({
    id: c.id,
    type: 'idea',
    position: { x: c.x, y: c.y },
    data: { concept: c, status: status[c.id] ?? 'unknown', isGap: c.id === gap, asking: c.id === asking, onPick },
  }))

  const edges: Edge[] = concepts.flatMap((c) => c.needs.map((need) => {
    const hot = stuck(need) && stuck(c.id)
    const color = hot ? '#FF8057' : known(need) && known(c.id) ? '#F3F6FF' : '#9FB2EA'
    return {
      id: `${need}-${c.id}`, source: need, target: c.id,
      style: { stroke: color, strokeWidth: hot ? 4 : 2 },
      markerEnd: { type: MarkerType.ArrowClosed, color, width: hot ? 12 : 18, height: hot ? 12 : 18 },
    }
  }))

  return (
    <div className="map">
      <ReactFlow
        nodes={nodes} edges={edges} nodeTypes={nodeTypes} nodeOrigin={[0.5, 0.5]}
        forceColorMode="dark" fitView fitViewOptions={{ padding: '18px', minZoom: phone ? 0.85 : 0.2 }} onInit={setFlow} minZoom={0.2} maxZoom={2}
        nodesDraggable={false} nodesConnectable={false} nodesFocusable={false} edgesFocusable={false} elementsSelectable={false}
        zoomOnScroll={false} zoomOnDoubleClick={false} preventScrolling={false}
      >
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  )
}
