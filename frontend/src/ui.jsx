import React from 'react';

export const formatNumber = new Intl.NumberFormat('en').format;

export function Feedback({ children, error = false, action }) {
  return (
    <div className={`feedback${error ? ' feedback-error' : ''}`} role={error ? 'alert' : 'status'}>
      <span>{children}</span>
      {action && <button type="button" className="button-secondary" onClick={action}>Try again</button>}
    </div>
  );
}

export function ResourceFeedback({ resource, loading }) {
  if (resource.error) return <Feedback error action={resource.retry}>{resource.error}</Feedback>;
  if (resource.loading) return <Feedback>{loading}</Feedback>;
  return null;
}
