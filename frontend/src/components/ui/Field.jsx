// One labelled form input. IMPORTANT: `name` is what makes the form data readable on submit
// (the original version had no names, so saved plants showed "null").
export default function Field({ label, name, type = 'text', options, required = true, ...rest }) {
  return (
    <label className="field">
      <span>{label}</span>
      {options ? (
        <select name={name} required={required} {...rest}>
          {options.map((o) => {
            const value = typeof o === 'object' ? o.value : o;
            const text = typeof o === 'object' ? o.label : o;
            return <option key={value} value={value}>{text}</option>;
          })}
        </select>
      ) : (
        <input name={name} type={type} required={required} {...rest} />
      )}
    </label>
  );
}
