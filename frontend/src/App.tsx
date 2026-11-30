import { useEffect, useState } from "react";
import { getJson } from "./api";
import DataTable from "./components/DataTable";
import Heatmap from "./components/Heatmap";
import CoverageChart from "./components/CoverageChart";
import type { Accuracy, Meta, Row, Validation } from "./types";

const TABS = ["Overview", "Antigens", "Binding", "Coverage", "Trials", "Validation"] as const;
type Tab = (typeof TABS)[number];

interface Data {
  meta: Meta | null;
  antigens: Row[] | null;
  binding: Row[] | null;
  coverage: Row[] | null;
  trials: Row[] | null;
  sets: Row[] | null;
  validation: Validation | null;
  accuracy: Accuracy | null;
  report: { markdown: string } | null;
}

export default function App() {
  const [tab, setTab] = useState<Tab>("Overview");
  const [d, setD] = useState<Data | null>(null);

  useEffect(() => {
    (async () => {
      const [meta, antigens, binding, coverage, trials, sets, validation, accuracy, report] = await Promise.all([
        getJson<Meta>("meta"), getJson<Row[]>("antigens"), getJson<Row[]>("binding"), getJson<Row[]>("coverage"),
        getJson<Row[]>("trials"), getJson<Row[]>("candidate_sets"), getJson<Validation>("validation"),
        getJson<Accuracy>("binding_accuracy"), getJson<{ markdown: string }>("report"),
      ]);
      setD({ meta, antigens, binding, coverage, trials, sets, validation, accuracy, report });
    })();
  }, []);

  if (!d) return <p className="pad">Loading…</p>;
  const empty = !d.meta;

  return (
    <div className="app">
      <header>
        <h1>RA Dry Lab</h1>
        <p className="muted">Research hypotheses only. No clinical claims. Not medical advice.</p>
        {d.meta?.synthetic && <div className="banner danger">SYNTHETIC DEMO DATA. Nothing here is real.</div>}
        {d.validation && d.validation.overall !== "pass" && !d.meta?.synthetic && (
          <div className="banner warn">Validation is {d.validation.overall}. Treat results as unverified.</div>
        )}
        <nav>
          {TABS.map((t) => (
            <button key={t} className={t === tab ? "active" : ""} onClick={() => setTab(t)}>{t}</button>
          ))}
        </nav>
      </header>
      <main>
        {empty && (
          <p>No data exported yet. Run <code>python -m ra_lab.cli run-all</code> in <code>backend/</code>, or <code>python -m ra_lab.cli demo</code> to preview the UI with synthetic data.</p>
        )}
        {!empty && tab === "Overview" && (
          <>
            <p>Generated {d.meta!.generated_at}. Files: {d.meta!.files.join(", ")}.</p>
            {d.report ? <pre className="report">{d.report.markdown}</pre> : <p className="muted">No report yet.</p>}
          </>
        )}
        {!empty && tab === "Antigens" && (d.antigens ? <DataTable rows={d.antigens} /> : <p className="muted">No antigen table yet.</p>)}
        {!empty && tab === "Binding" && <Heatmap rows={d.binding ?? []} />}
        {!empty && tab === "Coverage" && <CoverageChart rows={d.coverage ?? []} />}
        {!empty && tab === "Trials" && (d.trials ? <DataTable rows={d.trials} columns={["nct_id", "title", "status", "phases", "categories"]} /> : <p className="muted">No trials table yet.</p>)}
        {!empty && tab === "Validation" && (
          <>
            {d.validation ? (
              <>
                <p>Overall: <strong>{d.validation.overall}</strong></p>
                <DataTable rows={d.validation.checks as unknown as Row[]} />
              </>
            ) : <p className="muted">Validation not run.</p>}
            {d.accuracy && (
              <p>
                Binding predictor vs IEDB: {d.accuracy.n_labeled_pairs} labelled pairs, AUC {d.accuracy.auc === null ? "n/a" : d.accuracy.auc.toFixed(2)}. {d.accuracy.note}
              </p>
            )}
          </>
        )}
      </main>
    </div>
  );
}
