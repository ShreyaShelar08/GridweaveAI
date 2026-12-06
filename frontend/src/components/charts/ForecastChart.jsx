import { Area, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

// Expected generation for the next hours: solid = expected, dashed = low / high estimate.
export default function ForecastChart({ title, subtitle, res }) {
  const data = res.data || [];
  const hasBand = data.some((d) => d.low != null && d.high != null);
  return (
    <section className="panel chart-panel">
      <div className="panel-head"><div><h3>{title}</h3><p>{subtitle}</p></div></div>
      {res.error ? (
        <p className="muted">The forecast is not available right now ({res.error}).</p>
      ) : res.loading && !res.data ? (
        <p className="muted loading">Loading forecast…</p>
      ) : data.length === 0 ? (
        <p className="muted">Register a plant to see its forecast.</p>
      ) : (
        <>
          <div className="chart">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={data}>
                <defs>
                  <linearGradient id="fcFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#e6a23c" stopOpacity={0.25} />
                    <stop offset="100%" stopColor="#e6a23c" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#edf1ef" />
                <XAxis dataKey="t" axisLine={false} tickLine={false} minTickGap={28} />
                <YAxis axisLine={false} tickLine={false} />
                <Tooltip />
                <Area type="monotone" dataKey="expected" name="Expected (kWh)" stroke="#d98b1f" fill="url(#fcFill)" strokeWidth={2.5} />
                {hasBand && <Line type="monotone" dataKey="high" name="High estimate" stroke="#e6b873" strokeDasharray="4 4" dot={false} />}
                {hasBand && <Line type="monotone" dataKey="low" name="Low estimate" stroke="#e6b873" strokeDasharray="4 4" dot={false} />}
              </ComposedChart>
            </ResponsiveContainer>
          </div>
          <div className="chart-legend">
            <span><i className="dot amber" /> Expected generation per hour</span>
            {hasBand && <span>Dashed: low / high estimate</span>}
          </div>
        </>
      )}
    </section>
  );
}
