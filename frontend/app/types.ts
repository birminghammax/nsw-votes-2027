// ISO dates and instants. All shares, margins and probabilities are fractions.
export type Shares = Record<string, number | null>;
export type Metrics = Record<string, Shares>;
export type Poll = {
  id: string;
  revision: number;
  pollster: string;
  district: string | null;
  published_at: string;
  field_start: string | null;
  field_end: string | null;
  sample_size: number | null;
  effective_size: number | null;
  sponsor: string | null;
  population: string | null;
  mode: string | null;
  weighting: string | null;
  undecided_method: string | null;
  preference_method: string | null;
  overlap_group: string | null;
  questions: unknown;
  estimates: Metrics;
  links: string[];
  weight: number | null;
  revisions: {
    revision: number;
    recorded_at: string;
    change_reason: string;
    estimates: Metrics;
  }[];
};
export type Estimate = {
  win: Shares;
  primary: Shares | null;
  pairs: Shares | null;
  tipping: number | null;
  exhaustion: number | null;
  evidence: string | null;
  margin: number | null;
  swing: number | null;
  uncertainty: number | null;
  flip: number | null;
};
export type Forecast = {
  id: string;
  published_at: string;
  calculated_at: string;
  as_of: string;
  model_version: string;
  demo: boolean;
  kind: "NOWCAST" | "ELECTION_DAY" | "POLLING_AVERAGE";
  draws: number | null;
  probabilities: Shares | null;
  distribution: Record<
    string,
    { counts: number[]; mean: number; mode: number; quantiles: number[] }
  > | null;
  seats: Record<string, Estimate>;
  statewide: {
    mean?: Metrics;
    lower?: Metrics;
    upper?: Metrics;
    scorecard?: Record<
      string,
      { mae: number | null; houseEffect: number | null }
    >;
  };
};
export type District = {
  name: string;
  region: string | null;
  places: { suburb: string; postcode: string }[];
  candidates: {
    name: string;
    party: string | null;
    incumbent: boolean | null;
  }[];
  results: {
    year: string;
    formal: number | null;
    exhausted: number | null;
    url: string | null;
    candidates: {
      name: string;
      party: string | null;
      elected: boolean | null;
      primary: number | null;
      tcp: number | null;
    }[];
    transfers: {
      round: number;
      from: string;
      to: string | null;
      votes: number;
    }[];
  }[];
  census: {
    year: number;
    variable: string;
    unit: string;
    value: number | null;
    method: string;
  }[];
};
export type Data = {
  boundaryDigest: string | null;
  demo: boolean;
  checked: string | null;
  fieldwork: string | null;
  districts: District[];
  polls: Poll[];
  history: Forecast[]; // latest publication first
  forecast: Forecast | null;
  nowcast: Forecast | null;
  average: Forecast | null;
  events: { day: string; label: string; url: string }[];
  sources: { name: string; category: string; homepage: string | null }[];
  reports: {
    published_at: string;
    body: string;
    comparisons: unknown[];
    demo: boolean;
  }[];
};
export type DrawMatrix = {
  districts: string[];
  blocs: string[];
  winners: string;
}; // base64, row major
export type Boundaries = GeoJSON.FeatureCollection<
  GeoJSON.Polygon | GeoJSON.MultiPolygon,
  { name: string }
>;
export function slug(name: string) {
  return name.toLowerCase().replaceAll(" ", "-");
}
