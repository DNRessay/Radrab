import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { Row } from "../types";

const PALETTE = ["#2563eb", "#16a34a", "#d97706", "#9333ea", "#dc2626", "#0891b2", "#64748b"];

export default function CoverageChart({ rows }: { rows: Row[] }) {
  const genes = useMemo(() => [...new Set(rows.map((r) => String(r.gene)))].sort(), [rows]);
  const [gene, setGene] = useState<string | null>(null);
  const active = gene ?? genes[0];
  const data = useMemo(
    () => rows.filter((r) => String(r.gene) === active).map((r) => ({ population: String(r.population), coverage: Number(r.coverage) })).sort((a, b) => b.coverage - a.coverage),
    [rows, active]
  );
  if (!rows.length) return <p className="muted">No coverage table yet. It needs binding predictions and an allele frequency file.</p>;
  return (
    <div>
      <label>
        Antigen{" "}
        <select value={active} onChange={(e) => setGene(e.target.value)}>
          {genes.map((g) => (
            <option key={g}>{g}</option>
          ))}
        </select>
      </label>
      <p className="muted">Share of people in each population carrying at least one predicted binder allele (Hardy-Weinberg assumption).</p>
      <div style={{ width: "100%", height: Math.max(240, data.length * 28 + 60) }}>
        <ResponsiveContainer>
          <BarChart data={data} layout="vertical" margin={{ left: 30, right: 20 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis type="number" domain={[0, 1]} tickFormatter={(v: number) => `${Math.round(v * 100)}%`} />
            <YAxis type="category" dataKey="population" width={140} />
            <Tooltip formatter={(v) => `${(Number(v) * 100).toFixed(1)}%`} />
            <Legend />
            <Bar dataKey="coverage" fill={PALETTE[0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
