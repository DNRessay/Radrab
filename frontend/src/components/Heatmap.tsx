import { useMemo } from "react";
import type { Row } from "../types";

function color(rank: number) {
  const t = Math.max(0, Math.min(1, 1 - rank / 50));
  return `rgba(37, 99, 235, ${0.08 + 0.85 * t})`;
}

export default function Heatmap({ rows }: { rows: Row[] }) {
  const { peptides, alleles, cell } = useMemo(() => {
    const alleleSet = new Set<string>();
    const best = new Map<string, number>();
    const gene = new Map<string, string>();
    const cell = new Map<string, number>();
    for (const r of rows) {
      const p = String(r.peptide);
      const a = String(r.allele);
      const v = Number(r.percentile_rank);
      alleleSet.add(a);
      gene.set(p, String(r.gene));
      cell.set(`${p}|${a}`, v);
      best.set(p, Math.min(best.get(p) ?? Infinity, v));
    }
    const peptides = [...best.entries()].sort((a, b) => a[1] - b[1]).slice(0, 60).map(([p]) => ({ p, g: gene.get(p) ?? "" }));
    return { peptides, alleles: [...alleleSet].sort(), cell };
  }, [rows]);
  if (!rows.length) return <p className="muted">No binding predictions yet.</p>;
  return (
    <div className="scroll">
      <p className="muted">Percentile rank per peptide and allele. Darker means stronger predicted binding. Showing the 60 best peptides.</p>
      <table className="heat">
        <thead>
          <tr>
            <th>antigen</th>
            <th>peptide</th>
            {alleles.map((a) => (
              <th key={a}>{a}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {peptides.map(({ p, g }) => (
            <tr key={p}>
              <td>{g}</td>
              <td className="mono">{p}</td>
              {alleles.map((a) => {
                const v = cell.get(`${p}|${a}`);
                return (
                  <td key={a} style={v === undefined ? undefined : { background: color(v) }} title={v === undefined ? "" : `rank ${v}`}>
                    {v === undefined ? "-" : v.toFixed(1)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
