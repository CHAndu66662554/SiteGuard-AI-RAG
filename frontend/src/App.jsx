import React, { useState } from 'react';
import { request, useResource } from './api.js';
import { Evaluation, Methodology } from './Research.jsx';
import Retrieval from './Retrieval.jsx';
import { Feedback, ResourceFeedback, formatNumber } from './ui.jsx';

const navigation = [
  { label: 'Workspace', pages: [['Dashboard', 'Overview'], ['Assessment', 'Safety Assessment'], ['Explorer', 'Accident Explorer'], ['Analytics', 'Safety Analytics']] },
  { label: 'Research & evaluation', pages: [['Annotation', 'Annotation'], ['Retrieval', 'Retrieval Evaluation'], ['Evaluation', 'Model Evaluation'], ['Methodology', 'Methodology']] },
];
const pageTitles = Object.fromEntries(navigation.flatMap(group => group.pages));

function Layout({ page, setPage, children }) {
  const health = useResource('/health');
  const connected = health.data?.status === 'ok';

  return (
    <div className="app_shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand_mark" aria-hidden="true">S</span>
          <div><strong>SiteGuard</strong><small>Safety intelligence</small></div>
        </div>
        <nav aria-label="Main navigation">
          {navigation.map(group => (
            <div className="nav_group" key={group.label}>
              <small>{group.label}</small>
              {group.pages.map(([key, label]) => (
                <button key={key} type="button" aria-current={page === key ? 'page' : undefined} className={page === key ? 'active' : ''} onClick={() => setPage(key)}>
                  <span className="nav_dot" aria-hidden="true" />{label}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <label className="mobile-nav">
          <span className="visually-hidden">Navigate to page</span>
          <select value={page} onChange={event => setPage(event.target.value)}>
            {navigation.map(group => (
              <optgroup key={group.label} label={group.label}>
                {group.pages.map(([key, label]) => <option key={key} value={key}>{label}</option>)}
              </optgroup>
            ))}
          </select>
        </label>
      </aside>
      <div className="content_shell">
        <header className="topbar">
          <h1>{page === 'Dashboard' ? 'Safety Overview' : pageTitles[page]}</h1>
          {health.error ? (
            <button type="button" className="connection connection-offline" onClick={health.retry}>Backend unavailable · Retry</button>
          ) : (
            <div role="status" className={`connection${connected ? '' : ' connection-checking'}`}>
              <span />{connected ? 'Backend connected' : 'Checking backend…'}
            </div>
          )}
        </header>
        <main id="main">{children}</main>
      </div>
    </div>
  );
}

function Dashboard() {
  const summary = useResource('/analytics/summary');
  const data = summary.data;
  return (
    <section aria-label="Safety overview">
      <p className="page-intro">Explore historical OSHA incidents and track the extraction results used by SiteGuard.</p>
      <ResourceFeedback resource={summary} loading="Loading safety overview…" />
      {data && (
        <dl className="overview-metrics research-panel">
          {[
            ['Accident records', data.records], ['Direct predictions', data.llm_predictions],
            ['Repaired outputs', data.llm_repaired], ['Unresolved records', data.llm_failures],
            ['Fatal-coded records', data.fatal],
          ].map(([label, number]) => (
            <div key={label}><dt>{label}</dt><dd>{formatNumber(number)}</dd></div>
          ))}
        </dl>
      )}
      <p>Historical accident counts describe the reports in this dataset. Risk estimates require worker-exposure data.</p>
    </section>
  );
}

function AnalyticsBars({ title, path, loading }) {
  const resource = useResource(path);
  const items = resource.data?.items.slice(0, 8) ?? [];
  const max = Math.max(...items.map(item => item.count), 1);
  return (
    <div className="research-panel">
      <h2>{title}</h2>
      <ResourceFeedback resource={resource} loading={loading} />
      {resource.data && !items.length && <Feedback>No data is available.</Feedback>}
      <div className="bar_chart">
        {items.map(item => (
          <div className="bar_row" key={item.label}>
            <span>{item.label}</span>
            <div aria-hidden="true"><i style={{ width: (item.count / max) * 100 + '%' }} /></div>
            <b>{formatNumber(item.count)}</b>
          </div>
        ))}
      </div>
    </div>
  );
}

function Analytics() {
  return (
    <section aria-label="Safety analytics">
      <p className="page-intro">See the most frequent event mechanisms and injury outcomes in the source reports.</p>
      <div className="analytics_grid">
        <AnalyticsBars title="Event mechanisms" path="/analytics/causes" loading="Loading event mechanisms…" />
        <AnalyticsBars title="Injury outcomes" path="/analytics/severity" loading="Loading injury outcomes…" />
      </div>
    </section>
  );
}

function Explorer() {
  const [search, setSearch] = useState('');
  const [submittedSearch, setSubmittedSearch] = useState('');
  const results = useResource('/accidents?limit=20&search=' + encodeURIComponent(submittedSearch));
  function searchRecords(event) {
    event.preventDefault();
    const term = search.trim();
    if (term === submittedSearch) results.retry();
    else setSubmittedSearch(term);
  }
  return (
    <section aria-label="Accident explorer">
      <form className="research-panel workspace-form" onSubmit={searchRecords}>
        <label htmlFor="incident-search">Search accident narratives</label>
        <input id="incident-search" type="search" value={search} onChange={event => setSearch(event.target.value)} placeholder="Example: scaffold collapse" />
        <button type="submit">Search</button>
      </form>
      <ResourceFeedback resource={results} loading="Loading accident narratives…" />
      {results.data && results.data.total === 0 && <Feedback>No narratives match “{submittedSearch}”. Try a different search term.</Feedback>}
      {results.data?.total > 0 && (
        <p role="status">Showing {results.data.items.length} of {formatNumber(results.data.total)} records</p>
      )}
      {results.data?.items.map(record => (
        <article key={record.record_key ?? record.summary_nr}>
          <h2>OSHA record {record.summary_nr}</h2>
          <p>{record['Abstract Text']}</p>
          <small>{record['Event type']} · {record['Degree of Injury']}</small>
        </article>
      ))}
    </section>
  );
}

function Assessment() {
  const [text, setText] = useState('');
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  async function assess(event) {
    event.preventDefault();
    if (pending) return;
    setError('');
    setData(null);
    const description = text.trim();
    if (description.length < 10) {
      setError('Describe the planned work in at least 10 characters.');
      return;
    }
    setPending(true);
    try {
      setData(await request('/assessments', { body: { work_description: description } }));
    } catch (failure) {
      setError(failure.message);
    } finally {
      setPending(false);
    }
  }
  return (
    <section aria-label="Pre-task safety assessment">
      <form className="research-panel workspace-form" onSubmit={assess}>
        <label htmlFor="work-description">Describe the planned construction work</label>
        <textarea id="work-description" value={text} onChange={event => setText(event.target.value)} maxLength={2000} placeholder="Example: lifting steel beams by crane near workers" />
        <button type="submit" disabled={pending}>{pending ? 'Finding evidence…' : 'Find evidence'}</button>
      </form>
      {error && <Feedback error>{error}</Feedback>}
      {data?.results.length === 0 && <Feedback>No relevant construction evidence was found. Try adding details about the task or equipment.</Feedback>}
      {data?.warning && <p>{data.warning}</p>}
      {data?.results.map((item, index) => (
        <article key={`${item.record_id}-${index}`}>
          <h2>OSHA record {item.record_id}</h2>
          <p>{item.quote}</p>
          <small>{item.cause} · Match score {item.score.toFixed(4)} · {item.evidence_valid ? 'Quote verified' : 'Quote unverified'}</small>
        </article>
      ))}
    </section>
  );
}

const annotationFields = [['cause', 'Cause'], ['activity', 'Activity'], ['equipment', 'Equipment'], ['missing_control', 'Missing control']];

function AnnotationTask({ task, independent, onSaved, pending, setPending }) {
  const [fields, setFields] = useState(() => Object.fromEntries(annotationFields.map(([key]) => (
    [key, task.saved_labels?.[key]?.split('|').join(', ') ?? '']
  ))));
  const [feedback, setFeedback] = useState({});

  async function save(event) {
    event.preventDefault();
    if (pending) return;
    setFeedback({});
    setPending(true);
    try {
      const labels = Object.fromEntries(annotationFields.map(([key]) => (
        [key, fields[key].split(',').map(label => label.trim()).filter(Boolean)]
      )));
      const result = await request('/annotations', {
        body: { ...labels, record_id: Number(task.summary_nr), annotator_id: independent ? 'independent' : 'primary', independent },
      });
      if (!result.saved) throw new Error('The backend did not confirm the save. Try again.');
      onSaved(Object.fromEntries(annotationFields.map(([key]) => [key, labels[key].join('|')])));
      setFeedback({ message: 'Annotation saved.' });
    } catch (error) {
      setFeedback({ message: error.message, error: true });
    } finally {
      setPending(false);
    }
  }
  return (
    <form className="research-panel workspace-form" onSubmit={save}>
      <h2>OSHA record {task.summary_nr}</h2>
      <p className="narrative">{task['Abstract Text']}</p>
      <p>Use commas for multiple labels. Enter “unknown” when the narrative gives too little evidence.</p>
      <fieldset className="annotation-fields" disabled={pending}>
        <legend className="visually-hidden">Incident labels</legend>
        {annotationFields.map(([key, label]) => (
          <label key={key}>{label}<input value={fields[key]} onChange={event => setFields({ ...fields, [key]: event.target.value })} /></label>
        ))}
      </fieldset>
      {feedback.message && <Feedback error={feedback.error}>{feedback.message}</Feedback>}
      <button type="submit" disabled={pending}>{pending ? 'Saving…' : 'Save annotation'}</button>
    </form>
  );
}

function AnnotationBatch({ independent, setPending, pending }) {
  const resource = useResource('/annotations/tasks?independent=' + independent);
  const [index, setIndex] = useState(0);
  const [saved, setSaved] = useState({});
  const tasks = resource.data?.items ?? [];
  const task = tasks[index];
  return (
    <>
      <ResourceFeedback resource={resource} loading="Loading annotation tasks…" />
      {resource.data && !tasks.length && <Feedback>No annotation tasks are available.</Feedback>}
      {task && (
        <>
          <div className="task-navigation">
            <span role="status">Record {index + 1} of {tasks.length}{task.status === 'complete' || saved[index] ? ' · Saved' : ''}</span>
            <div className="button-group">
              <button type="button" className="button-secondary" disabled={pending || index === 0} onClick={() => setIndex(index - 1)}>Previous</button>
              <button type="button" className="button-secondary" disabled={pending || index === tasks.length - 1} onClick={() => setIndex(index + 1)}>Next</button>
            </div>
          </div>
          <AnnotationTask key={index} task={{ ...task, saved_labels: saved[index] ?? task.saved_labels }}
            independent={independent} pending={pending} setPending={setPending}
            onSaved={labels => setSaved(current => ({ ...current, [index]: labels }))} />
        </>
      )}
    </>
  );
}

function Annotation() {
  const [independent, setIndependent] = useState(false);
  const [pending, setPending] = useState(false);
  return (
    <section aria-label="Annotation">
      <label className="annotation-mode" htmlFor="annotation-mode">
        Review set
        <select id="annotation-mode" value={String(independent)} disabled={pending} onChange={event => setIndependent(event.target.value === 'true')}>
          <option value="false">Primary annotation</option>
          <option value="true">Independent annotation (50 records)</option>
        </select>
      </label>
      <AnnotationBatch key={String(independent)} independent={independent} pending={pending} setPending={setPending} />
    </section>
  );
}

export default function App() {
  const [page, setPage] = useState('Dashboard');
  function navigate(destination) {
    setPage(destination);
    window.scrollTo(0, 0);
  }

  const pages = {
    Dashboard: <Dashboard />,
    Assessment: <Assessment />,
    Explorer: <Explorer />,
    Analytics: <Analytics />,
    Annotation: <Annotation />,
    Retrieval: <Retrieval />,
    Evaluation: <Evaluation onNavigate={navigate} />,
    Methodology: <Methodology onNavigate={navigate} />,
  };
  return <Layout page={page} setPage={navigate}>{pages[page]}</Layout>;
}
