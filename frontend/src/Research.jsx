import React from 'react';
import { useResource } from './api.js';
import { ResourceFeedback, formatNumber } from './ui.jsx';

function RunMetric({ label, value }) {
  return <div><dt>{label}</dt><dd>{value}</dd></div>;
}

export function Evaluation({ onNavigate }) {
  const operational = useResource('/evaluation/operational');
  const status = useResource('/evaluation/status');
  const data = operational.data;
  const modelName = data?.model_name === 'unavailable' ? 'Run metadata unavailable' : data?.model_name?.split('/').at(-1);
  const coverage = data ? data.coverage * 100 : 0;

  return (
    <section className="research-page" aria-label="Model evaluation">
      <p className="page-intro">Review the outputs from the full extraction run and track the human review needed to score model quality.</p>
      <ResourceFeedback resource={operational} loading="Loading extraction run…" />
      {data && (
        <div className="research-hero evaluation-hero">
          <div>
            <span className="research-kicker">Full extraction run</span>
            <h2>{modelName}</h2>
            <p>{formatNumber(data.attempted_records)} OSHA accident narratives processed in the full run.</p>
          </div>
          <div className="coverage">
            <span className="research-kicker">Extraction coverage</span>
            <strong>{coverage.toFixed(3)}%</strong>
            <progress value={coverage} max={100} aria-label="Extraction coverage" />
            <span>{formatNumber(data.direct_predictions + data.repaired_predictions)} records with outputs</span>
          </div>
        </div>
      )}
      {data && (
        <div className="research-panel">
          <h2>Run results</h2>
          <dl className="evaluation-metrics">
            <RunMetric label="Direct extractions" value={formatNumber(data.direct_predictions)} />
            <RunMetric label="Repaired outputs" value={formatNumber(data.repaired_predictions)} />
            <RunMetric label="Unresolved records" value={formatNumber(data.unresolved_failures)} />
            <RunMetric label="Throughput" value={data.throughput == null ? 'Unavailable' : `${data.throughput.toFixed(4)} records/s`} />
            <RunMetric label="Peak GPU memory" value={data.gpu_memory_gib == null ? 'Unavailable' : `${data.gpu_memory_gib.toFixed(3)} GiB`} />
          </dl>
          <p>Coverage measures how many records have an output. Human labels are used to measure extraction accuracy.</p>
        </div>
      )}
      <div className="research-panel">
        <div className="research-panel-heading">
          <h2>Quality evaluation</h2>
          {status.data && <span className="status-tag">{status.data.status === 'pending' ? 'Awaiting final review' : status.data.status}</span>}
        </div>
        <ResourceFeedback resource={status} loading="Loading quality evaluation status…" />
        {status.data?.reason && <p>{status.data.reason}</p>}
        <dl className="quality-list">
          <div><dt>Extraction quality</dt><dd>Field-level precision, recall and F1 for the rules baseline and Qwen against human labels.</dd></div>
          <div><dt>Reviewer agreement</dt><dd>Agreement between the primary and independent annotation sets.</dd></div>
          <div><dt>Retrieval quality</dt><dd>Ranking metrics based on human judgments of candidate narratives.</dd></div>
        </dl>
        <div className="button-group">
          <button type="button" className="button-secondary" onClick={() => onNavigate('Annotation')}>Open annotation</button>
          <button type="button" className="button-secondary" onClick={() => onNavigate('Retrieval')}>Open retrieval review</button>
        </div>
      </div>
    </section>
  );
}

const stages = [
  ['Prepare the accident records', 'Read the OSHA narratives, validate the required fields and assign a unique key when records share a source ID.'],
  ['Extract incident details', 'Use a deterministic rules baseline and compare it with structured outputs from Qwen2.5-3B-Instruct. Extract cause, activity, equipment and missing controls.'],
  ['Rank narratives for a work scenario', 'Score candidates using TF-IDF cosine similarity and query-term overlap. Reciprocal rank fusion combines the two rankings, and the assessment cites excerpts from the source narratives.'],
  ['Evaluate with human review', 'Compare the extraction fields with human annotations and ask reviewers to rate how closely retrieved narratives match each evaluation query.'],
];

export function Methodology({ onNavigate }) {
  return (
    <section className="research-page" aria-label="Methodology">
      <div className="research-hero methodology-hero">
        <div>
          <h2>From accident reports to safety evidence</h2>
          <p>SiteGuard uses historical OSHA narratives to surface relevant incidents for pre-task safety discussions.</p>
        </div>
        <button type="button" onClick={() => onNavigate('Assessment')}>Open safety assessment</button>
      </div>
      <div className="methodology-grid">
        <div className="research-panel">
          <h2>How it works</h2>
          <ol className="method-steps">
            {stages.map(([title, description]) => (
              <li key={title}>
                <h3>{title}</h3>
                <p>{description}</p>
              </li>
            ))}
          </ol>
        </div>
        <div className="methodology-side">
          <div className="research-panel limitations">
            <h2>Use and limitations</h2>
            <ul>
              <li>Reported accident counts lack worker-exposure data, so they cannot estimate the likelihood of an accident.</li>
              <li>Use historical examples in toolbox talks alongside a qualified, site-specific risk assessment.</li>
              <li>Inspect the source narrative before relying on an extracted field or a suggested warning.</li>
            </ul>
          </div>
          <div className="research-panel">
            <h2>Review the results</h2>
            <p>See extraction coverage, unresolved records and the status of human evaluation.</p>
            <button type="button" className="button-secondary" onClick={() => onNavigate('Evaluation')}>Open model evaluation</button>
          </div>
        </div>
      </div>
    </section>
  );
}
