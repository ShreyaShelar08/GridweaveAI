import { useCallback, useEffect, useState } from 'react';

// Load data from the API:  const plants = useResource(() => plantsApi.mine());
// -> { data, loading, error, reload }
export function useResource(fetcher, deps = []) {
  const [state, setState] = useState({ data: null, loading: true, error: null });
  const [tick, setTick] = useState(0);

  useEffect(() => {
    let alive = true;
    setState((s) => ({ ...s, loading: true, error: null }));
    Promise.resolve()
      .then(fetcher)
      .then((data) => alive && setState({ data, loading: false, error: null }))
      .catch((e) => alive && setState((s) => ({ data: s.data, loading: false, error: e.message })));
    return () => { alive = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { ...state, reload };
}

// Wait for several resources at once (for pages that need more than one list).
export function combine(...resources) {
  return {
    loading: resources.some((r) => r.loading),
    error: resources.find((r) => r.error)?.error || null,
    data: resources.every((r) => r.data !== null) ? true : null,
    reload: () => resources.forEach((r) => r.reload()),
  };
}
