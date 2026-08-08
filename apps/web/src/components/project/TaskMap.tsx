'use client';

import React, { useMemo } from 'react';
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  Handle,
  Position,
  BaseEdge,
  getSmoothStepPath,
} from 'reactflow';
import 'reactflow/dist/style.css';
import dagre from 'dagre';
import type { Plan, Task as PlanTask } from '@doneai/contracts/local/project-schema';

const NODE_W = 340;
const NODE_H = 160;

// ── Status palette ───────────────────────────────────────────
const S = {
  locked:      { border: 'rgba(90,85,140,0.2)',  text: '#7a7a9e', glow: 'none' },
  available:   { border: 'rgba(99,142,255,0.6)',  text: '#7fa8ff', glow: '0 0 20px rgba(99,142,255,0.1)' },
  in_progress: { border: 'rgba(218,100,255,0.8)', text: '#e878ff', glow: '0 0 30px rgba(212,91,255,0.22)' },
  submitted:   { border: 'rgba(90,195,255,0.5)',  text: '#6cc8ff', glow: '0 0 14px rgba(97,197,255,0.08)' },
  revise:      { border: 'rgba(245,165,100,0.6)', text: '#f0a55f', glow: '0 0 18px rgba(240,161,95,0.1)' },
  passed:      { border: 'rgba(140,108,255,0.58)',text: '#9d7eff', glow: '0 0 16px rgba(134,101,255,0.08)' },
  skipped:     { border: 'rgba(70,70,110,0.1)',   text: '#5a5a7a', glow: 'none' },
};

// ── Compute edge visual properties ───────────────────────────
function edgeProps(plan: Plan, src: string, tgt: string, cur: string | null) {
  const tg = plan.tasks.find((t) => t.id === tgt);
  const sr = plan.tasks.find((t) => t.id === src);
  let color = 'rgba(90,85,150,0.22)';
  let width = 1;
  let anim = false;
  let glowFilter = 'none';
  if (tg && sr) {
    if (tg.id === cur)      { color = '#e878ff'; width = 3; anim = true; glowFilter = 'drop-shadow(0 0 8px rgba(224,112,255,0.5)) drop-shadow(0 0 2px rgba(224,112,255,0.3))'; }
    else if (sr.status === 'passed') { color = '#9d7eff'; width = 2.2; glowFilter = 'drop-shadow(0 0 4px rgba(157,126,255,0.3))'; }
    else if (tg.status === 'available') { color = '#7fa8ff'; width = 2; }
    else if (tg.status === 'revise') { color = '#f0a55f'; width = 1.8; }
  }
  return { color, width, anim, glowFilter };
}

// ── Custom edge: prominent direction ─────────────────────────
function ArrowEdge({ id, sourceX, sourceY, targetX, targetY, markerEnd, style, data }: any) {
  const [edgePath] = getSmoothStepPath({ sourceX, sourceY, targetX, targetY, borderRadius: 24 });
  const stroke = style?.stroke ?? 'rgba(100,90,160,0.3)';
  const sw = style?.strokeWidth ?? 1.5;
  const arrowSize = Math.max(12, sw * 6);
  const filter = style?.filter ?? 'none';

  // Compute arrowhead position
  const totalLen = Math.hypot(targetX - sourceX, targetY - sourceY);
  const t = Math.max(0, 1 - (arrowSize + 14) / totalLen);
  const ax = sourceX + (targetX - sourceX) * t;
  const ay = sourceY + (targetY - sourceY) * t;
  const angle = Math.atan2(targetY - sourceY, targetX - sourceX);

  return (
    <g>
      {/* Wide glow underlay */}
      <path d={edgePath} fill="none" stroke={stroke} strokeWidth={sw + 5} opacity={0.08} strokeLinecap="round" filter={filter} />
      {/* Mid glow */}
      <path d={edgePath} fill="none" stroke={stroke} strokeWidth={sw + 2} opacity={0.18} strokeLinecap="round" />
      {/* Core line */}
      <path d={edgePath} fill="none" stroke={stroke} strokeWidth={sw} opacity={0.9} strokeLinecap="round" filter={filter} />
      {/* Arrowhead triangle */}
      <polygon
        points={`${ax + arrowSize * Math.cos(angle - 0.6)},${ay + arrowSize * Math.sin(angle - 0.6)} ${ax + arrowSize * Math.cos(angle + 0.6)},${ay + arrowSize * Math.sin(angle + 0.6)} ${ax},${ay}`}
        fill={stroke} opacity={0.9} filter={filter}
      />
      {/* Bright tip dot */}
      <circle cx={targetX - 6 * Math.cos(angle)} cy={targetY - 6 * Math.sin(angle)} r={sw * 1.2} fill={stroke} opacity={0.7} />
    </g>
  );
}

