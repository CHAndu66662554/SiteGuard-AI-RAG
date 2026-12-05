import React, { useEffect, useRef, useState } from 'react';
import { request, useResource } from './api.js';
import { Feedback, ResourceFeedback } from './ui.jsx';

const ratingOptions = [
  { value: 'not_relevant', label: 'Not relevant', description: 'The incident does not address the work or hazard.' },
  { value: 'partial', label: 'Partially relevant', description: 'The incident shares a useful detail about the work or hazard.' },
  { value: 'high', label: 'Highly relevant', description: 'The incident closely matches the work and hazard.' },
];
const annotatorId = 'reviewer';

function RelevanceCard({ record, rating, onRate, disabled }) {
  return (
    <article className="review-card">
      <h3>OSHA record {record.record_id}{record.record_key !== String(record.record_id) && <small> · {record.record_key}</small>}</h3>
      <p className="review-narrative">{record.narrative}</p>
      <fieldset className="rating-field" disabled={disabled}>
        <legend>Relevance to this query</legend>
        <div className="rating-options">
          {ratingOptions.map(option => (
            <label className="rating-option" key={option.value}>
              <input
                type="radio"
                name={`rating-${record.record_key}`}
                value={option.value}
                checked={rating === option.value}
                onChange={() => onRate(record.record_key, option.value)}
              />
              {option.label}
            </label>
          ))}
        </div>
      </fieldset>
    </article>
  );
}

export default function Retrieval() {
  const queryResource = useResource('/retrieval/queries');
  const savedResource = useResource(`/retrieval/judgments?annotator_id=${annotatorId}`);
  const [chosenIndex, setChosenIndex] = useState(null);
  const [savedHere, setSavedHere] = useState({});
  const [drafts, setDrafts] = useState({});
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');
  const [saveError, setSaveError] = useState('');
  const queryHeading = useRef(null);

  const queries = queryResource.data?.items ?? [];
  const saved = { ...savedResource.data?.items, ...savedHere };
  const firstUnreviewed = queries.findIndex(query => !saved[query.query_id]);
  const index = chosenIndex ?? Math.max(firstUnreviewed, 0);
  const query = savedResource.data ? queries[index] : null;
  const queryId = query?.query_id;
  const pool = useResource(query ? '/retrieval/pool?query=' + encodeURIComponent(query.query) : null);
  const records = [...new Map(pool.data?.items.map(record => [record.record_key, record])).values()];
  const ratings = drafts[queryId] ?? saved[queryId] ?? {};
  const ratedCount = records.filter(record => ratings[record.record_key]).length;
  const reviewedCount = queries.filter(item => saved[item.query_id]).length;
  const lastQuery = index === queries.length - 1;
  const canSave = records.length > 0 && ratedCount === records.length;

  useEffect(() => {
    if (chosenIndex !== null) queryHeading.current?.focus();
  }, [chosenIndex]);

  function goTo(nextIndex) {
    setChosenIndex(nextIndex);
    setMessage('');
    setSaveError('');
  }

  function rate(key, value) {
    setDrafts(current => ({
      ...current,
      [queryId]: { ...(current[queryId] ?? saved[queryId]), [key]: value },
    }));
    setMessage('');
    setSaveError('');
  }

  async function save(event) {
    event.preventDefault();
    if (!canSave || saving) return;
    const submission = Object.fromEntries(records.map(record => [record.record_key, ratings[record.record_key]]));
    setSaving(true);
    setSaveError('');
    try {
      const result = await request('/retrieval/judgments', {
        body: { query_id: queryId, annotator_id: annotatorId, ratings: submission },
      });
      if (!result.saved || result.query_id !== queryId) throw new Error('The backend did not confirm the save. Try again.');
      setSavedHere(current => ({ ...current, [queryId]: submission }));
      setDrafts(current => {
        const next = { ...current };
        delete next[queryId];
        return next;
      });
      if (!lastQuery) setChosenIndex(index + 1);
      const finished = reviewedCount + Number(!saved[queryId]) === queries.length;
      setMessage(finished ? 'Review saved. All queries have been rated.' : `Query ${queryId} saved.`);
    } catch (error) {
      setSaveError(error.message);
    } finally {
      setSaving(false);
    }
  }

  return (
    <section className="research-page" aria-label="Retrieval evaluation">
      <p className="page-intro">Rate how closely each historical accident matches the work scenario. Your ratings support the evaluation of the retrieval methods.</p>
      <ResourceFeedback resource={queryResource} loading="Loading review queries…" />
      <ResourceFeedback resource={savedResource} loading="Loading saved judgments…" />
      {queryResource.data && !queries.length && <Feedback>No review queries are available.</Feedback>}
      {query && (
        <>
          <div className="research-hero review-hero">
            <div className="review-query">
              <span className="research-kicker">Query {index + 1} of {queries.length}</span>
              <h2 ref={queryHeading} tabIndex={-1}>{query.query}</h2>
              <label className="query-picker">
                Jump to query
                <select value={index} disabled={saving} onChange={event => goTo(Number(event.target.value))}>
                  {queries.map((item, position) => (
                    <option key={item.query_id} value={position}>
                      {position + 1}. {item.query}{saved[item.query_id] ? ' (saved)' : ''}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <div className="query-progress">
              <span className="research-kicker">Review progress</span>
              <strong>{reviewedCount} of {queries.length}</strong>
              <span>queries saved</span>
              <progress aria-label="Queries saved" value={reviewedCount} max={queries.length} />
            </div>
          </div>
          <details className="relevance-guide">
            <summary>How to rate relevance</summary>
            <dl>
              {ratingOptions.map(option => (
                <div key={option.value}><dt>{option.label}</dt><dd>{option.description}</dd></div>
              ))}
            </dl>
          </details>
          {message && <Feedback>{message}</Feedback>}
          <ResourceFeedback resource={pool} loading="Finding candidate narratives…" />
          {pool.data && !records.length && <Feedback>No candidate narratives matched this query. You can continue to the next query.</Feedback>}
          <form onSubmit={save} className="review-form" aria-busy={saving}>
            {records.length > 0 && (
              <>
                <h2 className="section-heading">Candidate narratives <span>{records.length}</span></h2>
                <p className="rating-instruction">Read each narrative and choose one rating. Rate all candidates to save this query.</p>
              </>
            )}
            {records.map(record => (
              <RelevanceCard
                key={`${queryId}-${record.record_key}`}
                record={record}
                rating={ratings[record.record_key]}
                onRate={rate}
                disabled={saving}
              />
            ))}
            <div className="review-footer">
              {saveError && <Feedback error>{saveError}</Feedback>}
              <div className="review-actions">
                <div className="button-group">
                  <button type="button" className="button-secondary" onClick={() => goTo(index - 1)} disabled={saving || index === 0}>Previous</button>
                  <button type="button" className="button-secondary" onClick={() => goTo(index + 1)} disabled={saving || lastQuery}>Next</button>
                </div>
                <div className="button-group">
                  {records.length > 0 && <span className="rating-count" role="status">{ratedCount} of {records.length} rated</span>}
                  <button type="submit" disabled={!canSave || saving}>
                    {saving ? 'Saving…' : lastQuery ? 'Save judgments' : 'Save and next'}
                  </button>
                </div>
              </div>
            </div>
          </form>
        </>
      )}
    </section>
  );
}
