CREATE TABLE IF NOT EXISTS nodes (
  id integer PRIMARY KEY, name text UNIQUE NOT NULL,
  x integer NOT NULL, y integer NOT NULL
);
CREATE TABLE IF NOT EXISTS roads (
  id integer PRIMARY KEY,
  a integer NOT NULL REFERENCES nodes, b integer NOT NULL REFERENCES nodes,
  minutes integer NOT NULL CHECK (minutes > 0), blocked boolean NOT NULL DEFAULT false,
  UNIQUE (a,b), CHECK (a < b)
);
CREATE TABLE IF NOT EXISTS teams (
  id integer PRIMARY KEY, name text UNIQUE NOT NULL, base integer NOT NULL REFERENCES nodes,
  skills text[] NOT NULL CHECK (cardinality(skills) > 0), active boolean NOT NULL DEFAULT true
);
CREATE TABLE IF NOT EXISTS users (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  username text NOT NULL UNIQUE CHECK (username = lower(username)),
  password_hash text NOT NULL,
  role text NOT NULL CHECK (role IN ('citizen','coordinator','responder')),
  team_id integer REFERENCES teams, CHECK ((role = 'responder') = (team_id IS NOT NULL))
);
CREATE TABLE IF NOT EXISTS sessions (
  digest text PRIMARY KEY, user_id bigint NOT NULL REFERENCES users ON DELETE CASCADE,
  csrf text NOT NULL, expires_at timestamptz NOT NULL
);
CREATE TABLE IF NOT EXISTS incidents (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  owner_id bigint NOT NULL REFERENCES users,
  category text NOT NULL CHECK (category IN ('Flood','Fire','Medical','Storm')),
  description text NOT NULL CHECK (char_length(description) BETWEEN 5 AND 500),
  node_id integer NOT NULL REFERENCES nodes,
  people integer NOT NULL CHECK (people BETWEEN 1 AND 100000),
  reported text NOT NULL CHECK (reported IN ('Critical','High','Medium','Low')),
  severity text CHECK (severity IN ('Critical','High','Medium','Low')),
  status text NOT NULL DEFAULT 'REPORTED' CHECK (status IN
    ('REPORTED','VERIFIED','ASSIGNED','EN_ROUTE','ON_SITE','RESOLVED','REJECTED')),
  team_id integer REFERENCES teams,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK ((status IN ('ASSIGNED','EN_ROUTE','ON_SITE','RESOLVED')) = (team_id IS NOT NULL)),
  CHECK ((status IN ('REPORTED','REJECTED')) = (severity IS NULL))
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_job_per_team ON incidents (team_id)
  WHERE status IN ('ASSIGNED','EN_ROUTE','ON_SITE');
CREATE INDEX IF NOT EXISTS by_owner ON incidents (owner_id);
CREATE TABLE IF NOT EXISTS events (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  incident_id bigint NOT NULL REFERENCES incidents, actor bigint NOT NULL REFERENCES users,
  status text NOT NULL, note text NOT NULL DEFAULT '', at timestamptz NOT NULL DEFAULT clock_timestamp(),
  UNIQUE (incident_id,status)
);
CREATE TABLE IF NOT EXISTS stock (
  id integer PRIMARY KEY, item text NOT NULL, node_id integer NOT NULL REFERENCES nodes,
  quantity integer NOT NULL DEFAULT 0 CHECK (quantity >= 0),
  threshold integer NOT NULL CHECK (threshold >= 0), UNIQUE (item,node_id)
);
CREATE TABLE IF NOT EXISTS movements (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, stock_id integer NOT NULL REFERENCES stock,
  incident_id bigint REFERENCES incidents, actor bigint NOT NULL REFERENCES users,
  kind text NOT NULL CHECK (kind IN ('RESTOCK','ISSUE','RETURN')),
  quantity integer NOT NULL CHECK (quantity > 0), at timestamptz NOT NULL DEFAULT clock_timestamp(),
  CHECK ((kind = 'RESTOCK') = (incident_id IS NULL))
);
CREATE INDEX IF NOT EXISTS issued_per_job ON movements (stock_id,incident_id);
CREATE TABLE IF NOT EXISTS seed_versions (version integer PRIMARY KEY);
