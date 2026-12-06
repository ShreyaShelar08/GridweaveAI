import { Area, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

// Real meter readings: generated (area) vs delivered (dashed line), in kWh.
export default function GenerationChart({ title, subtitle, data }) {
  return (
    <section className="panel chart-panel">
      <div className="panel-head">
        <div><h3>{title}</h3><p>{subtitle}</p></div>
      </div>
      {data.length === 0 ? (
        <p className="muted">No readings yet. Use “Push Readings” to send simulated meter data.</p>
      ) : (
        <>
          <div className="chart">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={data}>
                <defs>
                  <linearGradient id="genFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#299b78" stopOpacity={0.22} />
                    <stop offset="100%" stopColor="#299b78" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#edf1ef" />
                <XAxis dataKey="t" axisLine={false} tickLine={false} minTickGap={24} />
                <YAxis axisLine={false} tickLine={false} />
                <Tooltip />
                <Area type="monotone" dataKey="generated" name="Generated (kWh)" stroke="#239b75" fill="url(#genFill)" strokeWidth={2.5} />
                <Line type="monotone" dataKey="delivered" name="Delivered (kWh)" stroke="#e6a23c" strokeDasharray="5 5" dot={false} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
          <div className="chart-legend">
            <span><i className="dot green" /> Generated</span>
            <span><i className="dot amber" /> Delivered</span>
          </div>
        </>
      )}
    </section>
  );
}