// ── Layout: dagre left-to-right ──────────────────────────────
function layoutDagre(nodes: Array<{ id: string }>, edges: Array<{ source: string; target: string }>) {
  const g = new dagre.graphlib.Graph();
  g.setDefaultEdgeLabel(() => ({}));
  g.setGraph({ rankdir: 'LR', nodesep: 100, ranksep: 170, marginx: 70, marginy: 70 });
  for (const n of nodes) g.setNode(n.id, { width: NODE_W, height: NODE_H });
  for (const e of edges) g.setEdge(e.source, e.target);
  dagre.layout(g);
  return new Map(nodes.map((n) => { const p = g.node(n.id); return [n.id, { x: p.x - NODE_W / 2, y: p.y - NODE_H / 2 }]; }));
}

// ── Node component ───────────────────────────────────────────
function TaskNode({ data }: { data: { task: PlanTask; stage: string; idx: number; isCur: boolean } }) {
  const t = data.task;
  const st = S[t.status] ?? S.locked;
  const cur = data.isCur;
  const deps = t.dependencies.length;

  return (
    <div
      className="relative rounded-2xl p-5 text-left"
      style={{
        width: NODE_W, minHeight: NODE_H,
        background: `linear-gradient(145deg, ${cur ? 'rgba(34,20,70,0.97)' : 'rgba(15,13,38,0.96)'}, rgba(6,8,26,0.98))`,
        border: `1.5px solid ${cur ? 'rgba(224,112,255,0.85)' : st.border}`,
        boxShadow: cur ? '0 0 36px rgba(212,91,255,0.25), 0 0 0 1px rgba(212,91,255,0.06) inset'
          : st.glow !== 'none' ? `${st.glow}, inset 0 1px rgba(255,255,255,0.02)` : 'inset 0 1px rgba(255,255,255,0.01)',
        opacity: t.status === 'skipped' ? 0.4 : t.status === 'locked' ? 0.65 : 1,
      }}
    >
      {/* Index + status dot */}
      <div className="flex items-center justify-between mb-2">
        <span className="text-[13px] font-bold uppercase tracking-[0.15em] text-[#6a6a90]">{String(data.idx).padStart(2, '0')}</span>
        <span className={`h-3.5 w-3.5 rounded-full ${t.status === 'passed' ? 'bg-[#9d7eff]' : t.status === 'available' ? 'bg-[#7fa8ff]' : t.status === 'in_progress' ? 'bg-[#e878ff] animate-pulse' : t.status === 'revise' ? 'bg-[#f0a55f]' : t.status === 'submitted' ? 'bg-[#6cc8ff]' : 'bg-[rgba(100,100,140,0.3)]'}`} aria-label={t.status} />
      </div>
      {/* Title */}
      <h4 className="line-clamp-2 text-[17px] font-semibold leading-tight mb-3" style={{ color: st.text }}>{t.title}</h4>
      {/* Meta row */}
      <div className="flex flex-wrap items-center gap-x-2.5 text-[13px] text-[#6a6a90]">
        <span className="rounded-full bg-[rgba(255,255,255,0.04)] px-2.5 py-1">{data.stage}</span>
        <span>{t.estimatedEffortMinutes}m</span>
        {deps > 0 && <span className="text-[#9d7eff] font-medium">{deps} dep{deps > 1 ? 's' : ''}</span>}
      </div>
      {/* Current badge */}
      {cur && (
        <div className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-[rgba(212,91,255,0.2)] px-3 py-1 text-[12px] font-bold text-[#e878ff]" style={{ animation: 'pulse 2.5s infinite' }}>
          <span className="h-1.5 w-1.5 rounded-full bg-[#e878ff]" /> Current
        </div>
      )}
      <Handle type="source" position={Position.Right} style={{ background: '#9d7eff', border: '2px solid rgba(15,13,38,0.9)', width: 10, height: 10 }} />
      <Handle type="target" position={Position.Left} style={{ background: '#9d7eff', border: '2px solid rgba(15,13,38,0.9)', width: 10, height: 10 }} />
    </div>
  );
}

// ── Main ─────────────────────────────────────────────────────
interface Props { plan: Plan; onTaskClick: (taskId: string) => void; currentTaskId: string | null }

export default function TaskMap({ plan, onTaskClick, currentTaskId }: Props) {
  const stageMap = useMemo(() => { const m = new Map<string, string>(); for (const s of plan.stages) m.set(s.id, s.title); return m; }, [plan.stages]);

  const nodeTypes = useMemo(() => ({ taskNode: TaskNode }), []);
  const edgeTypes = useMemo(() => ({ arrowEdge: ArrowEdge }), []);

  const { initialNodes, initialEdges } = useMemo(() => {
    const nodes = plan.tasks.map((t, i) => ({
      id: t.id, type: 'taskNode', position: { x: 0, y: 0 },
      data: { task: t, stage: stageMap.get(t.stageId) ?? '', idx: i + 1, isCur: t.id === currentTaskId },
    }));
    const seen = new Set<string>();
    const edges: any[] = [];
    for (const t of plan.tasks) {
      for (const d of t.dependencies) {
        const eid = `${d}->${t.id}`; if (seen.has(eid)) continue; seen.add(eid);
        const ep = edgeProps(plan, d, t.id, currentTaskId);
        edges.push({
          id: eid, source: d, target: t.id, type: 'arrowEdge',
          style: { stroke: ep.color, strokeWidth: ep.width, filter: ep.glowFilter },
          animated: ep.anim,
        });
      }
    }
    return { initialNodes: nodes, initialEdges: edges };
  }, [plan, stageMap, currentTaskId]);

  const layout = useMemo(() => layoutDagre(initialNodes, initialEdges), [initialNodes, initialEdges]);
  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes.map((n) => ({ ...n, position: layout.get(n.id) ?? { x: 0, y: 0 } })));
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  React.useEffect(() => {
    setNodes(initialNodes.map((n) => ({ ...n, position: layout.get(n.id) ?? { x: 0, y: 0 } })));
    setEdges(initialEdges);
  }, [initialNodes, initialEdges, layout, setNodes, setEdges]);

  return (
    <div className="relative h-[clamp(680px,78vh,920px)] overflow-hidden rounded-[18px] border border-[rgba(100,88,180,0.18)]" style={{ background: 'radial-gradient(ellipse at 40% 36%, rgba(80,42,170,0.14) 0%, rgba(3,4,18,0.98) 70%)' }}>
      {/* Starfield & nebula SVG */}
      <svg className="pointer-events-none absolute inset-0 h-full w-full" style={{ opacity: 0.06 }} viewBox="0 0 1400 800" aria-hidden="true">
        {Array.from({ length: 50 }, (_, i) => {
          const cx = (i * 317 + 83) % 1400; const cy = (i * 241 + 47) % 800;
          return <circle key={i} cx={cx} cy={cy} r={0.6 + (i % 3) * 0.7} fill="white" opacity={0.15 + (i % 5) * 0.08} />;
        })}
        {/* Orbital rings */}
        <ellipse cx="550" cy="340" rx="380" ry="90" stroke="#9d7eff" strokeWidth="0.4" strokeDasharray="3 20" transform="rotate(-10 550 340)" />
        <ellipse cx="650" cy="370" rx="280" ry="65" stroke="#7fa8ff" strokeWidth="0.3" strokeDasharray="2 24" transform="rotate(-5 650 370)" />
        <ellipse cx="450" cy="390" rx="190" ry="48" stroke="#e878ff" strokeWidth="0.25" strokeDasharray="2 18" transform="rotate(-18 450 390)" />
        {/* Soft nebula blobs */}
        <ellipse cx="500" cy="300" rx="300" ry="180" fill="#9d7eff" opacity="0.03" transform="rotate(-15 500 300)" />
        <ellipse cx="700" cy="450" rx="250" ry="140" fill="#7fa8ff" opacity="0.02" transform="rotate(-8 700 450)" />
      </svg>

      <ReactFlow
        nodes={nodes} edges={edges}
        onNodesChange={onNodesChange} onEdgesChange={onEdgesChange}
        nodeTypes={nodeTypes} edgeTypes={edgeTypes}
        fitView fitViewOptions={{ padding: 0.3 }}
        proOptions={{ hideAttribution: true }}
        nodesDraggable={false} nodesConnectable={false} elementsSelectable={false}
        minZoom={0.1} maxZoom={2.5}
        onNodeClick={(_: any, node: any) => onTaskClick(node.id)}
        defaultEdgeOptions={{ type: 'arrowEdge' }}
      >
        <Background color="rgba(140,130,220,0.025)" gap={30} />
        <Controls className="!bg-[rgba(10,12,38,0.94)] !border-[rgba(120,105,220,0.2)] !rounded-xl !shadow-xl [&>button]:!bg-transparent [&>button]:!text-[#9d9fb7] [&>button]:!border-[rgba(120,105,220,0.15)] [&>button:hover]:!bg-[rgba(120,105,220,0.1)]" />
        <MiniMap
          style={{ background: 'rgba(10,12,38,0.9)', border: '1px solid rgba(120,105,220,0.18)', borderRadius: 14 }}
          nodeColor={(n: any) => { const t = plan.tasks.find((x) => x.id === n.id); if (!t) return 'rgba(80,80,120,0.25)'; const cs = t.status; return cs === 'in_progress' ? 'rgba(212,91,255,0.65)' : cs === 'passed' ? 'rgba(134,101,255,0.45)' : 'rgba(80,80,120,0.28)'; }}
          maskColor="rgba(3,4,18,0.5)"
        />
      </ReactFlow>
    </div>
  );
}
