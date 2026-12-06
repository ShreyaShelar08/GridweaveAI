// Shows "Loading..." or an error with a Retry button until the data has arrived.
//   <Async res={plants}>{(data) => <PlantTable data={data} />}</Async>
export default function Async({ res, children }) {
  if (res.error) {
    return (
      <div className="error-box" role="alert">
        <b>Could not load data.</b> {res.error}
        <button type="button" className="btn ghost small" onClick={res.reload}>Retry</button>
      </div>
    );
  }
  if (res.loading && !res.data) return <p className="muted loading">Loading…</p>;
  return typeof children === 'function' ? children(res.data) : children;
}
